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
    if (
        old == value
        and student.responses.get(item.id, "") == response
        and item.id not in student.estimated_marks
    ):
        return None
    return mark_preview(student, item, (value, response, old))


def inspect_marks(group: Group, rows: Iterable[Iterable[object]]) -> list[dict]:
    """Validate the entire input before services can commit any of its changes."""
    return MarkImportPlan(group).inspect(rows)


def populated_rows(rows: Iterable[Iterable[object]]):
    """Bound physical row scanning and retain original line numbers for nonblank rows."""
    for line, raw in enumerate(rows, 2):
        if line > 100001:
            raise ValueError("ملف Excel كبير جداً بعد فك الضغط")
        values = row_values(raw, line)
        if values is None:
            continue
        yield line, values


class MarkImportPlan:
    """One-use preview state; source enrollments and marks are never mutated."""

    _students: dict[str, Learner]
    _questions: dict[str, Item]
    _seen: set[tuple[str, str]]
    _changes: list[dict]

    def __init__(self, group: Group) -> None:
        """Index the authorized section once for the entire uploaded file."""
        self._students = {student.number: student for student in group.learners}
        self._questions = {str(item.id): item for item in group.items}
        self._seen = set()
        self._changes = []

    def inspect(self, rows: Iterable[Iterable[object]]) -> list[dict]:
        """Validate the header and every physical row before returning the complete preview."""
        rows = iter(rows)
        if tuple(next(rows, ())) != HEADERS:
            raise ValueError("رأس الملف المطلوب: student_number,question_id,mark_or_response")
        for line, values in populated_rows(rows):
            self.review(values, line)
        return self._changes

    def resolve(self, values: list[str], line: int) -> tuple[Learner, Item, str]:
        """Resolve a unique local cell; even blank entries reserve their student/question pair."""
        number, question_id, entry = values
        student, item = self._students.get(number), self._questions.get(question_id)
        pair = (number, question_id)
        if not student or not item or pair in self._seen:
            raise ValueError(
                f"Row {line}: {number}, question {question_id} is duplicated "
                "or outside this section."
            )
        self._seen.add(pair)
        return student, item, entry

    def review(self, values: list[str], line: int) -> None:
        """Validate a populated value and retain only a meaningful mark/response change."""
        student, item, entry = self.resolve(values, line)
        if not entry:
            return
        if len(self._changes) >= ROW_LIMIT:
            raise ValueError("الحد الأقصى 5000 صف في كل عملية استيراد")
        change = mark_change(student, item, entry, line)
        if change is not None:
            self._changes.append(change)


def mark_preview(student: Learner, item: Item, values: tuple) -> dict:
    """Serialize the reviewed value together with all existing stale-preview metadata."""
    value, response, old = values
    number = student.number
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
        "old_source": "overall" if item.id in student.estimated_marks else "entered",
        "maximum": str(item.max_mark),
        "question_version": sha256(item.answer_key.encode()).hexdigest(),
    }
