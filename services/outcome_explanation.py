"""Explain an outcome using the same calculation and access rules as the report."""

from decimal import Decimal, localcontext

from domain.calculation import EXCLUDED, exam_total, student_percent, weighted_average
from domain.objects import Group, Item, Learner, OutcomeResult
from domain.outcome_levels import included_learners, linked_items
from .faculty_report import METHODS
from .reports import ReportService


def section_breakdown(group: Group, result: OutcomeResult) -> dict:
    """Expose linked questions and scores for included students in this section."""
    level = result.sections[group.id]
    linked = linked_items(group, result.objective.id)
    assessments = group.assessment_kinds()
    students = []
    with localcontext() as context:
        context.prec = 50
        maximum = sum((item.max_mark for item in linked), Decimal(0))
        students = [
            explain_student(learner, linked, maximum) for learner in included_learners(group)
        ]
        average, weighted = section_contribution(level, students)
    return {
        "group": group.number,
        "level": level,
        "maximum": maximum,
        "average": average,
        "weighted": weighted,
        "excluded": len(group.learners) - len(students),
        "students": students,
        "questions": [
            {"item": item, "kind": METHODS[assessments[item.assessment_id]]} for item in linked
        ],
    }


class OutcomeExplanationService(ReportService):
    """Reuse report access and computed results, including instructor section scope."""

    def explain(self, user_id: int, offering_id: int, outcome_id: int) -> dict:
        """Return section contributions for one authorized outcome."""
        data = self.report(user_id, offering_id)
        result = explained_outcome(data["outcome_rows"], outcome_id)
        snapshot = data["snapshot"]
        sections = [section_breakdown(group, result) for group in snapshot.groups]
        return {
            "snapshot": snapshot,
            "actor": data["actor"],
            "result": result,
            "sections": sections,
            "included": sum(section["level"].count for section in sections),
            "average": weighted_average(tuple(result.sections.values())),
            "weighted_total": (
                None if result.actual is None else sum(section["weighted"] for section in sections)
            ),
        }


def explain_student(learner: Learner, linked: tuple[Item, ...], maximum: Decimal) -> dict:
    """Expose one included student's evidence without substituting missing marks with zero."""
    marks = [learner.marks.get(item.id) for item in linked]
    complete = linked and all(item.max_mark > 0 for item in linked) and None not in marks
    earned = exam_total(learner, linked) if complete else None
    return {
        "number": learner.number,
        "marks": marks,
        "earned": earned,
        "percentage": None if earned is None else student_percent(earned, maximum),
    }


def explained_outcome(outcome_rows: list, outcome_id: int) -> OutcomeResult:
    """Resolve only outcomes present in the caller's authorized report model."""
    result = next(
        (row["result"] for row in outcome_rows if row["result"].objective.id == outcome_id),
        None,
    )
    if result is None:
        raise ValueError("المخرج غير موجود في المقرر")
    return result


def section_contribution(level, students: list[dict]) -> tuple:
    """Show the unrounded student mean and the rounded section's weighted contribution."""
    average = (
        None if level.actual is None else sum(row["percentage"] for row in students) / len(students)
    )
    weighted = None if level.actual is None else level.actual * level.count
    return average, weighted
