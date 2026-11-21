"""Shared ownership and expiry checks for existing signed import previews."""

from django.core import signing


def verified_preview(token: str, scope: list, salt: str) -> dict:
    """Read a thirty-minute preview only for its original user, course and section."""
    payload = signing.loads(token, salt=salt, max_age=1800)
    if payload["scope"] != scope:
        raise signing.BadSignature()
    return payload
