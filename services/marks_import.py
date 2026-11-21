"""Preview and commit marks from the same section-specific spreadsheet."""

import csv
from decimal import Decimal
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from lxml.etree import XMLSyntaxError
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from domain.mark_import import HEADERS, inspect_marks
from domain.objects import MarkSpec, Role

from .teaching import TeachingService

from .tabular_reader import FILE_LIMIT


def spreadsheet_rows(filename: str, content: bytes):
    """Read plain CSV or first-sheet Excel cells, rejecting formulas and oversized files."""
    if not content or len(content) > FILE_LIMIT:
        raise ValueError("ملف الدرجات فارغ أو يتجاوز ٢ ميغابايت")
    try:
        suffix = Path(filename).suffix.lower()
        if suffix == ".csv":
            yield from csv.reader(StringIO(content.decode("utf-8-sig")), strict=True)
        elif suffix == ".xlsx":
            yield from excel_mark_rows(content)
        else:
            raise ValueError("اختر ملف CSV أو XLSX")
    except (
        UnicodeError,
        csv.Error,
        BadZipFile,
        KeyError,
        IndexError,
        XMLSyntaxError,
        InvalidFileException,
    ) as exc:
        raise ValueError("تعذر قراءة ملف الدرجات") from exc


class MarksImportService(TeachingService):
    """Apply the reviewed batch through the normal marks and audit rules."""

    def preview(
        self, user_id: int, offering_id: int, section_id: int, filename: str, content: bytes
    ) -> list[dict]:
        """Authorize before inspecting the file. No marks are written."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (_, snapshot):
            return inspect_marks(
                self.group(snapshot, section_id), spreadsheet_rows(filename, content)
            )

    def preview_faculty(
        self,
        user_id: int,
        offering_id: int,
        section_id: int,
        content: bytes,
        tab: str,
        student_numbers: str,
    ) -> list[dict]:
        """Preview faculty marks using the standard validation and confirmation path."""
        from .faculty_workbook import faculty_marks

        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (_, snapshot):
            group = self.group(snapshot, section_id)
            return inspect_marks(
                group, [HEADERS, *faculty_marks(group, content, tab, student_numbers)]
            )

    def confirm(self, user_id: int, offering_id: int, section_id: int, changes: list[dict]) -> None:
        """Reject stale previews and save all marks in one transaction."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (
            actor,
            snapshot,
        ):
            group = self.group(snapshot, section_id)
            rows = [
                (change["student"], change["item"], change["response"] or change["value"])
                for change in changes
            ]
            current = inspect_marks(group, [HEADERS, *rows])
            if current != changes:
                raise ValueError("تغيرت البيانات بعد المعاينة. أعد رفع الملف ومعاينته")
            for change in current:
                self._save_mark(
                    actor,
                    offering_id,
                    MarkSpec(
                        change["enrollment"],
                        change["item"],
                        Decimal(change["value"]),
                        change["response"],
                    ),
                )
            if current:
                self.update_automatic_grades(actor, offering_id, section_id)
                self.changed(offering_id, section_id)


def excel_mark_rows(content: bytes):
    """Read four bounded columns while guaranteeing workbook closure on parser failure."""
    with ZipFile(BytesIO(content)) as archive:
        if sum(entry.file_size for entry in archive.infolist()) > 20 * 1024 * 1024:
            raise ValueError("ملف Excel كبير جداً بعد فك الضغط")
    workbook = load_workbook(BytesIO(content), read_only=True, data_only=False)
    try:
        for number, row in enumerate(workbook.worksheets[0].iter_rows(min_col=1, max_col=4), 1):
            yield mark_cell_values(row, number)
    finally:
        workbook.close()


def mark_cell_values(row, number: int) -> tuple:
    """Reject formula/error cells before trimming only the unused fourth column."""
    if any(cell.data_type in {"f", "e"} for cell in row):
        raise ValueError(f"Row {number}: formulas and spreadsheet errors are not accepted.")
    values = tuple(cell.value for cell in row)
    return values if values[-1] is not None else values[:3]
