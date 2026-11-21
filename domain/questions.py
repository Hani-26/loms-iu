"""Question-command invariants independent of storage and HTTP."""

from decimal import Decimal

from .calculation import validate_mark
from .objects import Group, Item, QuestionSpec, Snapshot


def validate_question(snapshot: Snapshot, group: Group, spec: QuestionSpec) -> Item | None:
    """Validate section membership, links, uniqueness and existing saved marks."""
    if spec.assessment_id not in {a["id"] for a in group.assessments}:
        raise ValueError("الاختبار لا ينتمي إلى الشعبة")
    if not spec.outcome_ids or not set(spec.outcome_ids) <= {o.id for o in snapshot.objectives}:
        raise ValueError("يجب ربط السؤال بمخرج واحد على الأقل من المقرر")
    validate_mark(Decimal(0), spec.max_mark)
    old = next((q for q in group.items if q.id == spec.id), None)
    if spec.id and (not old or old.assessment_id != spec.assessment_id):
        raise ValueError("السؤال لا ينتمي إلى الاختبار")
    for student in group.learners:
        if spec.id in student.marks:
            validate_mark(student.marks[spec.id], spec.max_mark)
            if old and bool(old.answer_key) != bool(spec.answer_key):
                raise ValueError("لا يمكن تغيير نوع سؤال له درجات محفوظة")
    if not spec.id and any(
        q.assessment_id == spec.assessment_id and q.number == spec.number for q in group.items
    ):
        raise ValueError("رقم السؤال مكرر")
    return old
