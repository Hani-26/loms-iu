"""Private teaching workspace authorization and maintained diagram inventory."""

from pathlib import Path
from hashlib import sha256
from domain.rules import AccessDenied
from .base import BaseService

DIAGRAMS = (
    ("use_cases", "Use cases"),
    ("classes", "Class model"),
    ("submit", "Report submission sequence"),
    ("report_lifecycle", "Report lifecycle sequence"),
    ("compute", "Calculation sequence"),
    ("domain_objects", "Domain objects"),
    ("workflow", "Report states"),
    ("architecture", "Architecture"),
)

DIAGRAMS_UPDATED = "2026-11-22"


def diagram_revision() -> str:
    """Version viewer URLs from the actual published diagram files."""
    root = Path(__file__).parents[1] / "docs" / "diagrams"
    digest = sha256()
    for key, _ in DIAGRAMS:
        for extension in ("puml", "svg", "png"):
            digest.update((root / f"{key}.{extension}").read_bytes())
    return digest.hexdigest()[:16]


class DiagramWorkspaceService(BaseService):
    """Serve diagrams only to the explicitly assigned professor account."""

    def authorize(self, user_id: int) -> None:
        """Check active identity and the professor's dedicated permission."""
        from django.contrib.auth import get_user_model

        actor = self.actor(user_id)
        user = get_user_model().objects.get(pk=user_id)
        if (
            actor.role != "administrator"
            or not user.user_permissions.filter(
                codename="view_professor_diagrams", content_type__app_label="repository"
            ).exists()
        ):
            raise AccessDenied("This workspace is private.")

    def asset(self, user_id: int, key: str, extension: str) -> bytes:
        """Resolve only an inventory item and an explicitly supported format."""
        self.authorize(user_id)
        if key not in dict(DIAGRAMS) or extension not in ("svg", "png", "puml"):
            raise ValueError("Unknown diagram")
        return (Path(__file__).parents[1] / "docs" / "diagrams" / f"{key}.{extension}").read_bytes()
