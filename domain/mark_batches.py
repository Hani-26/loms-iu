"""Validate and normalize a whole mark command before any storage changes."""

from dataclasses import replace
from .objects import Group, MarkSpec
from .marking import auto_mark, validate_mark


def changed_marks(group: Group, marks: tuple[MarkSpec, ...]) -> list[MarkSpec]:
    """Reject foreign/duplicate cells and retain only changed numeric values or responses."""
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
        item = questions[mark.question_id]
        value = auto_mark(item, mark.response) if item.answer_key else mark.value
        if value is None:
            raise ValueError("درجة السؤال اليدوي مطلوبة")
        validate_mark(value, item.max_mark)
        normalized.append(replace(mark, value=value))
    # A changed MCQ response still matters when its numeric score remains zero.
    learners = {row.id: row for row in group.learners}
    return [
        mark
        for mark in normalized
        if learners[mark.enrollment_id].marks.get(mark.question_id) != mark.value
        or learners[mark.enrollment_id].responses.get(mark.question_id, "") != mark.response
    ]
