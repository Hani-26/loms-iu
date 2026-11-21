"""Pure preparation of final-grade overrides and automatic-grade restoration."""

from .calculation import GRADES, automatic_grade
from .objects import GradeUpdate, Group, Item, Learner


def planned_grades(group: Group, grades: dict[int, str]) -> list[GradeUpdate]:
    """Validate all grade choices before exposing any updates to the write service."""
    learners = {s.id: s for s in group.learners}
    validate_grade_choices(learners, grades)
    changes = []
    for enrollment_id, grade in grades.items():
        change = grade_update(learners[enrollment_id], group.items, grade)
        if change is not None:
            changes.append(change)
    return changes


def grade_update(learner: Learner, items: tuple[Item, ...], grade: str) -> GradeUpdate | None:
    """Resolve an automatic/explicit choice and omit an unchanged saved decision."""
    override = grade not in ("auto", "")
    if not override:
        _, grade = automatic_grade(learner, items)
    if grade == learner.letter_grade and override == learner.grade_override:
        return None
    return GradeUpdate(learner, grade, override)


def validate_grade_choices(learners: dict, grades: dict[int, str]) -> None:
    """Require local enrollment IDs and either an allowed letter grade or automatic choice."""
    if not set(grades) <= learners.keys() or any(
        g not in (*GRADES, "", "auto") for g in grades.values()
    ):
        raise ValueError("تقدير أو طالب غير صالح")
