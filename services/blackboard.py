"""Column-mapped Blackboard exports using existing mark and grade commands."""

import json
from dataclasses import asdict
from decimal import Decimal
from hashlib import sha256
from domain.objects import MarkSpec, Role
from domain.column_mapping import mapped_changes
from domain.assessment_columns import (
    identified_rows,
    assessment_estimates,
    validate_destinations,
    validate_estimate_plan,
)
from .tabular_reader import read_export
from .marks_import import HEADERS, MarksImportService, inspect_marks


def fingerprint(group) -> str:
    """Bind confirmation to the section marks, setup, roster and grades reviewed."""
    return sha256(json.dumps(asdict(group), sort_keys=True, default=str).encode()).hexdigest()


def split_mapping(mapping: dict[int, str]) -> tuple[dict, dict]:
    """Partition explicit aggregate destinations from direct question/letter-grade targets."""
    estimates = {
        column: target for column, target in mapping.items() if target.startswith("assessment:")
    }
    ordinary = {
        column: target for column, target in mapping.items() if target and column not in estimates
    }
    return ordinary, estimates


def question_preview(group, rows: list, student_column: int, mapping: dict) -> tuple:
    """Reuse the existing numeric/MCQ validation path for selected direct columns."""
    if not mapping:
        return [], []
    mark_rows, grades = mapped_changes(group, rows, student_column, mapping)
    return inspect_marks(group, [HEADERS, *mark_rows]), grades


def mapped_preview(group, rows: list, student_column: int, mapping: dict, maxima: dict) -> dict:
    """Build all changes from one validated, immutable section snapshot."""
    validate_destinations(group, len(rows[0]), student_column, mapping)
    rows, omitted = identified_rows(rows, student_column)
    ordinary, estimated = split_mapping(mapping)
    marks, grades = question_preview(group, rows, student_column, ordinary)
    estimates = assessment_estimates(group, rows, student_column, estimated, maxima)
    return {
        "marks": marks,
        "grades": grades,
        "estimates": estimates,
        "omitted": omitted,
        "revision": fingerprint(group),
    }


def imported_mark(change: dict) -> MarkSpec:
    """Deserialize direct and estimated cell values through one exact Decimal boundary."""
    return MarkSpec(
        change["enrollment"], change["item"], Decimal(change["value"]), change["response"]
    )


class BlackboardImportService(MarksImportService):
    """Preview direct marks/grades and explicitly selected proportional assessment estimates."""

    def preview_columns(
        self, user_id, offering_id, section_id, rows, student_column, mapping, maxima=None
    ):
        """Authorize, validate the mapped preview and bind it to current section data."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (_, snapshot):
            return mapped_preview(
                self.group(snapshot, section_id), rows, student_column, mapping, maxima or {}
            )

    def confirm_columns(self, user_id, offering_id, section_id, preview):
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (
            actor,
            snapshot,
        ):
            group = self.group(snapshot, section_id)
            if fingerprint(group) != preview["revision"]:
                raise ValueError("تغيرت بيانات الشعبة بعد المعاينة. أعد المعاينة.")
            validate_estimate_plan(group, preview.get("estimates", []))
            self._apply_import_marks(actor, (offering_id, section_id), preview["marks"])
            self._apply_estimates(actor, (offering_id, section_id), preview.get("estimates", []))
            if preview["grades"]:
                self.save_grades(
                    user_id,
                    offering_id,
                    section_id,
                    {row["enrollment"]: row["value"] for row in preview["grades"]},
                )
            if any((preview["marks"], preview["grades"], preview.get("estimates"))):
                self.changed(offering_id, section_id)

    def _apply_estimates(self, actor, scope: tuple[int, int], estimates: list[dict]) -> None:
        """Store explicitly confirmed assessment estimates with their source score in audit."""
        offering_id, section_id = scope
        for change in estimates:
            self._save_mark(
                actor,
                offering_id,
                imported_mark(change),
                source="overall",
                reason=f"Blackboard assessment estimate {change['earned']}/{change['maximum']}",
            )
        if estimates:
            self.update_automatic_grades(actor, offering_id, section_id)

    def _apply_import_marks(self, actor, scope: tuple[int, int], marks: list[dict]) -> None:
        """Apply the fingerprint-bound marks before updating imported explicit grades."""
        offering_id, section_id = scope
        for change in marks:
            self._save_mark(
                actor,
                offering_id,
                imported_mark(change),
            )
        if marks:
            self.update_automatic_grades(actor, offering_id, section_id)
