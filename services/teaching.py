"""Assigned-instructor assessment, linking, marking, and grade commands."""

from domain.revisions import require_revision
from domain.questions import validate_question
from domain.calculation import GRADES, auto_mark, automatic_grade
from domain.mark_batches import changed_marks
from domain.marking import mcq_rekey_specs
from domain.grade_updates import planned_grades
from domain.objects import GradeUpdate
from domain.objects import Actor, AuditChange, AssessmentKind, Item, MarkSpec, QuestionSpec, Role
from .base import BaseService


class TeachingService(BaseService):
    """FR3, FR10-15: all IDs are resolved within the authorized section."""

    def add_assessment(self, user_id: int, offering_id: int, section_id: int, kind: str) -> int:
        """Create required or optional assessment; required exams are unique."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (_, snapshot):
            self.group(snapshot, section_id)
            if kind not in AssessmentKind:
                raise ValueError("نوع التقييم غير صالح")
            if kind in ("midterm", "final") and any(
                a["kind"] == kind for a in self.group(snapshot, section_id).assessments
            ):
                raise ValueError("الاختبار موجود بالفعل")
            key, _ = self.repository.teaching.put(
                "assessment", {"section_id": section_id, "kind": kind}, {"id": None}
            )
            self.changed(offering_id, section_id)
            return key

    def save_question(
        self, user_id: int, offering_id: int, section_id: int, spec: QuestionSpec
    ) -> int:
        """Require at least one same-offering outcome and preserve existing mark validity."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (
            actor,
            snapshot,
        ):
            group = self.group(snapshot, section_id)
            old = validate_question(snapshot, group, spec)
            identity = (
                {"id": spec.id}
                if spec.id
                else {"assessment_id": spec.assessment_id, "number": spec.number}
            )
            key, _ = self.repository.teaching.put(
                "question",
                {
                    "assessment_id": spec.assessment_id,
                    "number": spec.number,
                    "max_mark": spec.max_mark,
                    "answer_key": spec.answer_key.strip(),
                },
                identity,
            )
            old_links = self.repository.teaching.set_links(key, spec.outcome_ids)
            self.audit(
                actor,
                offering_id,
                AuditChange("question", key, "links", old_links, sorted(set(spec.outcome_ids))),
            )
            if (
                old
                and spec.answer_key
                and (old.answer_key != spec.answer_key or old.max_mark != spec.max_mark)
            ):
                item = Item(
                    key,
                    spec.assessment_id,
                    spec.number,
                    spec.max_mark,
                    spec.outcome_ids,
                    spec.answer_key,
                )
                for mark in mcq_rekey_specs(group, item):
                    self._save_mark(actor, offering_id, mark)
            self.update_automatic_grades(actor, offering_id, section_id)
            self.changed(offering_id, section_id)
            return key

    def _save_mark(
        self,
        actor: Actor,
        offering_id: int,
        spec: MarkSpec,
        *,
        source: str = "entered",
        reason: str = ""
    ) -> None:
        """Persist one validated mark with previous numeric value in audit."""
        key, previous = self.repository.teaching.put(
            "mark",
            {"value": spec.value, "response": spec.response, "source": source},
            {"enrollment_id": spec.enrollment_id, "question_id": spec.question_id},
        )
        self.audit(
            actor,
            offering_id,
            AuditChange(
                "mark", key, "value", previous["value"] if previous else None, spec.value, reason
            ),
        )
        self.audit(
            actor,
            offering_id,
            AuditChange(
                "mark", key, "source", previous["source"] if previous else "entered", source, reason
            ),
        )

    def save_marks(
        self,
        user_id: int,
        offering_id: int,
        section_id: int,
        marks: tuple[MarkSpec, ...],
        expected_revision: str | None = None,
    ) -> None:
        """Validate the whole submitted mark batch, then write atomically (FR13-14)."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (
            actor,
            snapshot,
        ):
            group = self.group(snapshot, section_id)
            require_revision(group, expected_revision)
            changes = changed_marks(group, marks)
            for mark in changes:
                self._save_mark(actor, offering_id, mark)
            if changes:
                self.update_automatic_grades(actor, offering_id, section_id)
                self.changed(offering_id, section_id)

    def save_grades(
        self,
        user_id: int,
        offering_id: int,
        section_id: int,
        grades: dict[int, str],
        expected_revision: str | None = None,
    ) -> None:
        """Save overrides or restore automatic calculation for selected students."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (
            actor,
            snapshot,
        ):
            group = self.group(snapshot, section_id)
            require_revision(group, expected_revision)
            changes = planned_grades(group, grades)
            for change in changes:
                self._apply_grade(actor, offering_id, change)
            if changes:
                self.changed(offering_id, section_id)

    def _apply_grade(self, actor: Actor, offering_id: int, change: GradeUpdate) -> None:
        """Persist one reviewed grade and audit its numeric-letter and override decisions."""
        learner = change.learner
        enrollment_id, grade, override = learner.id, change.letter_grade, change.override
        old = self.repository.teaching.set_grade(enrollment_id, grade, override=override)
        self.audit(
            actor,
            offering_id,
            AuditChange(
                "enrollment",
                enrollment_id,
                "grade_override",
                learner.grade_override,
                override,
            ),
        )
        self.audit(
            actor,
            offering_id,
            AuditChange("enrollment", enrollment_id, "letter_grade", old, grade),
        )
