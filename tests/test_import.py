"""NFR10 imports succeed wholly or leave all stored data unchanged."""
from io import BytesIO
import pytest
from openpyxl import Workbook
from repository import models as m
from services.roster import ImportService, parse_roster


def test_csv_and_xlsx_import(course):
    section = course["sections"][0]
    service = ImportService()
    args = (section.instructor_id, course["offering"].id, section.id)
    assert service.import_file(*args, "roster.csv", "number,name,status\n009,طالب جديد,continuing\n".encode()) == 1
    book = Workbook()
    book.active.append(["number", "name", "status"])
    book.active.append(["0010", "طالب آخر", "incomplete"])
    buffer = BytesIO()
    book.save(buffer)
    assert service.import_file(*args, "roster.xlsx", buffer.getvalue()) == 1
    assert m.Student.objects.filter(number="0010").exists()
    assert m.Enrollment.objects.filter(section=section).count() == 3


@pytest.mark.parametrize("content", [b"bad,header\n1,A\n", b"number,name,status\n9,A,active\n9,B,active\n", b"number,name,status\n9,A,unknown\n", b"number,name,status\n9,A,active\n10,B\n", b"number,name,status\n", b"number,name,status\n=1,A,active\n"])
def test_bad_file_atomic(course, content):
    before = list(m.Enrollment.objects.values())
    student_count = m.Student.objects.count()
    with pytest.raises(ValueError):
        ImportService().import_file(course["sections"][0].instructor_id, course["offering"].id, course["sections"][0].id, "roster.csv", content)
    assert list(m.Enrollment.objects.values()) == before
    assert m.Student.objects.count() == student_count


def test_database_conflict_rolls_back_earlier_rows(course):
    section = course["sections"][0]
    content = b"number,name,status\nNEW,New Student,active\nS2,Conflicting name,active\n"
    before = list(m.Enrollment.objects.values())
    with pytest.raises(ValueError):
        ImportService().import_file(section.instructor_id, course["offering"].id, section.id, "roster.csv", content)
    assert not m.Student.objects.filter(number="NEW").exists()
    assert list(m.Enrollment.objects.values()) == before


def test_status_update_preserves_marks(course):
    section = course["sections"][0]
    old_count = m.Mark.objects.count()
    content = "number,name,status\nS1,الطالب 1,withdrawn\n".encode()
    ImportService().import_file(section.instructor_id, course["offering"].id, section.id, "roster.csv", content)
    assert m.Mark.objects.count() == old_count
    assert m.Enrollment.objects.get(pk=course["enrollments"][0].id).status == "withdrawn"
    assert m.Outcome.objects.get(pk=course["outcome"].id).actual is None


def test_reject_unsupported_or_corrupt_file():
    for filename, content in (("roster.xls", b"x"), ("roster.xlsx", b"not a zip"), ("roster.csv", b"\xff")):
        with pytest.raises(ValueError):
            parse_roster(filename, content)
