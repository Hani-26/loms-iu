"""Staff selection and assignment persistence under the shared user-lock order."""

from contextlib import contextmanager
from collections.abc import Iterator
from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Q
from .models import CourseOffering, Section


class StaffingRepository:
    """Keep course assignment queries separate from account lifecycle operations."""

    def assignment_choices(self) -> dict:
        """Return active coordinators and instructors for course assignment forms."""
        users = get_user_model().objects.filter(is_active=True)

        def choices(role):
            """Select printable identity fields for one eligible staff role."""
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
        """Update the coordinator and each section inside the caller transaction."""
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
