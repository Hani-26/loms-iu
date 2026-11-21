"""Pure outcome editing invariants, independent of transactions and persistence."""

from decimal import Decimal

from .calculation import half_up
from .decimal_math import has_two_places
from .objects import Objective, Snapshot
from .revisions import require_content_revision


def validate_new_outcome_code(snapshot: Snapshot, outcome: Objective) -> None:
    """Prevent a new outcome from overwriting an existing code's definition."""
    if any(row.code == outcome.code for row in snapshot.objectives):
        raise ValueError("رمز مخرج التعلم موجود بالفعل. استخدم تعديل المخرج.")


def validate_outcome_identity(
    snapshot: Snapshot, outcome: Objective, expected_revision: str | None
) -> None:
    """Reject duplicate new codes and stale/foreign existing IDs in the original order."""
    if not outcome.id:
        validate_new_outcome_code(snapshot, outcome)
        return
    stored = snapshot.outcome(outcome.id)
    require_content_revision(stored, expected_revision)
    if stored is None:
        raise ValueError("المخرج لا ينتمي إلى المقرر")


def validate_outcome_fields(outcome: Objective, domain_codes: set[str]) -> None:
    """Require an available domain, meaningful text and a finite two-decimal target."""
    if outcome.domain not in domain_codes or not all(
        value.strip() for value in (outcome.code, outcome.statement, outcome.program_code)
    ):
        raise ValueError("حقول مخرج التعلم غير مكتملة")
    if (
        not outcome.target.is_finite()
        or not Decimal(0) <= outcome.target <= Decimal(100)
        or not has_two_places(outcome.target)
    ):
        raise ValueError("المستهدف يجب أن يكون بين صفر و١٠٠ بمنزلتين عشريتين كحد أقصى")


def structural_outcome_changed(previous: dict | None, values: dict) -> bool:
    """Definition/target changes invalidate sign-off; a comment-only edit merely refreshes it."""
    structural = ("code", "statement", "domain", "program_code", "target")
    return previous is None or any(previous[key] != values[key] for key in structural)
