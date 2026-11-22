"""Explicit assessment-total mappings produce labeled proportional estimates only."""

from decimal import Decimal, InvalidOperation
import re
from .objects import Group, OverallScore
from .proportional_marks import proportional_marks, estimate_cell
from .source_rosters import has_grade_cells, is_blackboard


def source_maximum(header: str) -> Decimal | None:
    """Read Blackboard's displayed total points without guessing from student scores."""
    match = re.search(r"(?:إجمالي النقاط|Total Points)\s*:\s*([0-9]+(?:\.[0-9]+)?)", header, re.I)
    return Decimal(match[1]) if match else None


def identified_rows(rows: list[list[str]], student_column: int) -> tuple[list[list[str]], int]:
    """Omit only Blackboard non-student rows with no ID and no score cells."""
    if not 0 <= student_column < len(rows[0]):
        raise ValueError("اختر عمود رقم الطالب مستقلاً عن أعمدة الدرجات.")
    result, omitted = [rows[0]], 0
    for row in rows[1:]:
        if is_blackboard(rows[0]) and not row[student_column] and not has_grade_cells(rows[0], row):
            omitted += 1
        else:
            result.append(row)
    return result, omitted


def assessment_estimates(
    group: Group,
    rows: list[list[str]],
    student_column: int,
    mapping: dict[int, str],
    maxima: dict[int, str],
) -> list[dict]:
    """Validate every selected assessment, score and student before returning a complete plan."""
    students = {s.number: s for s in group.learners}
    plans, seen = [], set()
    for row in rows[1:]:
        number = row[student_column]
        learner = assessment_student(students, number, seen)
        for column, target in mapping.items():
            if row[column]:
                plans.extend(
                    assessment_row(group, learner, row[column], target, maxima.get(column, ""))
                )
    return plans


def assessment_student(students: dict, number: str, seen: set):
    """Resolve each source ID once; blank score cells still reserve the row identity."""
    if number not in students or number in seen:
        raise ValueError("رقم طالب غير مسجل أو مكرر في ملف الدرجات.")
    seen.add(number)
    return students[number]


def assessment_row(group: Group, learner, value: str, target: str, maximum: str) -> list[dict]:
    """Bind an assessment ratio to its local questions with exact decimal score validation."""
    try:
        score = OverallScore(
            learner.id, Decimal(value), Decimal(maximum), int(target.removeprefix("assessment:"))
        )
        marks = proportional_marks(group, score)
    except (InvalidOperation, TypeError) as exc:
        raise ValueError("حدد الدرجة القصوى الصحيحة لكل عمود تقييم.") from exc
    return [
        {
            **estimate_cell(group, learner, mark),
            "earned": str(score.earned),
            "maximum": str(score.maximum),
        }
        for mark in marks
    ]


def validate_destinations(group: Group, width: int, student_column: int, mapping: dict) -> None:
    """Reject duplicate targets and question/assessment overlaps before any preview is offered."""
    from .column_mapping import selected_targets, validate_student_column

    selected_targets(mapping)
    validate_student_column(width, student_column, mapping)
    validate_source_columns(width, mapping)
    assessments = {f"assessment:{a['id']}" for a in group.assessments}
    validate_overlap(group, set(mapping.values()) & assessments, set(mapping.values()))
    validate_local_targets(group, assessments, set(mapping.values()))


def validate_source_columns(width: int, mapping: dict) -> None:
    """Validate indexes at the service boundary as well as in the dynamic form."""
    if any(not 0 <= column < width for column in mapping):
        raise ValueError("اختر أعمدة الملف الصحيحة.")


def validate_overlap(group: Group, chosen: set[str], targets: set[str]) -> None:
    """A source batch cannot write one cell through both a total and an individual score."""
    overlapping = {str(q.id) for q in group.items if f"assessment:{q.assessment_id}" in chosen}
    if overlapping & targets:
        raise ValueError("لا تربط إجمالي التقييم وأحد أسئلته في الاستيراد نفسه.")


def validate_local_targets(group: Group, assessments: set[str], targets: set[str]) -> None:
    """Keep numeric question targets manual and all targets local to the authorized section."""
    valid = assessments | {str(q.id) for q in group.items if not q.answer_key} | {"", "grade"}
    if not targets <= valid:
        raise ValueError("اختر سؤالاً أو تقييماً من هذه الشعبة.")


def validate_estimate_plan(group: Group, estimates: list[dict]) -> None:
    """Rebuild the full estimate batch, rejecting foreign IDs, forged values and duplicates."""
    expected = []
    for key, values in estimate_scores(estimates).items():
        expected.extend(rebuild_estimate(group, key, values))
    if expected != estimates:
        raise ValueError("تغيرت البيانات بعد المعاينة. أعد رفع الملف ومعاينته")


def estimate_scores(estimates: list[dict]) -> dict:
    """Recover the distinct student/assessment source ratios in original preview order."""
    scores = {}
    for row in estimates:
        key = (row["enrollment"], row["assessment"])
        scores.setdefault(key, (row["earned"], row["maximum"]))
    return scores


def rebuild_estimate(group: Group, key: tuple[int, int], values: tuple[str, str]) -> list[dict]:
    """Reject foreign enrollments before reconstructing every question in one assessment."""
    student_id, assessment_id = key
    earned, maximum = values
    student = group.learner(student_id)
    if student is None:
        raise ValueError("الطالب لا ينتمي إلى هذه الشعبة.")
    return assessment_row(group, student, earned, f"assessment:{assessment_id}", maximum)
