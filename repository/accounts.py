"""Transactional persistence for application staff accounts."""

from __future__ import annotations


from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.db.models import Q
from .models import UserRole, CourseOffering
from .provisioning import ProvisionRepository


def protect_administrator(actor, target, roles, active):
    """Keep self-access and the final active administrator when removing roles."""
    removing = not active or "administrator" not in roles
    if removing and UserRole.objects.filter(user=target, role="administrator").exists():
        if target.pk == actor.pk:
            raise ValueError(
                "You cannot remove your own administrator access or delete your own account."
            )
        if (
            not UserRole.objects.filter(role="administrator", user__is_active=True)
            .exclude(user=target)
            .exists()
        ):
            raise ValueError("Keep at least one active administrator.")


class AccountRepository:
    """Store accounts without exposing ORM operations to presentation."""

    def __init__(self, users=None) -> None:
        """Share the active user-model manager across account lifecycle queries."""
        self.users = users if users is not None else get_user_model().objects

    def can_manage(self, user_id: int) -> bool:
        """Check active administrator membership without exposing password data."""
        return self.users.filter(
            pk=user_id, is_active=True, loms_role__role="administrator"
        ).exists()

    def get(self, user_id: int):
        """Load the requested staff account by primary key."""
        return self.users.get(pk=user_id)

    def list(self, query: str = "", role: str = "", status: str = ""):
        """Filter staff identities by search text, role and active status."""
        rows = self.users.order_by("username").prefetch_related("loms_role")
        if query:
            rows = rows.filter(
                Q(username__icontains=query)
                | Q(first_name__icontains=query)
                | Q(last_name__icontains=query)
                | Q(email__icontains=query)
            )
        if role:
            rows = rows.filter(loms_role__role=role)
        if status in ("active", "inactive"):
            rows = rows.filter(is_active=status == "active")
        return rows.distinct()

    @transaction.atomic
    def create(self, values: dict) -> int:
        """Create a validated account and its roles in one transaction."""
        user_id = ProvisionRepository().user(
            values["username"],
            tuple(values["roles"]),
            values["password"],
            full_name=values["full_name"],
        )
        user = self.users.get(pk=user_id)
        user.email = values["email"]
        user.full_clean()
        user.save(update_fields=["email"])
        return user_id

    @transaction.atomic
    def update(self, actor_id: int, user_id: int, values: dict):
        """Lock identity and affected offerings before changing account roles."""
        list(UserRole.objects.select_for_update().filter(role="administrator"))
        target = self.users.select_for_update(no_key=True).get(pk=user_id)
        protect_administrator(self.get(actor_id), target, values["roles"], values["is_active"])
        # Lock affected live offerings so assignment edits and role edits cannot
        # race past each other's validation.
        offering_ids = lock_staff_offerings(user_id)
        validate_assignment_loss(target, values, offering_ids)
        store_identity(target, values)
        store_roles(target, values["roles"])
        return target

    @transaction.atomic
    def delete(self, actor_id: int, user_id: int, confirmation: str) -> None:
        """Delete only after administrator continuity and exact confirmation checks."""
        list(UserRole.objects.select_for_update().filter(role="administrator"))
        target = self.users.select_for_update().get(pk=user_id)
        protect_administrator(self.get(actor_id), target, set(), False)
        if confirmation != target.username:
            raise ValueError("Type the exact username to confirm deletion.")
        target.delete()


def lock_staff_offerings(user_id: int) -> list[int]:
    """Acquire affected unapproved offering locks after the already-held staff lock."""
    affected = (
        CourseOffering.objects.filter(
            Q(coordinator_id=user_id) | Q(sections__instructor_id=user_id),
            trashed_at__isnull=True,
        )
        .exclude(report__state="approved")
        .values_list("pk", flat=True)
        .distinct()
    )
    offering_ids = list(affected)
    list(CourseOffering.objects.select_for_update().filter(pk__in=offering_ids).order_by("pk"))
    return offering_ids


def validate_assignment_loss(target, values: dict, offering_ids: list[int]) -> None:
    """Reject role removal or deactivation that would strand current course staffing."""
    user_id = target.pk
    removed_roles = set(target.loms_role.values_list("role", flat=True)) - set(values["roles"])
    deactivating = target.is_active and not values["is_active"]
    losing_instructor = "instructor" in removed_roles or deactivating
    losing_coordinator = "coordinator" in removed_roles or deactivating
    stranded = CourseOffering.objects.filter(pk__in=offering_ids).filter(
        Q(sections__instructor_id=user_id) if losing_instructor else Q(pk__in=[])
    )
    if losing_coordinator:
        stranded = CourseOffering.objects.filter(pk__in=offering_ids).filter(
            Q(pk__in=stranded.values("pk")) | Q(coordinator_id=user_id)
        )
    if stranded.exists():
        raise ValueError("أعد تعيين المقررات والشعب غير المعتمدة قبل إزالة الدور أو تعطيل الحساب.")


def store_identity(target, values: dict) -> None:
    """Apply ordinary fields and validate an optional password before saving."""
    for name in ("username", "first_name", "last_name", "email", "is_active"):
        setattr(target, name, values[name])
    if values["password"]:
        validate_password(values["password"], target)
        target.set_password(values["password"])
    target.full_clean()
    target.save()


def store_roles(target, roles) -> None:
    """Synchronize selected roles inside the existing account transaction."""
    target.loms_role.exclude(role__in=roles).delete()
    for role in roles:
        UserRole.objects.get_or_create(user=target, role=role)
