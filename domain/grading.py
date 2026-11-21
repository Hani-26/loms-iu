"""Grade distributions and automatic letter-grade suggestions (DR3–4)."""

from collections import Counter
from decimal import Decimal, localcontext
from .objects import GradeRow, Item, Learner
from .decimal_math import half_up, student_percent
from .marking import exam_total

D = Decimal
GRADES = ("A+", "A", "B+", "B", "C+", "C", "D+", "D", "F")
GRADE_CUTOFFS = tuple(zip((95, 90, 85, 80, 75, 70, 65, 60), GRADES[:-1]))


def grade_table(learners: tuple[Learner, ...]) -> tuple[GradeRow, ...]:
    """DR3-4: active graded students finished; every roster student started."""
    finished = [s for s in learners if s.status == "active" and s.letter_grade in GRADES]
    # DR3 and DR4 use different populations: all enrolled students versus finished students.
    statuses = Counter(s.status for s in learners)
    grades = Counter(s.letter_grade for s in finished)
    totals = {**grades, **statuses, "fail": grades["F"], "pass": len(finished) - grades["F"]}
    rows = []
    with localcontext() as context:
        context.prec = 50
        for label in (*GRADES, "denied", "continuing", "incomplete", "pass", "fail", "withdrawn"):
            is_status = label in ("denied", "continuing", "incomplete", "withdrawn")
            denominator = len(learners) if is_status else len(finished)
            count = totals.get(label, 0)
            percentage = (
                # Status percentages have one decimal; grade and pass/fail percentages are whole.
                half_up(D(count) / D(denominator) * D(100), int(is_status))
                if denominator
                else None
            )
            rows.append(GradeRow(label, count, denominator, percentage))
    return tuple(rows)


def automatic_grade(learner: Learner, items: tuple[Item, ...]) -> tuple[Decimal | None, str]:
    """Suggest a grade for active students once all configured questions have marks."""
    # An unfinished manual mark cannot be treated as a zero in an automatic suggestion.
    if (
        learner.status != "active"
        or not items
        or any(item.id not in learner.marks for item in items)
    ):
        return None, ""
    with localcontext() as context:
        context.prec = 50
        maximum = sum((item.max_mark for item in items), D(0))
        if maximum <= 0:
            return None, ""
        percentage = student_percent(exam_total(learner, items), maximum)
        grade = next((letter for cutoff, letter in GRADE_CUTOFFS if percentage >= cutoff), "F")
        return percentage, grade
