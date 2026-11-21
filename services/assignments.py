"""Explicit course staffing through the administrator service boundary."""

from domain.objects import AuditChange, Role
from domain.rules import require_role
from repository.staffing import StaffingRepository
from .base import BaseService


class AssignmentService(BaseService):
    """Validate and audit staffing changes inside the offering transaction."""

    def details(self, user_id: int, offering_id: int) -> dict:
        """Authorize before exposing course details and eligible staff choices."""
        require_role(self.actor(user_id), Role.ADMINISTRATOR)
        return {"snapshot": self.snapshot(offering_id), **StaffingRepository().assignment_choices()}

    def save(
        self, user_id: int, offering_id: int, coordinator_id: int, sections: dict[int, int]
    ) -> None:
        """Validate current staff roles under locks and audit changed assignments."""
        accounts = StaffingRepository()
        with accounts.locked_staff({coordinator_id, *sections.values()}):
            with self.writing(user_id, offering_id, (Role.ADMINISTRATOR,)) as (actor, snapshot):
                choices = accounts.assignment_choices()
                if coordinator_id not in {row["id"] for row in choices["coordinators"]}:
                    raise ValueError("Select an active coordinator.")
                if set(sections) != {group.id for group in snapshot.groups}:
                    raise ValueError("Section assignments changed. Reload and try again.")
                if not set(sections.values()) <= {row["id"] for row in choices["instructors"]}:
                    raise ValueError("Select active instructors for every section.")
                accounts.assign(offering_id, coordinator_id, sections)
                self.audit(
                    actor,
                    offering_id,
                    AuditChange(
                        "offering",
                        offering_id,
                        "coordinator_id",
                        snapshot.coordinator_id,
                        coordinator_id,
                    ),
                )
                for group in snapshot.groups:
                    self.audit(
                        actor,
                        offering_id,
                        AuditChange(
                            "section",
                            group.id,
                            "instructor_id",
                            group.instructor_id,
                            sections[group.id],
                        ),
                    )
                if coordinator_id != snapshot.coordinator_id or any(
                    sections[group.id] != group.instructor_id for group in snapshot.groups
                ):
                    self.changed(offering_id)
