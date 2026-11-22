"""Authorized preview, confirmation and atomic application of roster changes."""

from dataclasses import asdict
from domain.objects import Actor, AuditChange, Group, Role, RosterRow, Status
from domain.revisions import require_revision
from domain.roster_validation import HEADERS, student_row as _student_row
from .base import BaseService
from .roster_parser import parse_roster


class ImportService(BaseService):
    """Imports are upserts; rejected files restore the entire pre-import database state."""

    def preview(
        self, user_id: int, offering_id: int, section_id: int, filename: str, content: bytes
    ) -> dict:
        """Validate the entire upload and prepare changes without writing records."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (_, snapshot):
            group = self.group(snapshot, section_id)
            rows = parse_for_group(group, filename, content)
            return self._preview(group, rows)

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
        changes = roster_changes(group, rows)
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
        rows = roster_records(changed)
        self.repository.roster.import_roster(group.id, rows)
        for change in roster_status_audits(group, changed):
            self.audit(actor, offering_id, change)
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
            rows = parse_for_group(group, filename, content)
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
            student = group.learner(enrollment_id)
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


def parse_for_group(group: Group, filename: str, content: bytes) -> list[dict]:
    """Preserve existing statuses when Blackboard supplies identities without status data."""
    return [
        asdict(row)
        for row in parse_roster(
            filename, content, current_statuses={s.number: s.status for s in group.learners}
        )
    ]


def roster_changes(group: Group, rows: list[dict]) -> list[dict]:
    """Compare only status changes; shared identity conflicts are checked by the repository."""
    current = {student.number: student for student in group.learners}
    return [roster_change(row, current.get(row["number"])) for row in rows]


def roster_status_audits(group: Group, changed: list[dict]) -> list[AuditChange]:
    """Preserve prior statuses only for updated existing enrollments."""
    audits = []
    enrollments = {learner.number: learner.id for learner in group.learners}
    for entry in changed:
        if entry["action"] == "update":
            audits.append(
                AuditChange(
                    "enrollment",
                    enrollments[entry["number"]],
                    "status",
                    entry["previous"],
                    entry["status"],
                ),
            )
    return audits


def roster_change(row: dict, old) -> dict:
    """Describe one add, unchanged enrollment or status update using the original preview shape."""
    return {
        **row,
        "previous": old.status if old else None,
        "action": (
            "add" if old is None else "unchanged" if old.status == row["status"] else "update"
        ),
    }


def roster_records(changes: list[dict]) -> list[dict]:
    """Strip preview metadata before passing the exact roster record contract to storage."""
    return [{key: entry[key] for key in HEADERS} for entry in changes]
