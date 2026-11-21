"""Section and weighted course outcome measurement (SRS 5.2)."""

from decimal import Decimal, localcontext
from .objects import Group, Item, Learner, Level, OutcomeResult, Snapshot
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
        return weighted_sum(levels) / D(count)


def included_learners(group: Group) -> tuple[Learner, ...]:
    """Apply the same included population to measurement and its explanation."""
    return tuple(s for s in group.learners if s.status not in EXCLUDED)


def linked_items(group: Group, outcome_id: int) -> tuple[Item, ...]:
    """Return each question contributing its full weight to this outcome."""
    return tuple(q for q in group.items if outcome_id in q.outcome_ids)


def measurement_reason(group: Group, students: tuple[Learner, ...], items: tuple[Item, ...]) -> str:
    """Return the first blocking measurement reason in the established priority order."""
    # Each link grants the full question weight to this outcome (FR15), never a fractional share.
    prefix = f"الشعبة {group.number}"
    if not students:
        return f"{prefix}: لا يوجد طالب مشمول"
    if not items:
        return f"{prefix}: لا يوجد سؤال مرتبط"
    if any(q.max_mark <= 0 for q in items):
        return f"{prefix}: درجة قصوى غير صالحة"
    # Only the count is needed for diagnostics; do not allocate every missing student/question pair.
    missing = missing_mark_count(students, items)
    if missing:
        return f"{prefix}: درجات مفقودة ({missing})"
    return ""


def section_mean(students: tuple[Learner, ...], items: tuple[Item, ...]) -> Decimal:
    """Average unrounded student ratios only after completeness has been checked."""
    with localcontext() as context:
        context.prec = 50
        maximum = sum((q.max_mark for q in items), D(0))
        ratios = [
            student_percent(sum((s.marks[q.id] for q in items), D(0)), maximum) for s in students
        ]
        return half_up(sum(ratios, D(0)) / D(len(students)))


def section_level(group: Group, outcome_id: int) -> Level:
    """Student ratios then whole-number half-up section mean; missing is not zero."""
    students, items = included_learners(group), linked_items(group, outcome_id)
    reason = measurement_reason(group, students, items)
    if reason:
        return Level(None, len(students), (reason,))
    return Level(section_mean(students, items), len(students))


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


def missing_mark_count(students: tuple[Learner, ...], items: tuple[Item, ...]) -> int:
    """Count missing included student/question pairs without allocating those pairs."""
    return sum(q.id not in s.marks for s in students for q in items)


def weighted_sum(levels: tuple[Level, ...]) -> Decimal:
    """Sum complete rounded section contributions within the caller's Decimal context."""
    return sum((level.actual * level.count for level in levels), D(0))
