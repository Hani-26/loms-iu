"""Question validation, MCQ marking and exam totals (FR13–15)."""

from decimal import Decimal
from .objects import Item, Learner
from .decimal_math import half_up

D = Decimal


def validate_mark(value: Decimal, maximum: Decimal) -> None:
    """Reject non-finite, negative, excessive, or over-precision marks."""
    if not value.is_finite() or not maximum.is_finite() or maximum <= 0:
        raise ValueError("الدرجة والقيمة القصوى يجب أن تكونا أعداداً صحيحة المعنى")
    if not D(0) <= value <= maximum:
        raise ValueError("الدرجة خارج النطاق: يجب أن تكون بين صفر والدرجة القصوى")
    if value != half_up(value, 2) or maximum != half_up(maximum, 2):
        raise ValueError("الدرجات تقبل منزلتين عشريتين فقط")


def auto_mark(item: Item, response: str) -> Decimal:
    """Exact trimmed MCQ match; empty stored response scores zero (FR13)."""
    if not item.answer_key:
        raise ValueError("السؤال ليس اختياراً من متعدد")
    return item.max_mark if response.strip() == item.answer_key.strip() else D(0)


def exam_total(learner: Learner, items: tuple[Item, ...]) -> Decimal:
    """Count each question once, regardless of outcome-link multiplicity (FR15)."""
    return sum((learner.marks.get(i, D(0)) for i in {q.id for q in items}), D(0))
