"""Shared manual-entry and roster-file student validation (NFR10)."""

from collections.abc import Sequence
from .objects import RosterRow, Status

HEADERS = ("number", "name", "status")


def student_row(values: Sequence[object], line: int) -> RosterRow:
    """Validate and normalize a single entry for both manual entry and file import."""
    if len(values) != len(HEADERS) or any(value is None for value in values):
        raise ValueError(f"السطر {line}: ثلاثة حقول مطلوبة")
    number, name, status = (str(value).strip() for value in values)
    validate_student_values((number, name, status), line)
    return RosterRow(number, name, status)


def validate_student_values(values: tuple[str, str, str], line: int) -> None:
    """Keep bounded text identifiers/names and the existing enrollment status vocabulary."""
    number, name, status = values
    valid_number = 0 < len(number) <= 40 and not number.startswith("=")
    valid_name = 0 < len(name) <= 200 and not name.startswith("=")
    if not valid_number or not valid_name or status not in Status:
        raise ValueError(f"السطر {line}: طالب مكرر أو قيمة غير صالحة")
