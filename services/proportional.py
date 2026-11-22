"""Preview and confirm instructor-selected overall-score estimates atomically."""

from dataclasses import asdict
from decimal import Decimal
from domain.objects import OverallScore, Role
from domain.proportional_marks import proportional_marks, estimate_cell
from domain.revisions import require_revision, section_revision
from .teaching import TeachingService


def score_command(data: dict) -> OverallScore:
    """Restore Decimal score values from a signed JSON-compatible command."""
    return OverallScore(
        int(data["enrollment_id"]),
        Decimal(data["earned"]),
        Decimal(data["maximum"]),
        data.get("assessment_id"),
    )


def score_preview(group, score: OverallScore) -> dict:
    """Show every affected question, including existing marks and MCQ response replacement."""
    marks = proportional_marks(group, score)
    learner = group.learner(score.enrollment_id)
    return {
        "score": score_payload(score),
        "revision": section_revision(group),
        "changes": [
            {
                **estimate_cell(group, learner, mark),
                "maximum": str(group.question(mark.question_id).max_mark),
            }
            for mark in marks
        ],
    }


def score_payload(score: OverallScore) -> dict:
    """Store exact decimal strings in the expiring signed preview."""
    return {
        key: str(value) if isinstance(value, Decimal) else value
        for key, value in asdict(score).items()
    }


class ProportionalService(TeachingService):
    """Use the same assignment, lock, audit and grade rules as ordinary marking."""

    def preview(self, user_id: int, offering_id: int, section_id: int, score: OverallScore) -> dict:
        """Validate and preview without changing any stored marks."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (_, snapshot):
            return score_preview(self.group(snapshot, section_id), score)

    def confirm(self, user_id: int, offering_id: int, section_id: int, preview: dict) -> None:
        """Recompute a revision-bound plan and store each estimate with its provenance."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (
            actor,
            snapshot,
        ):
            group = self.group(snapshot, section_id)
            require_revision(group, preview["revision"])
            score = score_command(preview["score"])
            if score_preview(group, score) != preview:
                raise ValueError("تغيرت البيانات بعد المعاينة. أعد رفع الملف ومعاينته")
            reason = f"Proportional estimate from overall score {score.earned}/{score.maximum}"
            for mark in proportional_marks(group, score):
                self._save_mark(actor, offering_id, mark, source="overall", reason=reason)
            self.update_automatic_grades(actor, offering_id, section_id)
            self.changed(offering_id, section_id)
