"""Populate grade distributions and linked outcome rows in the faculty template."""

from copy import deepcopy
from domain.calculation import GRADES
from domain.objects import GradeRow, Snapshot
from lxml import etree
from .word_xml import W, cells, set_text

GRADE_COLUMNS = (*GRADES, "denied", "continuing", "incomplete", "pass", "fail", "withdrawn")
METHODS = {
    "midterm": "الاختبار الفصلي",
    "final": "الاختبار النهائي",
    "quiz": "اختبار قصير",
    "assignment": "واجب",
    "oral": "اختبار شفهي",
}


def assessment_methods(snapshot: Snapshot) -> dict[int, str]:
    """List only assessment types that have questions linked to each outcome."""
    kinds = {}
    for group in snapshot.groups:
        exams = {a["id"]: a["kind"] for a in group.assessments}
        for item in group.items:
            for objective_id in item.outcome_ids:
                kinds.setdefault(objective_id, set()).add(exams[item.assessment_id])
    return {
        key: "\n".join(label for kind, label in METHODS.items() if kind in linked)
        for key, linked in kinds.items()
    }


def populate_outcomes(table: etree._Element, data: dict) -> None:
    """Clone the faculty's domain and outcome rows for actual course outcomes."""
    rows = table.findall(W + "tr")
    # These source rows carry the faculty's three distinct domain styles and merged cells.
    headers = [deepcopy(rows[index]) for index in (2, 7, 11)]
    examples = [deepcopy(rows[index]) for index in (3, 8, 12)]
    for row in rows[2:]:
        table.remove(row)
    methods = assessment_methods(data["snapshot"])
    for number, (domain, name) in enumerate(data["domain_names_ar"].items(), 1):
        entries = [
            entry["result"]
            for entry in data["outcome_rows"]
            if entry["result"].objective.domain == domain
        ]
        if not entries:
            continue
        # User-added domains reuse the third style; they do not introduce a new report format.
        sample = min(number - 1, 2)
        header = deepcopy(headers[sample])
        for cell, value in zip(cells(header), (str(number), name)):
            set_text(cell, value)
        table.append(header)
        for result in entries:
            outcome = result.objective
            row = deepcopy(examples[sample])
            values = (
                outcome.code,
                outcome.statement,
                outcome.program_code,
                methods.get(outcome.id, ""),
                f"{outcome.target.normalize():f}%",
                "" if result.actual is None else f"{result.actual:f}%",
                outcome.measurement_comment,
            )
            for cell, value in zip(cells(row), values):
                set_text(cell, value)
            table.append(row)


def populate_grades(table: etree._Element, grades: tuple[GradeRow, ...]) -> None:
    """Fill count and percentage rows in the faculty's column order."""
    rows = table.findall(W + "tr")
    counts, percentages = cells(rows[2]), cells(rows[3])
    by_label = {row.label: row for row in grades}
    for index, label in enumerate(GRADE_COLUMNS, 1):
        # Column zero is the row label; faculty display order differs from the domain row order.
        row = by_label[label]
        set_text(counts[index], str(row.count))
        percentage = "" if row.percentage is None else f"{row.percentage:f}%"
        set_text(percentages[index], percentage)
