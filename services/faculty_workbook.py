"""Adapt the faculty grade matrix to LOMS's ordinary marks preview rows."""

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from lxml.etree import XMLSyntaxError
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException

from domain.objects import Group, Item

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
    return read_matrix(content, tab)


@dataclass(frozen=True)
class FacultyMarkRow:
    """Populated input row with its original Excel coordinates for diagnostics."""

    line: int
    assessment: str
    number: object
    maximum: object
    entries: tuple[tuple[int, object], ...]


def marked_rows(rows: list[tuple], tab: str) -> list[FacultyMarkRow]:
    """Read the bounded question table, retaining merged assessment labels."""
    header = question_header(rows, tab)
    columns = student_columns(rows[header])
    return question_rows(rows[header + 1 :], (header + 2, columns), tab)


def student_mapping(rows: list[FacultyMarkRow], numbers: str, tab: str) -> dict[int, str]:
    """Match explicit student numbers to populated columns in Excel order."""
    occupied = sorted({column for row in rows for column, _ in row.entries})
    identifiers = numbers.split()
    if len(identifiers) != len(occupied) or len(set(identifiers)) != len(identifiers):
        letters = ", ".join(get_column_letter(i + 1) for i in occupied)
        raise ValueError(
            f"{tab}: enter {len(occupied)} distinct enrolled student numbers "
            f"in this Excel column order: {letters}."
        )
    return dict(zip(occupied, identifiers))


def validate_midterm_blocks(rows: list[FacultyMarkRow], tab: str) -> None:
    """Reject the two source midterms when neither can be mapped unambiguously."""
    midterms = {row.assessment for row in rows if ASSESSMENTS.get(row.assessment) == "midterm"}
    if len(midterms) > 1:
        raise ValueError(
            f"{tab}: both midterm blocks contain marks. LOMS supports one midterm; "
            "these blocks cannot be matched automatically."
        )


def question_number(number: object) -> str:
    """Normalize the faculty's optional Arabic question prefix."""
    return str(number or "").strip().removeprefix("س").strip()


def question_index(group: Group) -> dict[tuple[str | None, str], list[Item]]:
    """Index once per import, retaining duplicate candidates for rejection."""
    kinds = group.assessment_kinds()
    result = {}
    for item in group.items:
        key = (kinds.get(item.assessment_id), question_number(item.number))
        result.setdefault(key, []).append(item)
    return result


def match_question(
    row: FacultyMarkRow, index: dict[tuple[str | None, str], list[Item]], tab: str
) -> Item:
    """Require exactly one manual question with the source maximum mark."""
    kind = ASSESSMENTS.get(row.assessment)
    matches = index.get((kind, question_number(row.number)), []) if kind else []
    try:
        maximum = Decimal(str(row.maximum))
    except InvalidOperation:
        maximum = None
    if len(matches) != 1 or matches[0].answer_key or matches[0].max_mark != maximum:
        raise ValueError(
            f"{tab}, row {row.line}: set up one manual question for "
            f"{row.assessment} / {row.number} with the same maximum ({maximum})."
        )
    return matches[0]


def numeric_entries(row: FacultyMarkRow, tab: str) -> tuple[tuple[int, object], ...]:
    """Reject text, formulas and booleans with a precise source cell reference."""
    for column, mark in row.entries:
        if isinstance(mark, bool) or not isinstance(mark, (int, float)):
            raise ValueError(
                f"{tab}!{get_column_letter(column + 1)}{row.line}: enter a numeric mark."
            )
    return row.entries


def faculty_marks(group: Group, content: bytes, tab: str, student_numbers: str) -> list[tuple]:
    """Map native faculty entries into the ordinary atomic marks preview pipeline."""
    rows = marked_rows(matrix_rows(content, tab), tab)
    mapping = student_mapping(rows, student_numbers, tab)
    validate_midterm_blocks(rows, tab)
    index = question_index(group)
    result = []
    for row in rows:
        question = match_question(row, index, tab)
        for column, mark in numeric_entries(row, tab):
            result.append((mapping[column], question.id, mark))
    return result


def question_header(rows: list[tuple], tab: str) -> int:
    """Locate the faculty question-table header or report its absence."""
    header = next(
        (i for i, row in enumerate(rows) if row[:3] == ("الاختبار", "رقم السؤال", "درجة السؤال")),
        None,
    )
    if header is None:
        raise ValueError(f"{tab}: question marks table not found.")
    return header


def student_columns(header: tuple) -> list[int]:
    """Recognize only native student-mark column headings after the metadata columns."""
    return [
        i
        for i, value in enumerate(header)
        if i >= 3 and isinstance(value, str) and re.fullmatch(r"درجة الطالب\s*\d+", value.strip())
    ]


def question_rows(rows: list[tuple], position: tuple, tab: str) -> list[FacultyMarkRow]:
    """Carry merged assessment labels through populated rows until the required total row."""
    first_line, columns = position
    result = []
    assessment = ""
    for line, row in enumerate(rows, first_line):
        if row[0] == "المجموع":
            break
        if row[0]:
            assessment = row[0]
        entries = populated_entries(row, columns)
        if entries:
            result.append(FacultyMarkRow(line, assessment, row[1], row[2], entries))
    else:
        raise ValueError(f"{tab}: the end of the question marks table was not found.")
    if not result:
        raise ValueError(f"{tab}: no student marks were entered.")
    return result


def populated_entries(row: tuple, columns: list[int]) -> tuple[tuple[int, object], ...]:
    """Retain populated mark cells, including an explicit numeric zero."""
    return tuple((i, row[i]) for i in columns if row[i] not in (None, ""))


def read_matrix(content: bytes, tab: str) -> list[tuple]:
    """Bound decompressed data and always close the selected faculty workbook."""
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
