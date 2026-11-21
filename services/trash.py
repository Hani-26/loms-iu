"""Authorize recoverable course and semester operations."""

from domain.objects import Role
from domain.rules import require_role
from repository.trash import TrashRepository
from .base import BaseService


class TrashService(BaseService):
    """Only assigned coordinators and administrators manage draft courses."""

    def authorized_actor(self, user_id):
        """Restrict course trash operations to administrators and coordinators."""
        actor = self.actor(user_id)
        require_role(actor, Role.COORDINATOR, Role.ADMINISTRATOR)
        return actor

    def listing(self, user_id):
        """Return recoverable offerings visible to the authorized actor."""
        return TrashRepository().listing(self.authorized_actor(user_id))

    def change(self, user_id, action, offering_id=None, period=None, expected_ids=None):
        """Apply the requested trash operation through the repository transaction."""
        actor = self.authorized_actor(user_id)
        if action == "undo":
            return TrashRepository().change(actor, undo=True)
        if action == "purge" and offering_id is not None:
            return TrashRepository().purge(actor, offering_id)
        if action in {"trash", "restore"} and offering_id is not None:
            return TrashRepository().change(actor, offering_id=offering_id, trash=action == "trash")
        if action == "semester" and period and min(period) > 0:
            return TrashRepository().change(actor, period=period, expected_ids=expected_ids)
        raise ValueError("عملية غير معروفة")
