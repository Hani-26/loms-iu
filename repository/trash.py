"""Persistence for recoverable course and semester removal."""

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from .models import AuditEntry, CourseOffering, Report, TrashAction


class TrashRepository:
    """Serialize each user's Undo and lock affected offerings before changing visibility."""

    @staticmethod
    def courses(actor):
        """Select only offerings managed by the supplied identity."""
        rows = CourseOffering.objects.select_related("report")
        if actor.role == "coordinator":
            rows = rows.filter(coordinator_id=actor.id)
        return rows

    def listing(self, actor):
        """List active and recoverable courses without removing stored data."""
        fields = ("id", "course_code", "hijri_year", "semester", "trashed_at")
        rows = self.courses(actor)
        return {
            "trash": list(rows.filter(trashed_at__isnull=False).values(*fields)),
            "drafts": list(
                rows.filter(trashed_at__isnull=True, report__state="draft").values(*fields)
            ),
            "can_undo": TrashAction.objects.filter(user_id=actor.id).exists(),
        }

    @transaction.atomic
    def purge(self, actor, offering_id: int) -> None:
        """Remove a trashed draft while retaining its audit rows and course ID."""
        get_user_model().objects.select_for_update().get(pk=actor.id)
        permitted = self.courses(actor).filter(pk=offering_id)
        offering = (
            CourseOffering.objects.select_for_update().filter(pk__in=permitted.values("pk")).first()
        )
        if offering is None or offering.trashed_at is None or offering.report.state != "draft":
            raise ValueError("يمكن حذف المسودات الموجودة في السلة فقط.")

        AuditEntry.objects.create(
            user_id=actor.id,
            offering=offering,
            entity="offering",
            entity_id=offering_id,
            field="permanently_deleted",
            previous={
                "course_code": offering.course_code,
                "hijri_year": offering.hijri_year,
                "semester": offering.semester,
            },
            current=True,
        )
        AuditEntry.objects.filter(offering=offering).update(
            offering=None, deleted_offering_id=offering_id
        )
        offering.delete()

        prune_trash_actions(offering_id)

    @transaction.atomic
    def change(
        self, actor, *, offering_id=None, period=None, trash=True, undo=False, expected_ids=None
    ):
        """Validate the full set under lock before moving any course or replacing Undo."""
        get_user_model().objects.select_for_update().get(pk=actor.id)
        rows = self.courses(actor)
        previous = None
        if undo:
            previous = TrashAction.objects.filter(user_id=actor.id).first()
            if previous is None:
                raise ValueError("لا توجد عملية سلة قابلة للتراجع")
            rows = rows.filter(pk__in=previous.offering_ids)
            expected_ids = previous.offering_ids
            trash = not previous.moved_to_trash
        elif offering_id is not None:
            rows = rows.filter(pk=offering_id)
        else:
            year, semester = period
            rows = rows.filter(
                hijri_year=year, semester=semester, report__state="draft", trashed_at__isnull=True
            )

        # Lock only offering rows. Read report states in one query after acquiring the locks.
        locked = list(
            CourseOffering.objects.filter(pk__in=rows.values("pk"))
            .order_by("pk")
            .select_for_update()
        )
        ids = validated_move_ids(locked, expected_ids)

        self._validate_move(actor, locked, (period, trash))
        if previous:
            self._validate_undo(previous, locked)
        self._record_move(actor.id, ids, trash, previous)
        return len(ids)

    @staticmethod
    def _validate_undo(previous: TrashAction, locked: list[CourseOffering]) -> None:
        """Reject a stale Undo across the entire reviewed set."""
        if previous.moved_to_trash:
            changed = any(row.trashed_at != previous.occurred_at for row in locked)
        else:
            changed = AuditEntry.objects.filter(
                offering_id__in=previous.offering_ids, time__gt=previous.occurred_at
            ).exists()
        if changed:
            raise ValueError("تغيرت المقررات بعد العملية الأخيرة")

    @staticmethod
    def _record_move(
        user_id: int, ids: list[int], trash: bool, previous: TrashAction | None
    ) -> None:
        """Update visibility, audit entries and the last action in the caller's transaction."""
        now = timezone.now()
        CourseOffering.objects.filter(pk__in=ids).update(trashed_at=now if trash else None)
        AuditEntry.objects.bulk_create(
            [
                AuditEntry(
                    user_id=user_id,
                    offering_id=pk,
                    entity="offering",
                    entity_id=pk,
                    field="trashed",
                    previous=not trash,
                    current=trash,
                    reason="undo" if previous else "",
                )
                for pk in ids
            ]
        )
        if previous:
            previous.delete()
        else:
            TrashAction.objects.update_or_create(
                user_id=user_id,
                defaults={
                    "offering_ids": ids,
                    "moved_to_trash": trash,
                    "occurred_at": now if trash else timezone.now(),
                },
            )

    @staticmethod
    def _validate_move(actor, locked: list[CourseOffering], operation: tuple) -> None:
        """Validate states and current visibility for the entire locked set."""
        period, trash = operation
        ids = [row.pk for row in locked]
        allowed = {"draft"}
        if actor.role == "administrator" and period is None:
            allowed.add("section_submitted")
        states = Report.objects.filter(offering_id__in=ids).values_list("state", flat=True)
        if len(states) != len(ids) or not set(states) <= allowed:
            raise ValueError("يمكن نقل المسودات فقط. تحقق من الحالة الحالية للمقررات")
        validate_visibility(locked, trash)


def validated_move_ids(locked: list[CourseOffering], expected_ids) -> list[int]:
    """Require the complete reviewed, nonempty course set before changing visibility."""
    ids = [row.pk for row in locked]
    if expected_ids is not None and set(ids) != set(expected_ids):
        raise ValueError("تغيرت المقررات بعد العملية الأخيرة")
    if not ids:
        raise ValueError("لا توجد مقررات متاحة لهذه العملية")

    return ids


def prune_trash_actions(offering_id: int) -> None:
    """Remove a purged identity from recoverable actions without leaving empty Undo records."""
    for action in TrashAction.objects.select_for_update().order_by("pk"):
        if offering_id not in action.offering_ids:
            continue
        action.offering_ids.remove(offering_id)
        if action.offering_ids:
            action.save(update_fields=["offering_ids"])
        else:
            action.delete()


def validate_visibility(locked: list[CourseOffering], trash: bool) -> None:
    """Require every locked course to be on the reviewed side of the trash boundary."""
    if any((row.trashed_at is None) != trash for row in locked):
        raise ValueError("يمكن نقل المسودات فقط. تحقق من الحالة الحالية للمقررات")
