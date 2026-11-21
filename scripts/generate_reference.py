"""Generate the UML class diagrams and API reference from current Python declarations."""

import os
import sys
from collections.abc import Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django

django.setup()


from scripts.reference_source import declared_classes
from scripts.reference_diagrams import class_diagram, domain_diagram
from scripts.reference_api import api_reference


def write_diagram(name: str, lines: Iterable[str]) -> None:
    """Save one PlantUML source with a final newline for text editors."""
    (ROOT / "docs/diagrams" / name).write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate() -> None:
    """Regenerate the class diagram, domain diagram and API reference from one checkout."""
    domain_classes = list(declared_classes(ROOT / "domain/objects.py"))
    domain_classes.extend(declared_classes(ROOT / "domain/mark_import.py"))
    domain_classes.extend(declared_classes(ROOT / "domain/submission.py"))
    write_diagram("classes.puml", class_diagram(domain_classes))
    write_diagram("domain_objects.puml", domain_diagram(domain_classes))
    (ROOT / "docs/API_REFERENCE.md").write_text("\n".join(api_reference()), encoding="utf-8")


if __name__ == "__main__":
    generate()
