"""Validate every roster row before exposing an import preview (NFR10)."""

from contextlib import closing
from domain.objects import RosterRow
from domain.roster_validation import HEADERS, student_row as _student_row
from .roster_reader import _file_rows


def parse_roster(
    filename: str, content: bytes, *, current_statuses: dict[str, str] | None = None
) -> list[RosterRow]:
    """Validate the complete UTF-8 CSV or first XLSX worksheet before returning students."""
    if not content or len(content) > 8 * 1024 * 1024:
        raise ValueError("الملف فارغ أو يتجاوز ٨ ميغابايت")
    result = []
    with closing(_file_rows(filename, content)) as rows:
        headers = tuple(str(value).strip() for value in next(rows, ()))
        result = (
            roster_students(rows)
            if headers == HEADERS
            else source_students(filename, content, current_statuses)
        )
    if not result:
        raise ValueError("لا يحتوي الملف على طلاب")
    return result


def source_students(
    filename: str, content: bytes, statuses: dict[str, str] | None
) -> list[RosterRow]:
    """Adapt recognized source headers before reusing the canonical row validators."""
    from domain.source_rosters import university_roster
    from .tabular_reader import read_export

    return roster_students(university_roster(read_export(filename, content), statuses))


def roster_students(rows) -> list[RosterRow]:
    """Normalize nonblank students and reject repeated identities with source line numbers."""
    result, seen = [], set()
    for line, values in enumerate(rows, 2):
        if all(value is None or not str(value).strip() for value in values):
            continue
        student = _student_row(values, line)
        if student.number in seen:
            raise ValueError(f"السطر {line}: طالب مكرر أو قيمة غير صالحة")
        seen.add(student.number)
        result.append(student)
    return result
