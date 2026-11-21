"""Pure validation of section-specific marks import rows (FR13–15, NFR10)."""

from collections.abc import Iterable
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from .calculation import auto_mark, validate_mark
from .objects import Group, Item, Learner

HEADERS = ("student_number", "question_id", "mark_or_response")
ROW_LIMIT = 5000


def row_values(raw: Iterable[object], line: int) -> list[str] | None:
    """Ignore empty rows, retaining exact IDs and the three-column contract."""
    values = [str(value).strip() if value is not None else "" for value in raw]
    if not any(values):
        return None
    if len(values) != 3:
        raise ValueError(f"Row {line}: expected three columns.")
    return values


def mark_change(student: Learner, item: Item, entry: str, line: int) -> dict | None:
    """Validate one value and return only a meaningful mark/MCQ-response change."""
    number = student.number
    if entry.startswith("=") or len(entry) > 100:
        raise ValueError(f"Row {line}: invalid value for {number}, question {item.number}.")
    response = entry if item.answer_key else ""
    try:
        value = auto_mark(item, response) if item.answer_key else Decimal(entry)
        validate_mark(value, item.max_mark)
    except (ValueError, InvalidOperation) as exc:
        raise ValueError(
            f"Row {line}: {number}, question {item.number}: {entry} is invalid "
            f"(maximum {item.max_mark})."
        ) from exc
    old = student.marks.get(item.id)
    if old == value and student.responses.get(item.id, "") == response:
        return None
    return {
        "student": number,
        "question": item.number,
        "assessment": item.assessment_id,
        "enrollment": student.id,
        "item": item.id,
        "value": str(value),
        "response": response,
        "old": None if old is None else str(old),
        "old_response": student.responses.get(item.id, ""),
        "maximum": str(item.max_mark),
        "question_version": sha256(item.answer_key.encode()).hexdigest(),
    }


def inspect_marks(group: Group, rows: Iterable[Iterable[object]]) -> list[dict]:
    """Validate the entire input before services can commit any of its changes."""
    rows = iter(rows)
    if tuple(next(rows, ())) != HEADERS:
        raise ValueError("رأس الملف المطلوب: student_number,question_id,mark_or_response")
    students = {student.number: student for student in group.learners}
    questions = {str(item.id): item for item in group.items}
    seen = set()
    changes = []
    for line, raw in enumerate(rows, 2):
        if line > 100001:
            raise ValueError("ملف Excel كبير جداً بعد فك الضغط")
        values = row_values(raw, line)
        if values is None:
            continue
        number, question_id, entry = values
        student, item = students.get(number), questions.get(question_id)
        pair = (number, question_id)
        if not student or not item or pair in seen:
            raise ValueError(
                f"Row {line}: {number}, question {question_id} is duplicated "
                "or outside this section."
            )
        # Even an empty mark reserves its pair; duplicate blank rows are errors.
        seen.add(pair)
        if not entry:
            continue
        if len(changes) >= ROW_LIMIT:
            raise ValueError("الحد الأقصى 5000 صف في كل عملية استيراد")
        change = mark_change(student, item, entry, line)
        if change is not None:
            changes.append(change)
    return changes
