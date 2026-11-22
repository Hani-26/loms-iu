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
        rows.append(student_row(learner, group, assessment_items))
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
            "complete": marks_complete(group, rows),
        },
        {"anchor": "submit", "label": "تقديم الشعبة للمنسق", "complete": group.submitted},
    ]
    return steps


def student_row(learner, group: Group, assessment_items: dict) -> dict:
    """Build one student's marks, suggested grade and once-per-question assessment totals."""
    percentage, suggested_grade = automatic_grade(learner, group.items)
    return {
        "learner": learner,
        "percentage": percentage,
        "suggested_grade": suggested_grade,
        "missing": not learner.has_marks_for(group.items),
        "marks": [
            {
                "question": q,
                "value": learner.marks.get(q.id),
                "response": learner.responses.get(q.id, ""),
                "estimated": q.id in learner.estimated_marks,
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


def marks_complete(group: Group, rows: list[dict]) -> bool:
    """Complete marks require configured questions and students, excluding withdrawn/denied rows."""
    return (
        bool(group.items)
        and bool(group.learners)
        and all(
            not r["missing"] for r in rows if r["learner"].status not in ("withdrawn", "denied")
        )
    )
