"""Transactional persistence for application staff accounts."""

from __future__ import annotations

from contextlib import contextmanager
from collections.abc import Iterator

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from .models import UserRole, CourseOffering, Section
from .provisioning import ProvisionRepository


def protect_administrator(actor, target, roles, active):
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

    def can_manage(self, user_id: int) -> bool:
        return UserRole.objects.filter(
            user_id=user_id, user__is_active=True, role="administrator"
        ).exists()

    def get(self, user_id: int):
        return get_user_model().objects.get(pk=user_id)

    def list(self, query: str = "", role: str = "", status: str = ""):
        rows = get_user_model().objects.order_by("username").prefetch_related("loms_role")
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
        user_id = ProvisionRepository().user(
            values["username"],
            tuple(values["roles"]),
            values["password"],
            full_name=values["full_name"],
        )
        user = self.get(user_id)
        user.email = values["email"]
        user.full_clean()
        user.save(update_fields=["email"])
        return user_id

    @transaction.atomic
    def update(self, actor_id: int, user_id: int, values: dict):
        list(UserRole.objects.select_for_update().filter(role="administrator"))
        target = get_user_model().objects.select_for_update(no_key=True).get(pk=user_id)
        protect_administrator(self.get(actor_id), target, values["roles"], values["is_active"])
        # Lock affected live offerings so assignment edits and role edits cannot
        # race past each other's validation.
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
            raise ValueError(
                "أعد تعيين المقررات والشعب غير المعتمدة قبل إزالة الدور أو تعطيل الحساب."
            )

        for name in ("username", "first_name", "last_name", "email", "is_active"):
            setattr(target, name, values[name])
        if values["password"]:
            validate_password(values["password"], target)
            target.set_password(values["password"])
        target.full_clean()
        target.save()
        target.loms_role.exclude(role__in=values["roles"]).delete()
        for role in values["roles"]:
            UserRole.objects.get_or_create(user=target, role=role)
        return target

    @transaction.atomic
    def delete(self, actor_id: int, user_id: int, confirmation: str) -> None:
        list(UserRole.objects.select_for_update().filter(role="administrator"))
        target = get_user_model().objects.select_for_update().get(pk=user_id)
        protect_administrator(self.get(actor_id), target, set(), False)
        if confirmation != target.username:
            raise ValueError("Type the exact username to confirm deletion.")
        target.delete()

    def assignment_choices(self) -> dict:
        users = get_user_model().objects.filter(is_active=True)

        def choices(role):
            return list(
                users.filter(loms_role__role=role).values(
                    "id", "username", "first_name", "last_name"
                )
            )

        return {"coordinators": choices("coordinator"), "instructors": choices("instructor")}

    @contextmanager
    def locked_staff(self, user_ids: set[int]) -> Iterator[None]:
        """Lock candidate users before offering rows, matching account-edit lock order."""
        with transaction.atomic():
            list(
                get_user_model()
                .objects.select_for_update(no_key=True)
                .filter(pk__in=user_ids)
                .order_by("pk")
            )
            yield

    def assign(self, offering_id: int, coordinator_id: int, sections: dict[int, int]) -> None:
        CourseOffering.objects.filter(pk=offering_id).update(coordinator_id=coordinator_id)
        for section_id, instructor_id in sections.items():
            Section.objects.filter(pk=section_id, offering_id=offering_id).update(
                instructor_id=instructor_id
            )

    def assignments_for_user(self, user_id: int) -> list[dict]:
        """Show the administrator which current offerings need reassignment."""
        return list(
            CourseOffering.objects.filter(
                Q(coordinator_id=user_id) | Q(sections__instructor_id=user_id),
                trashed_at__isnull=True,
            )
            .exclude(report__state="approved")
            .distinct()
            .values("id", "course_code", "hijri_year", "semester", "report__state")
        )
