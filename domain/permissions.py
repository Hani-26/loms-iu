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
        if instructor_scope(actor, snapshot, section_id):
            return
    raise AccessDenied("لا يمكنك فتح هذا المقرر أو هذه الشعبة")


def instructor_scope(actor: Actor, snapshot: Snapshot, section_id: int | None) -> bool:
    """Require a teaching assignment and, when supplied, that exact section."""
    groups = {g.id for g in snapshot.groups if g.instructor_id == actor.id}
    return bool(groups) and (section_id is None or section_id in groups)
