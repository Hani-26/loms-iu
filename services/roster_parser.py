"""Validate every roster row before exposing an import preview (NFR10)."""

from contextlib import closing
from domain.objects import RosterRow
from domain.roster_validation import HEADERS, student_row as _student_row
from .roster_reader import _file_rows


def parse_roster(filename: str, content: bytes) -> list[RosterRow]:
    """Validate the complete UTF-8 CSV or first XLSX worksheet before returning students."""
    if not content or len(content) > 8 * 1024 * 1024:
        raise ValueError("الملف فارغ أو يتجاوز ٨ ميغابايت")
    result = []
    seen = set()
    with closing(_file_rows(filename, content)) as rows:
        if tuple(str(value).strip() for value in next(rows, ())) != HEADERS:
            raise ValueError("رأس الملف المطلوب: number,name,status")
        result = roster_students(rows)
    if not result:
        raise ValueError("لا يحتوي الملف على طلاب")
    return result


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
