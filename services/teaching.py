"""Assigned-instructor assessment, linking, marking, and grade commands."""

from dataclasses import replace
from decimal import Decimal
from domain.revisions import require_revision
from domain.calculation import GRADES, auto_mark, automatic_grade, validate_mark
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
            if spec.assessment_id not in {a["id"] for a in group.assessments}:
                raise ValueError("الاختبار لا ينتمي إلى الشعبة")
            if not spec.outcome_ids or not set(spec.outcome_ids) <= {
                o.id for o in snapshot.objectives
            }:
                raise ValueError("يجب ربط السؤال بمخرج واحد على الأقل من المقرر")
            validate_mark(Decimal(0), spec.max_mark)
            old = next((q for q in group.items if q.id == spec.id), None)
            if spec.id and (not old or old.assessment_id != spec.assessment_id):
                raise ValueError("السؤال لا ينتمي إلى الاختبار")
            for student in group.learners:
                if spec.id in student.marks:
                    validate_mark(student.marks[spec.id], spec.max_mark)
                    if old and bool(old.answer_key) != bool(spec.answer_key):
                        raise ValueError("لا يمكن تغيير نوع سؤال له درجات محفوظة")
            identity = (
                {"id": spec.id}
                if spec.id
                else {"assessment_id": spec.assessment_id, "number": spec.number}
            )
            if not spec.id and any(
                q.assessment_id == spec.assessment_id and q.number == spec.number
                for q in group.items
            ):
                raise ValueError("رقم السؤال مكرر")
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
                for student in group.learners:
                    if key in student.marks:
                        response = student.responses[key]
                        value = auto_mark(item, response)
                        self._save_mark(
                            actor, offering_id, MarkSpec(student.id, key, value, response)
                        )
            self.update_automatic_grades(actor, offering_id, section_id)
            self.changed(offering_id, section_id)
            return key

    def _save_mark(self, actor: Actor, offering_id: int, spec: MarkSpec) -> None:
        """Persist one validated mark with previous numeric value in audit."""
        key, previous = self.repository.teaching.put(
            "mark",
            {"value": spec.value, "response": spec.response},
            {"enrollment_id": spec.enrollment_id, "question_id": spec.question_id},
        )
        self.audit(
            actor,
            offering_id,
            AuditChange("mark", key, "value", previous["value"] if previous else None, spec.value),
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
            questions = {q.id: q for q in group.items}
            enrollments = {s.id for s in group.learners}
            normalized = []
            seen = set()
            for mark in marks:
                pair = (mark.enrollment_id, mark.question_id)
                if (
                    mark.enrollment_id not in enrollments
                    or mark.question_id not in questions
                    or pair in seen
                ):
                    raise ValueError("الدرجة مكررة أو تخص طالباً أو سؤالاً خارج الشعبة")
                seen.add(pair)
                item = questions[mark.question_id]
                value = auto_mark(item, mark.response) if item.answer_key else mark.value
                if value is None:
                    raise ValueError("درجة السؤال اليدوي مطلوبة")
                validate_mark(value, item.max_mark)
                normalized.append(replace(mark, value=value))
            learners = {row.id: row for row in group.learners}
            changed_marks = [
                mark
                for mark in normalized
                if learners[mark.enrollment_id].marks.get(mark.question_id) != mark.value
                or learners[mark.enrollment_id].responses.get(mark.question_id, "") != mark.response
            ]
            for mark in changed_marks:
                self._save_mark(actor, offering_id, mark)
            if changed_marks:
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
            learners = {s.id: s for s in group.learners}
            if not set(grades) <= learners.keys() or any(
                g not in (*GRADES, "", "auto") for g in grades.values()
            ):
                raise ValueError("تقدير أو طالب غير صالح")
            changed = False
            for enrollment_id, grade in grades.items():
                learner = learners[enrollment_id]
                override = grade not in ("auto", "")
                if not override:
                    _, grade = automatic_grade(learner, group.items)
                if grade == learner.letter_grade and override == learner.grade_override:
                    continue
                changed = True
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
            if changed:
                self.changed(offering_id, section_id)
