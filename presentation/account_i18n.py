"""Translate account forms and service messages using the shared catalog."""

from pathlib import Path
import json

PHRASES = json.loads(
    (Path(__file__).with_name("catalogs") / "account_i18n.json").read_text(encoding="utf-8")
)

from .i18n import ui_text


def account_text(message):
    """Translate a known account label or message for the active language."""
    return ui_text(PHRASES[message]) if message in PHRASES else message
