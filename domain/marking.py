"""Question validation, MCQ marking and exam totals (FR13–15)."""

from decimal import Decimal
from .objects import Item, Learner
from .decimal_math import half_up, has_two_places
from .objects import Group, MarkSpec
from collections.abc import Iterator

D = Decimal


def validate_mark(value: Decimal, maximum: Decimal) -> None:
    """Reject non-finite, negative, excessive, or over-precision marks."""
    if not value.is_finite() or not maximum.is_finite() or maximum <= 0:
        raise ValueError("الدرجة والقيمة القصوى يجب أن تكونا أعداداً صحيحة المعنى")
    if not D(0) <= value <= maximum:
        raise ValueError("الدرجة خارج النطاق: يجب أن تكون بين صفر والدرجة القصوى")
    if not has_two_places(value) or not has_two_places(maximum):
        raise ValueError("الدرجات تقبل منزلتين عشريتين فقط")


def auto_mark(item: Item, response: str) -> Decimal:
    """Exact trimmed MCQ match; empty stored response scores zero (FR13)."""
    if not item.answer_key:
        raise ValueError("السؤال ليس اختياراً من متعدد")
    return item.max_mark if response.strip() == item.answer_key.strip() else D(0)


def exam_total(learner: Learner, items: tuple[Item, ...]) -> Decimal:
    """Count each question once, regardless of outcome-link multiplicity (FR15)."""
    return sum((learner.marks.get(i, D(0)) for i in {q.id for q in items}), D(0))


def mcq_rekey_specs(group: Group, item: Item) -> Iterator[MarkSpec]:
    """Recalculate existing responses after an MCQ key or maximum changes."""
    for student in group.learners:
        if item.id in student.marks and item.id not in student.estimated_marks:
            response = student.responses[item.id]
            yield MarkSpec(student.id, item.id, auto_mark(item, response), response)
