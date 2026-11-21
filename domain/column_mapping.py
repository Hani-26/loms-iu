"""Pure validation of existing mapped question marks and final letter grades."""

from .calculation import GRADES
from .objects import Group, Learner


def selected_targets(mapping: dict[int, str]) -> list[str]:
    """Require at least one selected target and prohibit duplicate destinations."""
    targets = [value for value in mapping.values() if value]
    if not targets or len(set(targets)) != len(targets):
        raise ValueError("اختر أعمدة مختلفة لكل سؤال أو تقدير.")
    return targets


def validate_student_column(width: int, student_column: int, mapping: dict[int, str]) -> None:
    """Keep the student identifier independent of selected mark and grade columns."""
    if not 0 <= student_column < width or student_column in mapping and mapping[student_column]:
        raise ValueError("اختر عمود رقم الطالب مستقلاً عن أعمدة الدرجات.")


def validate_mapping(
    group: Group, width: int, student_column: int, mapping: dict[int, str]
) -> None:
    """Require distinct targets, a separate student column and manual question IDs."""
    targets = selected_targets(mapping)
    validate_student_column(width, student_column, mapping)
    questions = {str(item.id) for item in group.items if not item.answer_key}
    if any(target != "grade" and target not in questions for target in targets):
        raise ValueError(
            "اختر أسئلة الدرجة اليدوية في هذه الشعبة. أسئلة الاختيار المتعدد "
            "تتطلب الإجابات من استيراد درجات الأسئلة."
        )


def grade_change(student: Learner, value: str, line: int) -> dict | None:
    """Preserve explicit grade overrides even when the suggested grade already matches."""
    if value not in GRADES:
        raise ValueError(f"الصف {line}: التقدير {value} غير صالح.")
    if value == student.letter_grade and student.grade_override:
        return None
    return {
        "enrollment": student.id,
        "student": student.number,
        "old": student.letter_grade,
        "value": value,
    }


def student_changes(student: Learner, row: list[str], mapping: dict[int, str], line: int) -> tuple:
    """Separate a student's selected mark cells from their explicit grade override."""
    marks, grades = [], []
    for column, target in mapping.items():
        if not target or not row[column]:
            continue
        value = row[column]
        if target == "grade":
            change = grade_change(student, value, line)
            if change is not None:
                grades.append(change)
        else:
            marks.append((student.number, target, value))
    return marks, grades


def mapped_changes(
    group: Group, rows: list[list[str]], student_column: int, mapping: dict
) -> tuple:
    """Collect one complete preview without touching persistence or course state."""
    validate_mapping(group, len(rows[0]), student_column, mapping)
    students = {student.number: student for student in group.learners}
    marks, grades, seen = [], [], set()
    for line, row in enumerate(rows[1:], 2):
        number = row[student_column]
        if number not in students or number in seen:
            raise ValueError(f"الصف {line}: رقم الطالب {number} غير مسجل أو مكرر.")
        seen.add(number)
        mark_rows, grade_rows = student_changes(students[number], row, mapping, line)
        marks.extend(mark_rows)
        grades.extend(grade_rows)
    return marks, grades
