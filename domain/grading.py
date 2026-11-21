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
    finished, totals = grade_population(learners)
    rows = []
    with localcontext() as context:
        context.prec = 50
        for label in (*GRADES, "denied", "continuing", "incomplete", "pass", "fail", "withdrawn"):
            rows.append(distribution_row(label, (len(learners), len(finished)), totals))

    return tuple(rows)


def automatic_grade(learner: Learner, items: tuple[Item, ...]) -> tuple[Decimal | None, str]:
    """Suggest a grade for active students once all configured questions have marks."""
    # An unfinished manual mark cannot be treated as a zero in an automatic suggestion.
    percentage = complete_percentage(learner, items)
    return (None, "") if percentage is None else (percentage, suggested_letter(percentage))


def complete_percentage(learner: Learner, items: tuple[Item, ...]) -> Decimal | None:
    """Measure an active student's complete configured marks before suggesting a grade."""
    if learner.status != "active" or not items or not learner.has_marks_for(items):
        return None
    with localcontext() as context:
        context.prec = 50
        maximum = sum((item.max_mark for item in items), D(0))
        if maximum <= 0:
            return None
        percentage = student_percent(exam_total(learner, items), maximum)
        return percentage


def suggested_letter(percentage: Decimal) -> str:
    """Select the first descending cutoff without rounding the student's percentage."""
    grade = next((letter for cutoff, letter in GRADE_CUTOFFS if percentage >= cutoff), "F")
    return grade


def grade_population(learners: tuple[Learner, ...]) -> tuple:
    """Count started statuses and active finished grades once for the DR3/DR4 populations."""
    finished = [s for s in learners if is_finished(s)]
    # DR3 and DR4 use different populations: all enrolled students versus finished students.
    statuses = Counter(s.status for s in learners)
    grades = Counter(s.letter_grade for s in finished)
    totals = {**grades, **statuses, "fail": grades["F"], "pass": len(finished) - grades["F"]}
    return finished, totals


def distribution_row(label: str, population: tuple[int, int], totals: dict) -> GradeRow:
    """Apply the denominator and precision specified for this grade or status label."""
    is_status = label in ("denied", "continuing", "incomplete", "withdrawn")
    denominator = population[0] if is_status else population[1]
    count = totals.get(label, 0)
    percentage = (
        # Status percentages have one decimal; grade and pass/fail percentages are whole.
        half_up(D(count) / D(denominator) * D(100), int(is_status))
        if denominator
        else None
    )
    return GradeRow(label, count, denominator, percentage)


def is_finished(learner: Learner) -> bool:
    """DR3 finished population: active enrollment with a recognized final letter grade."""
    return learner.status == "active" and learner.letter_grade in GRADES
