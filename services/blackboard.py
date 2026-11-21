"""Column-mapped Blackboard exports using existing mark and grade commands."""

import json
from dataclasses import asdict
from decimal import Decimal
from hashlib import sha256
from domain.objects import MarkSpec, Role
from domain.column_mapping import mapped_changes
from .tabular_reader import read_export
from .marks_import import HEADERS, MarksImportService, inspect_marks


def fingerprint(group) -> str:
    """Bind confirmation to the section marks, setup, roster and grades reviewed."""
    return sha256(json.dumps(asdict(group), sort_keys=True, default=str).encode()).hexdigest()


class BlackboardImportService(MarksImportService):
    """Preview question marks and explicit letter grades without estimating CLO marks."""

    def preview_columns(self, user_id, offering_id, section_id, rows, student_column, mapping):
        """Authorize, validate the mapped preview and bind it to current section data."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (_, snapshot):
            group = self.group(snapshot, section_id)
            mark_rows, grades = mapped_changes(group, rows, student_column, mapping)
            marks = inspect_marks(group, [HEADERS, *mark_rows])
            return {"marks": marks, "grades": grades, "revision": fingerprint(group)}

    def confirm_columns(self, user_id, offering_id, section_id, preview):
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (
            actor,
            snapshot,
        ):
            group = self.group(snapshot, section_id)
            if fingerprint(group) != preview["revision"]:
                raise ValueError("تغيرت بيانات الشعبة بعد المعاينة. أعد المعاينة.")
            self._apply_import_marks(actor, (offering_id, section_id), preview["marks"])
            if preview["grades"]:
                self.save_grades(
                    user_id,
                    offering_id,
                    section_id,
                    {row["enrollment"]: row["value"] for row in preview["grades"]},
                )
            if preview["marks"] or preview["grades"]:
                self.changed(offering_id, section_id)

    def _apply_import_marks(self, actor, scope: tuple[int, int], marks: list[dict]) -> None:
        """Apply the fingerprint-bound marks before updating imported explicit grades."""
        offering_id, section_id = scope
        for change in marks:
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
        if marks:
            self.update_automatic_grades(actor, offering_id, section_id)
