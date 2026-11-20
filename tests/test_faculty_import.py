"""Faculty imports retain explicit column mapping, validation, and atomic writes."""

from dataclasses import replace
from decimal import Decimal
from io import BytesIO

from openpyxl import Workbook
import pytest

from domain.objects import Group, Item, Learner
from repository.models import Mark
from services.faculty_workbook import faculty_marks
from services.marks_import import MarksImportService


def faculty_file(rows: list[tuple], footer: bool = True) -> bytes:
    """Create a minimal native matrix with a deliberately unused student column."""
    book = Workbook()
    sheet = book.active
    sheet.title = "Sec 1"
    sheet.append(
        ("الاختبار", "رقم السؤال", "درجة السؤال", "درجة الطالب 1", "درجة الطالب 2", "درجة الطالب 3")
    )
    for row in rows:
        sheet.append(row)
    if footer:
        sheet.append(("المجموع",))
    output = BytesIO()
    book.save(output)
    return output.getvalue()


@pytest.fixture
def faculty_group():
    return Group(
        1,
        "101",
        1,
        False,
        (Learner(1, "001", "طالب", "active"), Learner(2, "002", "طالب آخر", "active")),
        (Item(1, 1, "1", Decimal(10), (1,)), Item(2, 1, "2", Decimal(10), (1,))),
        ({"id": 1, "kind": "midterm"},),
    )


def test_faculty_import_maps_occupied_columns_and_merged_assessment(faculty_group):
    content = faculty_file(
        [("الاختبار الفصلي الأول", "س1", 10, 0, None, 9), (None, "س2", 10, 5, None, 6)]
    )
    assert faculty_marks(faculty_group, content, "Sec 1", "001 002") == [
        ("001", 1, 0),
        ("002", 1, 9),
        ("001", 2, 5),
        ("002", 2, 6),
    ]


@pytest.mark.parametrize("numbers", ["001", "001 001", "001 002 003"])
def test_faculty_import_rejects_ambiguous_column_mapping(faculty_group, numbers):
    content = faculty_file([("الاختبار الفصلي الأول", 1, 10, 8, None, 9)])
    with pytest.raises(ValueError, match="D, F"):
        faculty_marks(faculty_group, content, "Sec 1", numbers)


@pytest.mark.parametrize("value", [True, "=1+1", "eight"])
def test_faculty_import_rejects_non_numeric_cells(faculty_group, value):
    content = faculty_file([("الاختبار الفصلي الأول", 1, 10, value)])
    with pytest.raises(ValueError, match="Sec 1!D2: enter a numeric mark"):
        faculty_marks(faculty_group, content, "Sec 1", "001")


@pytest.mark.parametrize("variant", ["maximum", "mcq", "duplicate", "missing"])
def test_faculty_import_requires_unambiguous_matching_manual_question(faculty_group, variant):
    first = faculty_group.items[0]
    items = {
        "maximum": (replace(first, max_mark=Decimal(20)),),
        "mcq": (replace(first, answer_key="A"),),
        "duplicate": (first, replace(first, id=3)),
        "missing": (),
    }[variant]
    group = replace(faculty_group, items=items)
    content = faculty_file([("الاختبار الفصلي الأول", 1, 10, 8)])
    with pytest.raises(ValueError, match="set up one manual question"):
        faculty_marks(group, content, "Sec 1", "001")


def test_faculty_import_rejects_two_midterm_blocks(faculty_group):
    content = faculty_file(
        [("الاختبار الفصلي الأول", 1, 10, 8), ("الاختبار الفصلي الثاني", 2, 10, 9)]
    )
    with pytest.raises(ValueError, match="both midterm blocks"):
        faculty_marks(faculty_group, content, "Sec 1", "001")


def test_faculty_import_requires_footer_and_marks(faculty_group):
    with pytest.raises(ValueError, match="end of the question marks table"):
        faculty_marks(faculty_group, faculty_file([], footer=False), "Sec 1", "001")
    with pytest.raises(ValueError, match="no student marks"):
        faculty_marks(faculty_group, faculty_file([]), "Sec 1", "001")


def test_faculty_preview_validates_whole_file_before_saving(course):
    service = MarksImportService()
    actor = course["users"]["instructor"].pk
    offering, section = course["offering"].pk, course["sections"][0].pk
    marks = Mark.objects.filter(enrollment=course["enrollments"][0])
    original = list(marks.order_by("pk").values_list("pk", "value"))
    bad = faculty_file([("الاختبار الفصلي الأول", 1, 10, 9), ("النهائي", 1, 10, 11)])
    with pytest.raises(ValueError, match="maximum"):
        service.preview_faculty(actor, offering, section, bad, "Sec 1", "S1")
    assert list(marks.order_by("pk").values_list("pk", "value")) == original
    good = faculty_file([("الاختبار الفصلي الأول", 1, 10, 9)])
    changes = service.preview_faculty(actor, offering, section, good, "Sec 1", "S1")
    assert list(marks.order_by("pk").values_list("pk", "value")) == original
    service.confirm(actor, offering, section, changes)
    assert marks.get(question=course["questions"][0]).value == Decimal(9)
    assert marks.get(question=course["questions"][1]).value == Decimal(8)
