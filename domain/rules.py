"""Stable public entry point for domain authorization and workflow rules."""

from .errors import AccessDenied, RuleViolation
from .permissions import authorize, require_role
from .report_state import editable, transition
from .submission import (
    SubmissionIssue,
    section_issues,
    section_blockers,
    submission_issues,
    submission_blockers,
)

__all__ = [
    "AccessDenied",
    "RuleViolation",
    "authorize",
    "require_role",
    "editable",
    "transition",
    "SubmissionIssue",
    "section_issues",
    "section_blockers",
    "submission_issues",
    "submission_blockers",
]
