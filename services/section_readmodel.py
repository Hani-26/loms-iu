"""Build section rows and setup progress from an already-authorized snapshot."""

from domain.objects import Group
from domain.calculation import automatic_grade, exam_total


def student_rows(group: Group) -> list[dict]:
    """Group examination questions once, then build each student's marks and totals."""
    # The partition depends only on the section, so reuse it for every student's exam totals.
    assessment_items = {
        assessment["id"]: tuple(q for q in group.items if q.assessment_id == assessment["id"])
        for assessment in group.assessments
    }
    rows = []
    for learner in group.learners:
        percentage, suggested_grade = automatic_grade(learner, group.items)
        rows.append(
            {
                "learner": learner,
                "percentage": percentage,
                "suggested_grade": suggested_grade,
                "missing": any(q.id not in learner.marks for q in group.items),
                "marks": [
                    {
                        "question": q,
                        "value": learner.marks.get(q.id),
                        "response": learner.responses.get(q.id, ""),
                    }
                    for q in group.items
                ],
                "totals": [
                    {
                        "assessment": a,
                        "value": exam_total(learner, assessment_items[a["id"]]),
                    }
                    for a in group.assessments
                ],
            }
        )
    return rows


def setup_steps(group: Group, rows: list[dict]) -> list[dict]:
    """Describe the existing roster-to-submission checklist without querying storage."""
    steps = [
        {"anchor": "roster", "label": "قائمة الطلاب", "complete": bool(group.learners)},
        {
            "anchor": "assessment",
            "label": "التقييمات",
            "complete": {"midterm", "final"}.issubset({a["kind"] for a in group.assessments}),
        },
        {
            "anchor": "questions",
            "label": "ربط الأسئلة",
            "complete": bool(group.items) and all(q.outcome_ids for q in group.items),
        },
        {
            "anchor": "marks",
            "label": "الدرجات",
            "complete": bool(group.items)
            and bool(group.learners)
            and all(
                not r["missing"] for r in rows if r["learner"].status not in ("withdrawn", "denied")
            ),
        },
        {"anchor": "submit", "label": "تقديم الشعبة للمنسق", "complete": group.submitted},
    ]
    return steps
