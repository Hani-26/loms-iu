"""Section and weighted course outcome measurement (SRS 5.2)."""

from decimal import Decimal, localcontext
from .objects import Group, Level, OutcomeResult, Snapshot
from .decimal_math import half_up, student_percent

D = Decimal
EXCLUDED = frozenset(("withdrawn", "denied"))


def weighted_average(levels: tuple[Level, ...]) -> Decimal | None:
    """Return the course average before rounding the final percentage."""
    count = sum(level.count for level in levels)
    # Missing section evidence invalidates the course level instead of silently dropping a section.
    if not count or any(level.actual is None for level in levels):
        return None
    with localcontext() as context:
        context.prec = 50
        return sum((level.actual * level.count for level in levels), D(0)) / D(count)


def section_level(group: Group, outcome_id: int) -> Level:
    """Student ratios then whole-number half-up section mean; missing is not zero."""
    students = [s for s in group.learners if s.status not in EXCLUDED]
    items = [q for q in group.items if outcome_id in q.outcome_ids]
    # Each link grants the full question weight to this outcome (FR15), never a fractional share.
    prefix = f"الشعبة {group.number}"
    if not students:
        return Level(None, 0, (f"{prefix}: لا يوجد طالب مشمول",))
    if not items:
        return Level(None, len(students), (f"{prefix}: لا يوجد سؤال مرتبط",))
    if any(q.max_mark <= 0 for q in items):
        return Level(None, len(students), (f"{prefix}: درجة قصوى غير صالحة",))
    # Only the count is needed for diagnostics; do not allocate every missing student/question pair.
    missing = sum(q.id not in s.marks for s in students for q in items)
    if missing:
        return Level(None, len(students), (f"{prefix}: درجات مفقودة ({missing})",))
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
        # Achievement compares the already-rounded course level, not its unrounded precursor.
        results.append(
            OutcomeResult(
                outcome, levels, actual, None if actual is None else actual >= outcome.target
            )
        )
    return tuple(results)
