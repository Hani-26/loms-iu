"""Preview and commit marks from the same section-specific spreadsheet."""
import csv
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from lxml.etree import XMLSyntaxError
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from domain.calculation import auto_mark, validate_mark
from domain.objects import Group, MarkSpec, Role

from .teaching import TeachingService

HEADERS = ("student_number", "question_id", "mark_or_response")
FILE_LIMIT = 2 * 1024 * 1024
ROW_LIMIT = 5000


def spreadsheet_rows(filename: str, content: bytes):
    """Read plain CSV or first-sheet Excel cells, rejecting formulas and oversized files."""
    if not content or len(content) > FILE_LIMIT:
        raise ValueError("ملف الدرجات فارغ أو يتجاوز ٢ ميغابايت")
    try:
        suffix = Path(filename).suffix.lower()
        if suffix == ".csv":
            yield from csv.reader(StringIO(content.decode("utf-8-sig")), strict=True)
        elif suffix == ".xlsx":
            with ZipFile(BytesIO(content)) as archive:
                if sum(entry.file_size for entry in archive.infolist()) > 20 * 1024 * 1024:
                    raise ValueError("ملف Excel كبير جداً بعد فك الضغط")
            workbook = load_workbook(BytesIO(content), read_only=True, data_only=False)
            try:
                for number, row in enumerate(workbook.worksheets[0].iter_rows(min_col=1, max_col=4), 1):
                    if any(cell.data_type in {"f", "e"} for cell in row):
                        raise ValueError(f"Row {number}: formulas and spreadsheet errors are not accepted.")
                    values = tuple(cell.value for cell in row)
                    yield values if values[-1] is not None else values[:3]
            finally:
                workbook.close()
        else:
            raise ValueError("اختر ملف CSV أو XLSX")
    except (UnicodeError, csv.Error, BadZipFile, KeyError, IndexError, XMLSyntaxError, InvalidFileException) as exc:
        raise ValueError("تعذر قراءة ملف الدرجات") from exc


def inspect_marks(group: Group, rows) -> list[dict]:
    """Validate uploaded rows and produce a reviewable change list."""
    rows = iter(rows)
    if tuple(next(rows, ())) != HEADERS:
        raise ValueError("رأس الملف المطلوب: student_number,question_id,mark_or_response")
    students = {student.number: student for student in group.learners}
    questions = {str(item.id): item for item in group.items}
    seen = set()
    changes = []
    for line, raw in enumerate(rows, 2):
        if line > 100001:
            raise ValueError("ملف Excel كبير جداً بعد فك الضغط")
        values = [str(value).strip() if value is not None else "" for value in raw]
        if not any(values):
            continue
        if len(values) != 3:
            raise ValueError(f"Row {line}: expected three columns.")
        number, question_id, entry = values
        student, item = students.get(number), questions.get(question_id)
        if not student or not item or (number, question_id) in seen:
            raise ValueError(f"Row {line}: {number}, question {question_id} is duplicated or outside this section.")
        seen.add((number, question_id))
        if not entry:
            continue
        if len(changes) >= ROW_LIMIT:
            raise ValueError("الحد الأقصى 5000 صف في كل عملية استيراد")
        if entry.startswith("=") or len(entry) > 100:
            raise ValueError(f"Row {line}: invalid value for {number}, question {item.number}.")
        response = entry if item.answer_key else ""
        try:
            value = auto_mark(item, response) if item.answer_key else Decimal(entry)
            validate_mark(value, item.max_mark)
        except (ValueError, InvalidOperation) as exc:
            raise ValueError(f"Row {line}: {number}, question {item.number}: {entry} is invalid (maximum {item.max_mark}).") from exc
        old = student.marks.get(item.id)
        if old == value and student.responses.get(item.id, "") == response:
            continue
        changes.append({
            "student": number, "question": item.number, "assessment": item.assessment_id,
            "enrollment": student.id, "item": item.id, "value": str(value), "response": response,
            "old": None if old is None else str(old), "old_response": student.responses.get(item.id, ""),
            "maximum": str(item.max_mark),
            "question_version": sha256(item.answer_key.encode()).hexdigest(),
        })
    return changes


class MarksImportService(TeachingService):
    """Apply the reviewed batch through the normal marks and audit rules."""

    def preview(self, user_id: int, offering_id: int, section_id: int, filename: str, content: bytes) -> list[dict]:
        """Authorize before inspecting the file. No marks are written."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (_, snapshot):
            return inspect_marks(self.group(snapshot, section_id), spreadsheet_rows(filename, content))

    def preview_faculty(self, user_id: int, offering_id: int, section_id: int,
                        content: bytes, tab: str, student_numbers: str) -> list[dict]:
        """Preview faculty marks using the standard validation and confirmation path."""
        from .faculty_workbook import faculty_marks
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (_, snapshot):
            group = self.group(snapshot, section_id)
            return inspect_marks(group, [HEADERS, *faculty_marks(group, content, tab, student_numbers)])

    def confirm(self, user_id: int, offering_id: int, section_id: int, changes: list[dict]) -> None:
        """Reject stale previews and save all marks in one transaction."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (actor, snapshot):
            group = self.group(snapshot, section_id)
            rows = [(change["student"], change["item"], change["response"] or change["value"]) for change in changes]
            current = inspect_marks(group, [HEADERS, *rows])
            if current != changes:
                raise ValueError("تغيرت البيانات بعد المعاينة. أعد رفع الملف ومعاينته")
            for change in current:
                self._save_mark(actor, offering_id, MarkSpec(
                    change["enrollment"], change["item"], Decimal(change["value"]), change["response"]
                ))
            if current:
                self.update_automatic_grades(actor, offering_id, section_id)
                self.changed(offering_id, section_id)
