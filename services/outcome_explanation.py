"""Explain an outcome using the same calculation and access rules as the report."""

from decimal import Decimal, localcontext

from domain.calculation import EXCLUDED, exam_total, student_percent, weighted_average
from domain.objects import Group, OutcomeResult
from .faculty_report import METHODS
from .reports import ReportService


def section_breakdown(group: Group, result: OutcomeResult) -> dict:
    """Expose linked questions and scores for included students in this section."""
    level = result.sections[group.id]
    linked = tuple(item for item in group.items if result.objective.id in item.outcome_ids)
    assessments = {entry["id"]: entry["kind"] for entry in group.assessments}
    students = []
    with localcontext() as context:
        context.prec = 50
        maximum = sum((item.max_mark for item in linked), Decimal(0))
        for learner in group.learners:
            if learner.status in EXCLUDED:
                continue
            marks = [learner.marks.get(item.id) for item in linked]
            complete = linked and all(item.max_mark > 0 for item in linked) and None not in marks
            earned = exam_total(learner, linked) if complete else None
            students.append(
                {
                    "number": learner.number,
                    "marks": marks,
                    "earned": earned,
                    "percentage": None if earned is None else student_percent(earned, maximum),
                }
            )
        average = (
            None
            if level.actual is None
            else sum(row["percentage"] for row in students) / len(students)
        )
        weighted = None if level.actual is None else level.actual * level.count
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
        result = next(
            (
                row["result"]
                for row in data["outcome_rows"]
                if row["result"].objective.id == outcome_id
            ),
            None,
        )
        if result is None:
            raise ValueError("المخرج غير موجود في المقرر")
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
