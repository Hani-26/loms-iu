"""Regression tests for faculty roster corrections and section sign-off."""

from io import BytesIO
from zipfile import ZipFile
import re

import pytest
from openpyxl import Workbook

from repository import models as m
from services.roster import ImportService, parse_roster


def test_excel_uses_actual_rows_when_sheet_dimensions_are_stale():
    book = Workbook()
    for record in [
        ("number", "name", "status"),
        ("001", "أحمد", "active"),
        ("002", "سالم", "incomplete"),
    ]:
        book.active.append(record)
    saved = BytesIO()
    book.save(saved)
    corrected = BytesIO()
    with ZipFile(saved) as source, ZipFile(corrected, "w") as target:
        for entry in source.infolist():
            data = source.read(entry.filename)
            if entry.filename == "xl/worksheets/sheet1.xml":
                data = re.sub(b'<dimension ref="A1:C3"', b'<dimension ref="A1:C2"', data)
            target.writestr(entry, data)
    assert [s.number for s in parse_roster("roster.xlsx", corrected.getvalue())] == ["001", "002"]


@pytest.mark.parametrize("use_preview", [False, True])
def test_roster_import_preserves_signoff_when_unchanged_and_audits_changed_status(
    course, use_preview
):
    service = ImportService()
    section = course["sections"][0]
    student = course["enrollments"][0]
    actor = section.instructor_id
    args = (actor, section.offering_id, section.pk)
    m.Section.objects.filter(pk=section.pk).update(submitted=True)
    m.Report.objects.filter(offering_id=section.offering_id).update(state="section_submitted")

    def upload(status):
        data = f"number,name,status\nS1,الطالب 1,{status}\n".encode()
        if use_preview:
            return service.confirm(*args, service.preview(*args, "r.csv", data))
        return service.import_file(*args, "r.csv", data)

    assert upload("active") == (0 if use_preview else 1)
    section.refresh_from_db()
    assert section.submitted
    assert m.Report.objects.get(offering_id=section.offering_id).state == "section_submitted"
    assert upload("withdrawn") == 1
    section.refresh_from_db()
    assert not section.submitted
    audit = m.AuditEntry.objects.get(
        offering_id=section.offering_id, entity="enrollment", entity_id=student.pk, field="status"
    )
    assert (audit.user_id, audit.previous, audit.current) == (actor, "active", "withdrawn")
