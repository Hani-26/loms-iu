"""Shared summaries for Excel evidence exports."""

from decimal import Decimal, localcontext

from domain.calculation import GRADES, half_up

GRADE_LABELS = dict(zip(GRADES, ("أ+", "أ", "ب+", "ب", "ج+", "ج", "د+", "د", "هـ")))


def course_mean(groups: tuple) -> Decimal | None:
    """Average comparable percentages for finished students with complete marks."""
    with localcontext() as context:
        context.prec = 50
        scores = []
        for group in groups:
            maximum = sum((item.max_mark for item in group.items), Decimal(0))
            if maximum <= 0:
                continue
            for learner in group.learners:
                if learner.status != "active" or learner.letter_grade not in GRADES:
                    continue
                if all(item.id in learner.marks for item in group.items):
                    earned = sum((learner.marks[item.id] for item in group.items), Decimal(0))
                    scores.append(earned * 100 / maximum)
        return half_up(sum(scores) / len(scores), 4) if scores else None
