"""NFR10 strict file parsing before a single transactional roster import."""

import csv
from dataclasses import asdict
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile
from openpyxl import load_workbook
from domain.objects import AuditChange, Role, RosterRow, Status
from domain.revisions import require_revision
from .base import BaseService


def parse_roster(filename: str, content: bytes) -> list[RosterRow]:
    """Accept UTF-8 CSV or first-sheet XLSX: number,name,status, without partial writes."""
    if not content or len(content) > 8 * 1024 * 1024:
        raise ValueError("الملف فارغ أو يتجاوز ٨ ميغابايت")
    suffix = Path(filename).suffix.lower()
    try:
        if suffix == ".csv":
            rows = list(csv.reader(StringIO(content.decode("utf-8-sig")), strict=True))
        elif suffix == ".xlsx":
            with ZipFile(BytesIO(content)) as archive:
                if sum(i.file_size for i in archive.infolist()) > 40 * 1024 * 1024:
                    raise ValueError("ملف Excel كبير جداً بعد فك الضغط")
            book = load_workbook(BytesIO(content), read_only=True, data_only=False)
            try:
                rows = list(book.worksheets[0].iter_rows(values_only=True))
            finally:
                book.close()
        else:
            raise ValueError("اختر ملف CSV أو XLSX")
    except (UnicodeError, csv.Error, BadZipFile, KeyError, IndexError) as exc:
        raise ValueError("تعذر قراءة ملف الطلاب") from exc
    if not rows or tuple(str(x).strip() for x in rows[0]) != ("number", "name", "status"):
        raise ValueError("رأس الملف المطلوب: number,name,status")
    result, seen = [], set()
    for index, values in enumerate(rows[1:], 2):
        if all(v is None or str(v).strip() == "" for v in values):
            continue
        if len(values) != 3 or any(v is None for v in values):
            raise ValueError(f"السطر {index}: ثلاثة حقول مطلوبة")
        number, name, status = (str(v).strip() for v in values)
        if (
            not number
            or not name
            or len(number) > 40
            or len(name) > 200
            or status not in Status
            or number in seen
            or any(x.startswith("=") for x in (number, name, status))
        ):
            raise ValueError(f"السطر {index}: طالب مكرر أو قيمة غير صالحة")
        seen.add(number)
        result.append(RosterRow(number, name, status))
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
            current = self._preview(self.group(snapshot, section_id), preview["rows"])
            # JSON signing converts tuples into lists.
            import json

            if json.loads(json.dumps(current)) != json.loads(json.dumps(preview)):
                raise ValueError("تغيرت البيانات بعد المعاينة. أعد رفع الملف ومعاينته")
            changed = [
                row
                for row, delta in zip(current["rows"], current["changes"])
                if delta["action"] != "unchanged"
            ]
            if changed:
                self.repository.roster.import_roster(section_id, changed)
                self.update_automatic_grades(actor, offering_id, section_id)
                self.changed(offering_id, section_id)
            return len(changed)

    def import_file(
        self, user_id: int, offering_id: int, section_id: int, filename: str, content: bytes
    ) -> int:
        """Parse inside the authorized write boundary, commit all records together."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (
            actor,
            snapshot,
        ):
            self.group(snapshot, section_id)
            rows = parse_roster(filename, content)
            count = self.repository.roster.import_roster(section_id, [asdict(r) for r in rows])
            self.update_automatic_grades(actor, offering_id, section_id)
            self.changed(offering_id, section_id)
            return count

    def add_student(
        self, user_id: int, offering_id: int, section_id: int, student: RosterRow
    ) -> None:
        """Add one student without overwriting an existing enrollment or status."""
        import csv

        stream = StringIO()
        writer = csv.writer(stream)
        writer.writerow(("number", "name", "status"))
        writer.writerow((student.number, student.name, student.status))
        rows = [
            asdict(row) for row in parse_roster("student.csv", stream.getvalue().encode("utf-8"))
        ]
        with self.writing(
            user_id, offering_id, (Role.INSTRUCTOR, Role.ADMINISTRATOR), section_id
        ) as (actor, snapshot):
            group = self.group(snapshot, section_id)
            if any(learner.number == rows[0]["number"] for learner in group.learners):
                raise ValueError("الطالب مسجل بالفعل في هذه الشعبة.")
            self._preview(group, rows)
            self.repository.roster.import_roster(section_id, rows)
            self.update_automatic_grades(actor, offering_id, section_id)
            self.changed(offering_id, section_id)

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
