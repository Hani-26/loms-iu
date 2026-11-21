"""Question-command invariants independent of storage and HTTP."""

from decimal import Decimal

from .calculation import validate_mark
from .objects import Group, Item, QuestionSpec, Snapshot


def validate_links(snapshot: Snapshot, group: Group, spec: QuestionSpec) -> None:
    """Require assessment membership and at least one same-offering outcome."""
    if spec.assessment_id not in {a["id"] for a in group.assessments}:
        raise ValueError("الاختبار لا ينتمي إلى الشعبة")
    if not spec.outcome_ids or not set(spec.outcome_ids) <= {o.id for o in snapshot.objectives}:
        raise ValueError("يجب ربط السؤال بمخرج واحد على الأقل من المقرر")


def existing_question(group: Group, spec: QuestionSpec) -> Item | None:
    """Resolve an edited question within the supplied assessment."""
    old = group.question(spec.id)
    if spec.id and (not old or old.assessment_id != spec.assessment_id):
        raise ValueError("السؤال لا ينتمي إلى الاختبار")
    return old


def validate_saved_marks(group: Group, spec: QuestionSpec, old: Item | None) -> None:
    """Keep every saved mark valid and prevent changing its marking type."""
    for student in group.learners:
        if spec.id in student.marks:
            validate_mark(student.marks[spec.id], spec.max_mark)
            if old and bool(old.answer_key) != bool(spec.answer_key):
                raise ValueError("لا يمكن تغيير نوع سؤال له درجات محفوظة")


def validate_number(group: Group, spec: QuestionSpec) -> None:
    """Reject a duplicate question number when creating a question."""
    if not spec.id and any(
        q.assessment_id == spec.assessment_id and q.number == spec.number for q in group.items
    ):
        raise ValueError("رقم السؤال مكرر")


def validate_question(snapshot: Snapshot, group: Group, spec: QuestionSpec) -> Item | None:
    """Validate section membership, links, uniqueness and existing saved marks."""
    validate_links(snapshot, group, spec)
    validate_mark(Decimal(0), spec.max_mark)
    old = existing_question(group, spec)
    validate_saved_marks(group, spec, old)
    validate_number(group, spec)
    return old
