"""Anonymized university BIFF and Blackboard UTF-16/XLS formats share atomic preview flows."""

from collections import Counter
from copy import deepcopy
from decimal import Decimal
from pathlib import Path
import csv
import io
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from repository import models as m
from services.roster_parser import parse_roster
from services.roster import ImportService
from services.blackboard import BlackboardImportService, read_export
from domain.assessment_columns import source_maximum
from tests.test_proportional import scope

HEADERS = [
    "اسم العائلة",
    "الاسم الأول",
    "اسم المستخدم",
    "معرف الطالب",
    "آخر وصول",
    "الإتاحة",
    "الاختبار الفصلي الأول [إجمالي النقاط: 22النتيجة] |385850",
    "الاختبار الفصلي الثاني [إجمالي النقاط: 22النتيجة] |389334",
]


def blackboard_bytes(student="S1", first="الطالب", last="التجريبي", values=("13.20", "")):
    stream = io.StringIO()
    writer = csv.writer(stream, delimiter="\t")
    writer.writerows(
        [
            HEADERS,
            ["المحاضر", "التجريبي", "staff", "", "", "نعم", "", ""],
            [last, first, student, student, "", "نعم", *values],
        ]
    )
    return stream.getvalue().encode("utf-16")


def test_real_biff_roster_format_anonymized():
    content = Path("tests/fixtures/university_roster_anonymized.xls").read_bytes()
    rows = parse_roster("filedownloadservlet.xls", content)
    assert len(rows) == 30
    assert Counter(r.status for r in rows) == {"active": 26, "denied": 2, "withdrawn": 2}
    assert len({r.number for r in rows}) == 30
    assert all(r.number.startswith("900") for r in rows)


def test_blackboard_xls_is_utf16_and_can_supply_roster():
    content = blackboard_bytes("001234567")
    rows = read_export("download.xls", content)
    assert rows[2][3] == "001234567"
    roster = parse_roster("download.xls", content)
    assert [(s.number, s.name, s.status) for s in roster] == [
        ("001234567", "الطالب التجريبي", "active")
    ]
    assert source_maximum(rows[0][6]) == Decimal(22)
    assert source_maximum("Exam [Total Points: 100] |123") == Decimal(100)


def test_university_roster_atomic_import_and_repeat(course):
    service = ImportService()
    args = scope(course)
    content = Path("tests/fixtures/university_roster_anonymized.xls").read_bytes()
    preview = service.preview(*args, "roster.xls", content)
    assert service.confirm(*args, preview) == 30
    assert service.confirm(*args, service.preview(*args, "roster.xls", content)) == 0
    assert course["sections"][0].enrollments.count() == 31


def test_blackboard_total_requires_explicit_maximum_and_mapping(course):
    service = BlackboardImportService()
    args = scope(course)
    exam = course["questions"][0].assessment_id
    rows = read_export("export.xls", blackboard_bytes())
    with pytest.raises(ValueError):
        service.preview_columns(*args, rows, 3, {6: f"assessment:{exam}"})
    preview = service.preview_columns(*args, rows, 3, {6: f"assessment:{exam}"}, {6: "22"})
    assert preview["omitted"] == 1
    assert preview["estimates"][0]["value"] == "6.00"
    service.confirm_columns(*args, preview)
    assert course["enrollments"][0].marks.get(question=course["questions"][0]).source == "overall"
    assert course["enrollments"][0].marks.get(question=course["questions"][1]).value == Decimal(8)


@pytest.mark.parametrize("student", ["unknown", ""])
def test_unmatched_or_missing_student_with_score_is_rejected(course, student):
    service = BlackboardImportService()
    rows = read_export("export.xls", blackboard_bytes(student))
    with pytest.raises(ValueError):
        service.preview_columns(
            *scope(course),
            rows,
            3,
            {6: f"assessment:{course['questions'][0].assessment_id}"},
            {6: "22"},
        )
    assert set(course["enrollments"][0].marks.values_list("value", flat=True)) == {Decimal(8)}


def test_total_question_overlap_foreign_assessment_and_forgery_rejected(course):
    service = BlackboardImportService()
    rows = read_export("export.xls", blackboard_bytes(values=("13.20", "6")))
    q = course["questions"][0]
    with pytest.raises(ValueError):
        service.preview_columns(
            *scope(course), rows, 3, {6: f"assessment:{q.assessment_id}", 7: str(q.pk)}, {6: "22"}
        )
    with pytest.raises(ValueError):
        service.preview_columns(*scope(course), rows, 3, {6: "assessment:999999"}, {6: "22"})
    preview = service.preview_columns(
        *scope(course), rows, 3, {6: f"assessment:{q.assessment_id}"}, {6: "22"}
    )
    forged = deepcopy(preview)
    forged["estimates"][0]["value"] = "999"
    with pytest.raises(ValueError):
        service.confirm_columns(*scope(course), forged)
    assert course["enrollments"][0].marks.get(question=q).value == Decimal(8)


def test_blackboard_estimate_http_requires_consent(course, client):
    client.force_login(course["users"]["instructor"])
    args = scope(course)
    root = f"/courses/{args[1]}/sections/{args[2]}/blackboard-import/"
    response = client.post(root, {"file": SimpleUploadedFile("export.xls", blackboard_bytes())})
    assert response.status_code == 200
    source = response.context["source_token"]
    post = {
        "action": "map",
        "source": source,
        "student_column": "3",
        "column_6": f"assessment:{course['questions'][0].assessment_id}",
        "maximum_6": "22",
    }
    response = client.post(root, post)
    assert response.context["import_error"] and not response.context["preview_token"]
    response = client.post(root, {**post, "allow_estimates": "on"})
    assert response.context["preview_token"]
    assert (
        client.post(
            root, {"action": "confirm", "preview": response.context["preview_token"]}
        ).status_code
        == 302
    )


def test_broken_xls_and_duplicate_roster_are_rejected():
    with pytest.raises(ValueError):
        read_export("broken.xls", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1broken")
    text = blackboard_bytes().decode("utf-16")
    with pytest.raises(ValueError):
        parse_roster("duplicates.xls", (text + text.splitlines()[-1] + "\n").encode("utf-16"))


def test_blackboard_identity_import_preserves_existing_withdrawal(course):
    enrollment = course["enrollments"][0]
    enrollment.status = "withdrawn"
    enrollment.save()
    service = ImportService()
    content = blackboard_bytes(first="الطالب", last="1")
    preview = service.preview(*scope(course), "blackboard.xls", content)
    assert preview["rows"][0]["status"] == "withdrawn"
    assert service.confirm(*scope(course), preview) == 0
    enrollment.refresh_from_db()
    assert enrollment.status == "withdrawn"
