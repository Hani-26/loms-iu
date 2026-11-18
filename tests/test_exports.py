"""Faculty layout preservation, populated slots, and PDF conversion behavior."""
from io import BytesIO
from zipfile import ZipFile

import pytest
from lxml import etree

from services.exporting import ExportService
from services.faculty_report import TEMPLATE, W, cells


def test_faculty_word_preserves_template_and_fills_slots(course):
    word = ExportService().export(course["users"]["coordinator"].id, course["offering"].id, "docx")
    with ZipFile(BytesIO(word)) as actual, ZipFile(TEMPLATE) as template:
        assert set(actual.namelist()) == set(template.namelist())
        for part in template.namelist():
            if part != "word/document.xml":
                assert actual.read(part) == template.read(part)
        doc = etree.fromstring(actual.read("word/document.xml"))
        original = etree.fromstring(template.read("word/document.xml"))
        assert [etree.tostring(s) for s in doc.iter(W + "sectPr")] == [
            etree.tostring(s) for s in original.iter(W + "sectPr")
        ]
    cover, grades, _, outcomes, _, _, _ = doc.find(W + "body").findall(W + "tbl")
    text = lambda cell: "".join(t.text or "" for t in cell.iter(W + "t"))
    assert text(cells(cover.findall(W + "tr")[0])[1]).endswith("3020")
    assert text(cells(cover.findall(W + "tr")[9])[0]).endswith("15-9-1447ه")
    assert text(cells(grades.findall(W + "tr")[2])[2]) == "2"
    row = cells(outcomes.findall(W + "tr")[3])
    assert [text(row[index]) for index in (0, 1, 2, 4, 5)] == [
        "1.1", "فهم مصطلح الحديث", "P1", "80%", "80%"
    ]
    body_text = text(doc)
    assert "ملحق أدلة القياس" not in body_text
    assert "S1" not in body_text
    body = doc.find(W + "body")
    assert not any(br.get(W + "type") == "page" for br in body[-2].iter(W + "br"))
    assert "يجب مناقشة الخطة في مجلس القسم وتضمينها في تقرير البرنامج السنوي." in body_text
    assert "أحمد بن سالم الحارثي" not in body_text


def test_faculty_pdf_falls_back_when_converter_missing(course, monkeypatch, client):
    monkeypatch.setenv("LOMS_SOFFICE", "nonexistent-loms-pdf-renderer")
    user = course["users"]["coordinator"]
    client.force_login(user)
    response = client.get(f"/courses/{course['offering'].id}/export/pdf/")
    assert response.status_code == 200 and response.content.startswith(b"%PDF-")
    assert b"/FontFile2" in response.content


def test_invalid_export_format(course):
    with pytest.raises(ValueError):
        ExportService().export(course["users"]["coordinator"].id, course["offering"].id, "csv")


def test_evidence_excel_has_native_charts_and_exact_student_columns(course, client):
    from openpyxl import load_workbook

    client.force_login(course["users"]["coordinator"])
    response = client.get(f"/courses/{course['offering'].id}/export/xlsx/")
    assert response.status_code == 200
    with ZipFile(BytesIO(response.content)) as archive:
        assert {"xl/charts/chart1.xml", "xl/charts/chart2.xml"} <= set(archive.namelist())
    workbook = load_workbook(BytesIO(response.content))
    assert workbook.sheetnames == ["Average for All", "Sec 1", "Sec 2"]
    sheet = workbook["Sec 1"]
    assert sheet["D9"].value == "S1"
    assert sheet["E9"].value is None and not sheet["E9"].has_style
    assert sheet["D16"].value == 1
    assert len(sheet._images) == 2 and len(sheet._charts) == 2
    assert sheet.freeze_panes is None
    from pathlib import Path
    from copy import copy
    template = load_workbook(Path(__file__).parents[1] / "services/templates/faculty.xlsx")
    assert workbook.loaded_theme == template.loaded_theme
    assert copy(sheet["D10"].fill) == copy(template["Sec 1"]["D10"].fill)
    assert sheet.row_dimensions[21].hidden
    assert sheet["D12"].value == '=IF(COUNT(D10:D11)=2,SUM(D10:D11),"")'
    client.force_login(course["users"]["instructor"])
    response = client.get(f"/courses/{course['offering'].id}/export/xlsx/")
    assert response.status_code == 200
    scoped = load_workbook(BytesIO(response.content))
    assert len(scoped.worksheets) == 2
    assert scoped["Sec 1"]["D9"].value == "S1"


def test_faculty_template_expands_without_spare_students_or_questions(course):
    from dataclasses import replace
    from decimal import Decimal
    from openpyxl import load_workbook
    from services.faculty_template_export import render_template

    data = ExportService().report(course["users"]["coordinator"].id, course["offering"].id)
    snapshot = data["snapshot"]
    group = snapshot.groups[0]
    items = tuple(replace(group.items[-1], id=100+i, number=str(i+1)) for i in range(14))
    students = tuple(replace(group.learners[0],id=i+100,number=f"TEST-{i+1}",
                             marks={q.id:Decimal(8) for q in items}) for i in range(39))
    data["snapshot"] = replace(snapshot,groups=(replace(group,items=items,learners=students),))
    sheet = load_workbook(BytesIO(render_template(data)))["Sec 1"]
    assert sheet["AP9"].value == "TEST-39"
    assert sheet["AQ9"].value is None and not sheet["AQ9"].has_style
    assert sheet["B23"].value == "14"
    assert sheet["AP24"].value == '=IF(COUNT(AP10:AP23)=14,SUM(AP10:AP23),"")'
    assert "A10:A23" in {str(r) for r in sheet.merged_cells.ranges}
    assert all("#REF!" not in str(c.value) for row in sheet for c in row)



def test_export_cache_invalidates_when_data_changes(course, monkeypatch):
    from django.core.cache import caches
    cache = caches["reports"]
    from services import exporting
    cache.clear()
    calls = []
    original = exporting.render_faculty_word
    def render(data):
        calls.append(1)
        return original(data)
    monkeypatch.setattr(exporting, "render_faculty_word", render)
    service = ExportService()
    actor = course["users"]["coordinator"].pk
    offering = course["offering"].pk
    first = service.export(actor, offering, "docx")
    assert service.export(actor, offering, "docx") == first
    assert len(calls) == 1
    outcome = course["outcome"]
    outcome.statement = "A changed outcome"
    outcome.save()
    assert service.export(actor, offering, "docx") != first
    assert len(calls) == 2

def test_pdf_reuses_already_generated_word(course, monkeypatch):
    from django.core.cache import caches
    from services import exporting
    caches["reports"].clear()
    service = ExportService()
    args = [course["users"]["coordinator"].pk, course["offering"].pk]
    service.export(*args, "docx")
    def should_not_render_again(data):
        raise AssertionError("Unchanged Word report regenerated")
    monkeypatch.setattr(exporting, "render_faculty_word", should_not_render_again)
    monkeypatch.setattr(exporting, "render_faculty_pdf", lambda word: b"%PDF-demo")
    assert service.export(*args, "pdf") == b"%PDF-demo"
