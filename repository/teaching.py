"""Validated teaching records, outcome links and letter grades."""

from .contracts import TeachingPort

from . import models as m


class TeachingRepository(TeachingPort):
    """Validated teaching records, outcome links and letter grades."""

    def put(self, entity: str, values: dict, identity: dict) -> tuple[int, dict | None]:
        """Create/update one allowlisted entity with model validation."""
        model = {
            "outcome": m.Outcome,
            "assessment": m.Assessment,
            "question": m.Question,
            "mark": m.Mark,
            "narrative": m.NarrativeSection,
        }[entity]
        instance = model.objects.filter(**identity).first()
        previous = model.objects.filter(pk=instance.pk).values().get() if instance else None
        if instance is None:
            instance = model(**identity)
        for key, value in values.items():
            setattr(instance, key, value)
        instance.full_clean()
        instance.save()
        return instance.pk, previous

    def set_links(self, question_id: int, outcome_ids: tuple[int, ...]) -> list[int]:
        """Replace one validated nonempty link set, returning prior IDs."""
        previous = list(
            m.QuestionOutcomeLink.objects.filter(question_id=question_id)
            .order_by("outcome_id")
            .values_list("outcome_id", flat=True)
        )
        m.QuestionOutcomeLink.objects.filter(question_id=question_id).delete()
        m.QuestionOutcomeLink.objects.bulk_create(
            [
                m.QuestionOutcomeLink(question_id=question_id, outcome_id=i)
                for i in sorted(set(outcome_ids))
            ]
        )
        return previous

    def set_grade(self, enrollment_id: int, grade: str, *, override: bool = False) -> str:
        """Persist a service-validated grade and return previous value."""
        enrollment = m.Enrollment.objects.get(pk=enrollment_id)
        old = enrollment.letter_grade
        enrollment.letter_grade = grade
        enrollment.full_clean()
        enrollment.grade_override = override
        enrollment.save(update_fields=["letter_grade", "grade_override"])
        return old
