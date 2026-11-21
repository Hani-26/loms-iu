"""Validate and normalize a whole mark command before any storage changes."""

from dataclasses import replace
from .objects import Group, Item, Learner, MarkSpec
from .marking import auto_mark, validate_mark


def normalized_marks(group: Group, marks: tuple[MarkSpec, ...]) -> list[MarkSpec]:
    """Validate every cell identity before normalizing its numeric value."""
    questions = {q.id: q for q in group.items}
    enrollments = {s.id for s in group.learners}
    normalized = []
    # Validate the entire command before returning any changes to the transactional service.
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
        normalized.append(normalized_mark(questions[mark.question_id], mark))
    return normalized


def normalized_mark(item: Item, mark: MarkSpec) -> MarkSpec:
    """Apply MCQ marking or require a valid manual value for this question."""
    value = auto_mark(item, mark.response) if item.answer_key else mark.value
    if value is None:
        raise ValueError("درجة السؤال اليدوي مطلوبة")
    validate_mark(value, item.max_mark)
    return replace(mark, value=value)


def mark_changed(learner: Learner, mark: MarkSpec) -> bool:
    """A changed MCQ response remains significant even when its score is unchanged."""
    return (
        learner.marks.get(mark.question_id) != mark.value
        or learner.responses.get(mark.question_id, "") != mark.response
    )


def changed_marks(group: Group, marks: tuple[MarkSpec, ...]) -> list[MarkSpec]:
    """Reject foreign/duplicate cells and retain only changed numeric values or responses."""
    normalized = normalized_marks(group, marks)
    # A changed MCQ response still matters when its numeric score remains zero.
    learners = {row.id: row for row in group.learners}
    return [mark for mark in normalized if mark_changed(learners[mark.enrollment_id], mark)]
