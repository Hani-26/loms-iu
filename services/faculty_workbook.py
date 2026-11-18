"""Adapt the faculty grade matrix to LOMS's ordinary marks preview rows."""
import re
from decimal import Decimal, InvalidOperation
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from lxml.etree import XMLSyntaxError
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException

from domain.objects import Group

ASSESSMENTS = {
    "الاختبار الفصلي الأول": "midterm",
    "الاختبار الفصلي الثاني": "midterm",
    "النهائي": "final",
    "التكاليف": "assignment",
}


def matrix_rows(content: bytes, tab: str) -> list[tuple]:
    """Read raw entries only from the selected faculty worksheet."""
    if not re.fullmatch(r"Sec [1-9][0-9]*", tab):
        raise ValueError("Choose the faculty worksheet (for example, Sec 1).")
    if not content or len(content) > 2 * 1024 * 1024:
        raise ValueError("The Excel file is empty or larger than 2 MB.")
    try:
        with ZipFile(BytesIO(content)) as archive:
            if sum(entry.file_size for entry in archive.infolist()) > 20 * 1024 * 1024:
                raise ValueError("The expanded Excel file exceeds 20 MB.")
        workbook = load_workbook(BytesIO(content), read_only=True, data_only=False)
        try:
            if tab not in workbook.sheetnames:
                raise ValueError(f"Worksheet {tab} was not found.")
            return list(workbook[tab].iter_rows(max_row=500, max_col=256, values_only=True))
        finally:
            workbook.close()
    except (BadZipFile, XMLSyntaxError, InvalidFileException, KeyError, IndexError) as exc:
        raise ValueError("Could not read the faculty Excel workbook.") from exc


def faculty_marks(group: Group, content: bytes, tab: str, student_numbers: str) -> list[tuple]:
    """Map populated columns explicitly and match existing manual questions."""
    rows = matrix_rows(content, tab)
    header = next((i for i, row in enumerate(rows) if row[:3] ==
                   ("الاختبار", "رقم السؤال", "درجة السؤال")), None)
    if header is None:
        raise ValueError(f"{tab}: question marks table not found.")
    columns = [i for i, value in enumerate(rows[header]) if i >= 3 and
               isinstance(value, str) and re.fullmatch(r"درجة الطالب\s*\d+", value.strip())]
    raw_marks = []
    assessment = ""
    for line, row in enumerate(rows[header + 1:], header + 2):
        if row[0] == "المجموع":
            break
        if row[0]:
            assessment = row[0]
        entries = [(i, row[i]) for i in columns if row[i] not in (None, "")]
        if entries:
            raw_marks.append((line, assessment, row[1], row[2], entries))
    else:
        raise ValueError(f"{tab}: the end of the question marks table was not found.")
    if not raw_marks:
        raise ValueError(f"{tab}: no student marks were entered.")
    occupied = sorted({i for *_, entries in raw_marks for i, _ in entries})
    numbers = student_numbers.split()
    letters = ", ".join(get_column_letter(i + 1) for i in occupied)
    if len(numbers) != len(occupied) or len(set(numbers)) != len(numbers):
        raise ValueError(f"{tab}: enter {len(occupied)} distinct enrolled student numbers "
                         f"in this Excel column order: {letters}.")
    mapping = dict(zip(occupied, numbers))
    kinds = {assessment["id"]: assessment["kind"] for assessment in group.assessments}
    result = []
    midterms = {label for _, label, _, _, _ in raw_marks if ASSESSMENTS.get(label) == "midterm"}
    if len(midterms) > 1:
        raise ValueError(f"{tab}: both midterm blocks contain marks. LOMS supports one midterm; "
                         "these blocks cannot be matched automatically.")
    for line, label, number, maximum, entries in raw_marks:
        kind = ASSESSMENTS.get(label)
        question = str(number or "").strip().removeprefix("س").strip()
        matches = [item for item in group.items if kind and kinds.get(item.assessment_id) == kind
                   and item.number.strip().removeprefix("س").strip() == question]
        try:
            maximum = Decimal(str(maximum))
        except InvalidOperation:
            maximum = None
        if len(matches) != 1 or matches[0].answer_key or matches[0].max_mark != maximum:
            raise ValueError(f"{tab}, row {line}: set up one manual question for {label} / {number} "
                             f"with the same maximum ({maximum}).")
        for column, mark in entries:
            if isinstance(mark, bool) or not isinstance(mark, (int, float)):
                raise ValueError(f"{tab}!{get_column_letter(column + 1)}{line}: enter a numeric mark.")
            result.append((mapping[column], matches[0].id, mark))
    return result
