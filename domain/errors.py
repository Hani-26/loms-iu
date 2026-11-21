"""Shared domain exception identities across permission and workflow rules."""


class AccessDenied(PermissionError):
    """The caller is not authorized for this operation."""


class RuleViolation(ValueError):
    """User-correctable domain or workflow error."""
