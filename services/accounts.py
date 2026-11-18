"""Application boundary for staff account administration."""
from domain.objects import Role
from repository.accounts import AccountRepository

ROLE_CHOICES = [(role.value, role.value.replace("_", " ").title()) for role in Role]


class AccountService:
    """Apply administrator and role rules before account persistence."""

    def __init__(self):
        self.repository = AccountRepository()

    def can_manage(self, user_id: int) -> bool:
        return bool(user_id) and self.repository.can_manage(user_id)

    def authorize(self, actor_id: int) -> None:
        if not self.can_manage(actor_id):
            raise PermissionError("Administrator access required.")

    def get(self, actor_id: int, user_id: int):
        self.authorize(actor_id)
        return self.repository.get(user_id)

    def accounts(self, actor_id: int, query: str = "", role: str = "", status: str = ""):
        self.authorize(actor_id)
        return self.repository.list(query, role, status)

    def validate_roles(self, roles) -> None:
        assigned = set(roles)
        if not assigned or not assigned <= {role.value for role in Role}:
            raise ValueError("Unknown role")
        if len(assigned) > 1 and assigned != {"instructor", "coordinator"}:
            raise ValueError("Only Instructor and Coordinator can be combined.")

    def create(self, actor_id: int, values: dict) -> int:
        self.authorize(actor_id)
        self.validate_roles(values["roles"])
        return self.repository.create(values)

    def update(self, actor_id: int, user_id: int, values: dict):
        self.authorize(actor_id)
        self.validate_roles(values["roles"])
        return self.repository.update(actor_id, user_id, values)

    def delete(self, actor_id: int, user_id: int, confirmation: str) -> None:
        self.authorize(actor_id)
        self.repository.delete(actor_id, user_id, confirmation)

    def assignments(self, actor_id: int, user_id: int) -> list[dict]:
        """Expose affected course links before editing a staff role or status."""
        self.authorize(actor_id)
        return self.repository.assignments_for_user(user_id)
