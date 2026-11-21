"""Application boundary for staff account administration."""

from domain.objects import Role
from repository.accounts import AccountRepository
from repository.staffing import StaffingRepository

ROLE_CHOICES = [(role.value, role.value.replace("_", " ").title()) for role in Role]


class AccountService:
    """Apply administrator and role rules before account persistence."""

    def __init__(self):
        self.repository = AccountRepository()

    def can_manage(self, user_id: int) -> bool:
        """Check whether the current identity has active administrator access."""
        return bool(user_id) and self.repository.can_manage(user_id)

    def authorize(self, actor_id: int) -> None:
        """Reject account administration by every other identity."""
        if not self.can_manage(actor_id):
            raise PermissionError("Administrator access required.")

    def get(self, actor_id: int, user_id: int):
        """Authorize before returning a staff account for editing."""
        self.authorize(actor_id)
        return self.repository.get(user_id)

    def accounts(self, actor_id: int, query: str = "", role: str = "", status: str = ""):
        """Authorize before filtering the staff account directory."""
        self.authorize(actor_id)
        return self.repository.list(query, role, status)

    def validate_roles(self, roles) -> None:
        """Permit one known role or the instructor/coordinator combination."""
        assigned = set(roles)
        if not assigned or not assigned <= {role.value for role in Role}:
            raise ValueError("Unknown role")
        if len(assigned) > 1 and assigned != {"instructor", "coordinator"}:
            raise ValueError("Only Instructor and Coordinator can be combined.")

    def create(self, actor_id: int, values: dict) -> int:
        """Validate administrator access and roles before creating an account."""
        self.authorize(actor_id)
        self.validate_roles(values["roles"])
        return self.repository.create(values)

    def update(self, actor_id: int, user_id: int, values: dict):
        """Validate the requested roles before the repository locks and saves."""
        self.authorize(actor_id)
        self.validate_roles(values["roles"])
        return self.repository.update(actor_id, user_id, values)

    def delete(self, actor_id: int, user_id: int, confirmation: str) -> None:
        """Authorize an explicitly confirmed account deletion."""
        self.authorize(actor_id)
        self.repository.delete(actor_id, user_id, confirmation)

    def assignments(self, actor_id: int, user_id: int) -> list[dict]:
        """Expose affected course links before editing a staff role or status."""
        self.authorize(actor_id)
        return StaffingRepository().assignments_for_user(user_id)
