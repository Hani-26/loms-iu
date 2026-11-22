"""Explicit proportional estimates; outcome aggregation continues to use its normal rules."""

from decimal import Decimal, localcontext
from .decimal_math import half_up
from .marking import validate_mark
from .objects import Group, MarkSpec, OverallScore, Item, Learner


def proportional_marks(group: Group, score: OverallScore) -> tuple[MarkSpec, ...]:
    """Fill each scoped question with earned/maximum, rounded half-up to two places."""
    items = score_items(group, score)
    validate_score_scope(group, score, items)
    return tuple(estimated_mark(q, score) for q in items)


def score_items(group: Group, score: OverallScore) -> tuple:
    """Select all questions or exactly the assessment explicitly chosen by the instructor."""
    return tuple(
        q
        for q in group.items
        if score.assessment_id is None or q.assessment_id == score.assessment_id
    )


def validate_score_scope(group: Group, score: OverallScore, items: tuple) -> None:
    """Reject invalid ratios, foreign enrollments and absent or unlinked questions."""
    validate_mark(score.earned, score.maximum)
    if group.learner(score.enrollment_id) is None:
        raise ValueError("الطالب لا ينتمي إلى هذه الشعبة.")
    if not items or any(not q.outcome_ids for q in items):
        raise ValueError("أضف الأسئلة واربط كل سؤال بمخرجات التعلم أولاً.")


def estimated_mark(item: Item, score: OverallScore) -> MarkSpec:
    """Create one numeric estimate without inventing an MCQ answer."""
    with localcontext() as context:
        context.prec = 50
        return MarkSpec(
            score.enrollment_id, item.id, half_up(item.max_mark * score.earned / score.maximum, 2)
        )


def estimate_cell(group: Group, learner: Learner, mark: MarkSpec) -> dict:
    """Share the same immutable before/after cell schema between manual and file previews."""
    item = group.question(mark.question_id)
    previous = learner.marks.get(mark.question_id)
    return {
        "enrollment": learner.id,
        "student": learner.number,
        "item": item.id,
        "question": item.number,
        "assessment": item.assessment_id,
        "old": str(previous) if previous is not None else None,
        "value": str(mark.value),
        "response": "",
    }
