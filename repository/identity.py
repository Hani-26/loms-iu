"""Active staff identity and printable names."""

from .contracts import IdentityPort

from django.contrib.auth import get_user_model
from . import models as m


class IdentityRepository(IdentityPort):
    """Active staff identity and printable names."""

    def identity(self, user_id: int) -> dict:
        """Resolve active identity from storage; never trust caller-supplied roles."""
        user = get_user_model().objects.filter(pk=user_id, is_active=True).first()
        if user is None:
            raise PermissionError("يلزم مستخدم مسجل ونشط")
        assigned = set(m.UserRole.objects.filter(user=user).values_list("role", flat=True))
        roles = [role for role, _ in m.ROLE_CHOICES if role in assigned]
        if not roles:
            raise PermissionError("لا يوجد دور مسجل للمستخدم")
        return {"id": user.id, "role": roles[0], "additional_roles": tuple(roles[1:])}

    def report_names(self, user_ids: set[int]) -> dict[int, str]:
        """Return printable names for the assigned staff on a course report."""
        users = get_user_model().objects.in_bulk(user_ids)
        return {
            user_id: user.get_full_name() or user.get_username() for user_id, user in users.items()
        }
