"""Shared summaries for Excel evidence exports."""

from decimal import Decimal, localcontext

from domain.calculation import GRADES, half_up
from domain.grading import is_finished

GRADE_LABELS = dict(zip(GRADES, ("أ+", "أ", "ب+", "ب", "ج+", "ج", "د+", "د", "هـ")))


def course_mean(groups: tuple) -> Decimal | None:
    """Average comparable percentages for finished students with complete marks."""
    with localcontext() as context:
        context.prec = 50
        scores = []
        for group in groups:
            scores.extend(finished_scores(group))
        return half_up(sum(scores) / len(scores), 4) if scores else None


def finished_scores(group) -> list[Decimal]:
    """Collect complete finished-student percentages for one comparable section."""
    scores = []
    maximum = sum((item.max_mark for item in group.items), Decimal(0))
    if maximum <= 0:
        return []
    for learner in group.learners:
        score = finished_percentage(learner, group.items, maximum)
        if score is not None:
            scores.append(score)
    return scores


def finished_percentage(learner, items: tuple, maximum: Decimal) -> Decimal | None:
    """Include only active graded students whose configured question marks are complete."""
    if not is_finished(learner):
        return None
    if learner.has_marks_for(items):
        earned = sum((learner.marks[item.id] for item in items), Decimal(0))
        return earned * 100 / maximum
    return None
