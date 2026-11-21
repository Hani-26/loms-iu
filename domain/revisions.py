"""Deterministic edit revisions without framework dependencies."""

from dataclasses import asdict, is_dataclass
from hashlib import sha256
import json
from .objects import Group


class StaleEdit(ValueError):
    """A submitted form no longer matches the saved section."""


def section_revision(group: Group) -> str:
    """Include marks, grades, roster, questions and submission state."""
    return content_revision(group)


def require_revision(group: Group, expected: str | None) -> None:
    """Check an optional revision for non-HTTP service callers."""
    if expected is not None and expected != section_revision(group):
        raise StaleEdit(
            "تغيرت بيانات الشعبة بعد فتح الصفحة. راجع القيم المحفوظة قبل إعادة المحاولة."
        )


def content_revision(value: object) -> str:
    """Hash a stored object or mapping for a focused editor."""
    data = asdict(value) if is_dataclass(value) else value
    return sha256(json.dumps(data, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def require_content_revision(value: object, expected: str | None) -> None:
    """Reject stale editor content while the caller holds its transaction lock."""
    if expected is not None and expected != content_revision(value):
        raise StaleEdit("توجد تغييرات أحدث. لم تحفظ هذه المحاولة.")
