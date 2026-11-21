"""User-requested subject creation through the application permission boundary."""

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from domain.objects import Role
from domain.rules import require_role
from repository.provisioning import ProvisionRepository
from .base import BaseService
from .provisioning import ProvisionService


class SubjectService(BaseService):
    """Administrators and coordinators can create explicitly assigned offerings."""

    def choices(self, user_id: int) -> dict:
        """Return assignment candidates only to authorized subject creators."""
        actor = self.actor(user_id)
        require_role(actor, Role.ADMINISTRATOR, Role.COORDINATOR)
        candidates = ProvisionRepository().assignment_choices()
        if actor.role == Role.COORDINATOR:
            candidates["coordinators"] = [
                u for u in candidates["coordinators"] if u["id"] == actor.id
            ]
        return candidates

    def create(self, user_id: int, values: dict, sections: list[dict]) -> int:
        """Validate assignment scope, reject duplicate sections and create atomically."""
        choices = self.choices(user_id)
        validate_subject_scope(values, sections, choices)
        assignments = subject_assignments(sections, choices)
        try:
            return ProvisionService().create_offering(values, assignments)
        except (ValidationError, IntegrityError) as exc:
            raise ValueError(
                ("Invalid or duplicate subject: check the course code, Hijri year " "and semester.")
            ) from exc


def validate_subject_scope(values: dict, sections: list[dict], choices: dict) -> None:
    """Validate period, nonempty staffing and the authorized coordinator choice in order."""
    if values.get("semester") not in (1, 2, 3):
        raise ValueError("Select semester 1, 2, or 3.")
    if not sections:
        raise ValueError("Add at least one section and assign its instructor.")
    if values.get("coordinator") not in {u["username"] for u in choices["coordinators"]}:
        raise PermissionError("You cannot assign this coordinator.")


def subject_assignments(sections: list[dict], choices: dict) -> dict:
    """Normalize explicit section numbers and reject duplicates or ineligible instructors."""
    instructors = {u["username"] for u in choices["instructors"]}
    assignments = {}
    for section in sections:
        number = section["number"].strip()
        if not number or number in assignments or section["instructor"] not in instructors:
            raise ValueError("Each section needs a unique number and a valid instructor.")
        assignments[number] = section["instructor"]
    return assignments
