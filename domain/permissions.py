"""Pure role, course and section authorization rules (FR3–4, NFR9)."""

from .objects import Actor, Role, Snapshot
from .errors import AccessDenied


def require_role(actor: Actor, *roles: str) -> None:
    """Enforce role at the application boundary, including non-HTTP callers."""
    if not any(actor.has_role(role) for role in roles):
        raise AccessDenied("ليس لديك صلاحية لهذه العملية")


def authorize(actor: Actor, snapshot: Snapshot, section_id: int | None = None) -> None:
    """FR3-4 / NFR9 scope; coordinators are assigned per offering."""
    if actor.role in (Role.ADMINISTRATOR, Role.HEAD, Role.REVIEWER):
        return
    if actor.role == Role.COORDINATOR and snapshot.coordinator_id == actor.id:
        return
    if actor.role == Role.INSTRUCTOR:
        groups = [g for g in snapshot.groups if g.instructor_id == actor.id]
        if groups and (section_id is None or any(g.id == section_id for g in groups)):
            return
    raise AccessDenied("لا يمكنك فتح هذا المقرر أو هذه الشعبة")
