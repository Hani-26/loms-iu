"""Deterministic Decimal calculations for FR13-18, DR3-4, SRS 5.2."""

from decimal import Decimal, ROUND_HALF_UP, localcontext
from .objects import GradeRow, Group, Item, Learner, Level, OutcomeResult, Snapshot

D = Decimal
GRADES = ("A+", "A", "B+", "B", "C+", "C", "D+", "D", "F")
EXCLUDED = frozenset(("withdrawn", "denied"))


def half_up(value: Decimal, places: int = 0) -> Decimal:
    """Round ties away from zero, independent of caller Decimal context."""
    with localcontext() as context:
        context.prec = 50
        return value.quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP)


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


def student_percent(earned: Decimal, maximum: Decimal) -> Decimal:
    """Calculate the unrounded share of available marks for one student."""
    with localcontext() as context:
        context.prec = 50
        return earned / maximum * D(100)


def weighted_average(levels: tuple[Level, ...]) -> Decimal | None:
    """Return the course average before rounding the final percentage."""
    count = sum(level.count for level in levels)
    if not count or any(level.actual is None for level in levels):
        return None
    with localcontext() as context:
        context.prec = 50
        return sum((level.actual * level.count for level in levels), D(0)) / D(count)


def section_level(group: Group, outcome_id: int) -> Level:
    """Student ratios then whole-number half-up section mean; missing is not zero."""
    students = [s for s in group.learners if s.status not in EXCLUDED]
    items = [q for q in group.items if outcome_id in q.outcome_ids]
    prefix = f"الشعبة {group.number}"
    if not students:
        return Level(None, 0, (f"{prefix}: لا يوجد طالب مشمول",))
    if not items:
        return Level(None, len(students), (f"{prefix}: لا يوجد سؤال مرتبط",))
    if any(q.max_mark <= 0 for q in items):
        return Level(None, len(students), (f"{prefix}: درجة قصوى غير صالحة",))
    missing = [(s, q) for s in students for q in items if q.id not in s.marks]
    if missing:
        return Level(None, len(students), (f"{prefix}: درجات مفقودة ({len(missing)})",))
    with localcontext() as context:
        context.prec = 50
        maximum = sum((q.max_mark for q in items), D(0))
        ratios = [
            student_percent(sum((s.marks[q.id] for q in items), D(0)), maximum) for s in students
        ]
        return Level(half_up(sum(ratios, D(0)) / D(len(students))), len(students))


def weighted_level(levels: tuple[Level, ...]) -> Decimal | None:
    """Weight already-rounded section levels by all included students (SRS 5.2)."""
    average = weighted_average(levels)
    return half_up(average) if average is not None else None


def compute(snapshot: Snapshot) -> tuple[OutcomeResult, ...]:
    """Compute all outcomes without changing marks or relying on query order."""
    results = []
    for outcome in snapshot.objectives:
        levels = {g.id: section_level(g, outcome.id) for g in snapshot.groups}
        actual = weighted_level(tuple(levels.values()))
        results.append(
            OutcomeResult(
                outcome, levels, actual, None if actual is None else actual >= outcome.target
            )
        )
    return tuple(results)


def grade_table(learners: tuple[Learner, ...]) -> tuple[GradeRow, ...]:
    """DR3-4: active graded students finished; every roster student started."""
    finished = [s for s in learners if s.status == "active" and s.letter_grade in GRADES]
    rows = []
    with localcontext() as context:
        context.prec = 50
        for label in (*GRADES, "denied", "continuing", "incomplete", "pass", "fail", "withdrawn"):
            is_status = label in ("denied", "continuing", "incomplete", "withdrawn")
            denominator = len(learners) if is_status else len(finished)
            if is_status:
                count = sum(s.status == label for s in learners)
            elif label in ("pass", "fail"):
                count = sum((s.letter_grade == "F") == (label == "fail") for s in finished)
            else:
                count = sum(s.letter_grade == label for s in finished)
            percentage = (
                half_up(D(count) / D(denominator) * D(100), int(is_status)) if denominator else None
            )
            rows.append(GradeRow(label, count, denominator, percentage))
    return tuple(rows)


GRADE_CUTOFFS = tuple(zip((95, 90, 85, 80, 75, 70, 65, 60), GRADES[:-1]))


def automatic_grade(learner: Learner, items: tuple[Item, ...]) -> tuple[Decimal | None, str]:
    """Suggest a grade for active students once all configured questions have marks."""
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
