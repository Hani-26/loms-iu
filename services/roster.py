"""NFR10 strict file parsing before a single transactional roster import."""

import csv
from collections.abc import Iterator, Sequence
from contextlib import closing
from dataclasses import asdict
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile
from lxml.etree import XMLSyntaxError
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from domain.objects import Actor, AuditChange, Group, Role, RosterRow, Status
from domain.revisions import require_revision
from .base import BaseService


HEADERS = ("number", "name", "status")


def _worksheet_rows(content: bytes) -> Iterator[Sequence[object]]:
    """Read actual worksheet cells even when a spreadsheet editor saved stale dimensions."""
    with ZipFile(BytesIO(content)) as archive:
        if sum(entry.file_size for entry in archive.infolist()) > 40 * 1024 * 1024:
            raise ValueError("ملف Excel كبير جداً بعد فك الضغط")
    book = load_workbook(BytesIO(content), read_only=True, data_only=False)
    try:
        sheet = book.worksheets[0]
        sheet.reset_dimensions()
        yield from sheet.iter_rows(values_only=True)
    finally:
        book.close()


def _file_rows(filename: str, content: bytes) -> Iterator[Sequence[object]]:
    """Decode the supported file types and translate file-reader errors for the import form."""
    suffix = Path(filename).suffix.lower()
    try:
        if suffix == ".csv":
            yield from csv.reader(StringIO(content.decode("utf-8-sig")), strict=True)
        elif suffix == ".xlsx":
            yield from _worksheet_rows(content)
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
        OSError,
    ) as exc:
        raise ValueError("تعذر قراءة ملف الطلاب") from exc


def _student_row(values: Sequence[object], line: int) -> RosterRow:
    """Validate and normalize a single entry for both manual entry and file import."""
    if len(values) != len(HEADERS) or any(value is None for value in values):
        raise ValueError(f"السطر {line}: ثلاثة حقول مطلوبة")
    number, name, status = (str(value).strip() for value in values)
    valid_number = 0 < len(number) <= 40 and not number.startswith("=")
    valid_name = 0 < len(name) <= 200 and not name.startswith("=")
    if not valid_number or not valid_name or status not in Status:
        raise ValueError(f"السطر {line}: طالب مكرر أو قيمة غير صالحة")
    return RosterRow(number, name, status)


def parse_roster(filename: str, content: bytes) -> list[RosterRow]:
    """Validate the complete UTF-8 CSV or first XLSX worksheet before returning students."""
    if not content or len(content) > 8 * 1024 * 1024:
        raise ValueError("الملف فارغ أو يتجاوز ٨ ميغابايت")
    result = []
    seen = set()
    with closing(_file_rows(filename, content)) as rows:
        if tuple(str(value).strip() for value in next(rows, ())) != HEADERS:
            raise ValueError("رأس الملف المطلوب: number,name,status")
        for line, values in enumerate(rows, 2):
            if all(value is None or not str(value).strip() for value in values):
                continue
            student = _student_row(values, line)
            if student.number in seen:
                raise ValueError(f"السطر {line}: طالب مكرر أو قيمة غير صالحة")
            seen.add(student.number)
            result.append(student)
    if not result:
        raise ValueError("لا يحتوي الملف على طلاب")
    return result


class ImportService(BaseService):
    """Imports are upserts; rejected files restore the entire pre-import database state."""

    def preview(
        self, user_id: int, offering_id: int, section_id: int, filename: str, content: bytes
    ) -> dict:
        """Validate the entire upload and prepare changes without writing records."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (_, snapshot):
            rows = [asdict(row) for row in parse_roster(filename, content)]
            return self._preview(self.group(snapshot, section_id), rows)

    def _preview(self, group, rows: list[dict]) -> dict:
        """Compare uploaded identities with the current section and shared roster."""
        conflicts = self.repository.roster.roster_name_conflicts(rows)
        if conflicts:
            raise ValueError("Student number/name conflict: " + ", ".join(conflicts))
        duplicates = self.repository.roster.roster_section_conflicts(
            group.id, [r["number"] for r in rows]
        )
        if duplicates:
            raise ValueError(
                "Already enrolled in another section of this course: " + ", ".join(duplicates)
            )
        current = {student.number: student for student in group.learners}
        changes = []
        for row in rows:
            old = current.get(row["number"])
            changes.append(
                {
                    **row,
                    "previous": old.status if old else None,
                    "action": (
                        "add"
                        if old is None
                        else "unchanged" if old.status == row["status"] else "update"
                    ),
                }
            )
        return {
            "rows": rows,
            "changes": changes,
            "baseline": sorted((s.number, s.name, s.status) for s in group.learners),
        }

    def confirm(self, user_id: int, offering_id: int, section_id: int, preview: dict) -> int:
        """Reauthorize and reject stale previews before the atomic import."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (
            actor,
            snapshot,
        ):
            group = self.group(snapshot, section_id)
            current = self._preview(group, preview["rows"])
            # JSON signing converts tuples into lists.
            import json

            if json.loads(json.dumps(current)) != json.loads(json.dumps(preview)):
                raise ValueError("تغيرت البيانات بعد المعاينة. أعد رفع الملف ومعاينته")
            return self._apply_changes(actor, offering_id, group, current["changes"])

    def _apply_changes(
        self, actor: Actor, offering_id: int, group: Group, changes: list[dict]
    ) -> int:
        """Apply reviewed differences, auditing status changes before invalidating sign-off."""
        changed = [entry for entry in changes if entry["action"] != "unchanged"]
        if not changed:
            return 0
        rows = [{key: entry[key] for key in HEADERS} for entry in changed]
        self.repository.roster.import_roster(group.id, rows)
        enrollments = {learner.number: learner.id for learner in group.learners}
        for entry in changed:
            if entry["action"] == "update":
                self.audit(
                    actor,
                    offering_id,
                    AuditChange(
                        "enrollment",
                        enrollments[entry["number"]],
                        "status",
                        entry["previous"],
                        entry["status"],
                    ),
                )
        self.update_automatic_grades(actor, offering_id, group.id)
        self.changed(offering_id, group.id)
        return len(changed)

    def import_file(
        self, user_id: int, offering_id: int, section_id: int, filename: str, content: bytes
    ) -> int:
        """Parse inside the authorized write boundary, commit all records together."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (
            actor,
            snapshot,
        ):
            group = self.group(snapshot, section_id)
            rows = [asdict(row) for row in parse_roster(filename, content)]
            self._apply_changes(actor, offering_id, group, self._preview(group, rows)["changes"])
            return len(rows)

    def add_student(
        self, user_id: int, offering_id: int, section_id: int, student: RosterRow
    ) -> None:
        """Add one student without overwriting an existing enrollment or status."""
        row = _student_row((student.number, student.name, student.status), 2)
        rows = [asdict(row)]
        with self.writing(
            user_id, offering_id, (Role.INSTRUCTOR, Role.ADMINISTRATOR), section_id
        ) as (actor, snapshot):
            group = self.group(snapshot, section_id)
            if any(learner.number == row.number for learner in group.learners):
                raise ValueError("الطالب مسجل بالفعل في هذه الشعبة.")
            self._apply_changes(actor, offering_id, group, self._preview(group, rows)["changes"])

    def change_status(
        self,
        user_id: int,
        offering_id: int,
        section_id: int,
        enrollment_id: int,
        status: str,
        expected_revision: str,
    ) -> None:
        """Keep marks and audit a status change under the offering write lock."""
        with self.writing(
            user_id, offering_id, (Role.INSTRUCTOR, Role.ADMINISTRATOR), section_id
        ) as (actor, snapshot):
            group = self.group(snapshot, section_id)
            require_revision(group, expected_revision)
            student = next((row for row in group.learners if row.id == enrollment_id), None)
            if student is None or status not in Status:
                raise ValueError("طالب أو حالة غير صالحة.")
            if status == student.status:
                return
            self.repository.roster.set_enrollment_status(enrollment_id, status)
            self.audit(
                actor,
                offering_id,
                AuditChange("enrollment", enrollment_id, "status", student.status, status),
            )
            self.update_automatic_grades(actor, offering_id, section_id)
            self.changed(offering_id, section_id)
