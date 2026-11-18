"""Persistence for recoverable course and semester removal."""
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from .models import AuditEntry, CourseOffering, TrashAction


class TrashRepository:
    """Serialize each user's Undo and lock affected offerings before changing visibility."""

    @staticmethod
    def courses(actor):
        rows = CourseOffering.objects.select_related("report")
        if actor.role == "coordinator":
            rows = rows.filter(coordinator_id=actor.id)
        return rows

    def listing(self, actor):
        fields = ("id", "course_code", "hijri_year", "semester", "trashed_at")
        rows = self.courses(actor)
        return {
            "trash": list(rows.filter(trashed_at__isnull=False).values(*fields)),
            "drafts": list(rows.filter(trashed_at__isnull=True, report__state="draft").values(*fields)),
            "can_undo": TrashAction.objects.filter(user_id=actor.id).exists(),
        }

    @transaction.atomic
    def purge(self, actor, offering_id: int) -> None:
        """Remove a trashed draft while retaining its audit rows and course ID."""
        get_user_model().objects.select_for_update().get(pk=actor.id)
        permitted = self.courses(actor).filter(pk=offering_id)
        offering = CourseOffering.objects.select_for_update().filter(pk__in=permitted.values("pk")).first()
        if offering is None or offering.trashed_at is None or offering.report.state != "draft":
            raise ValueError("يمكن حذف المسودات الموجودة في السلة فقط.")

        AuditEntry.objects.create(
            user_id=actor.id, offering=offering, entity="offering", entity_id=offering_id,
            field="permanently_deleted",
            previous={"course_code": offering.course_code, "hijri_year": offering.hijri_year,
                      "semester": offering.semester},
            current=True,
        )
        AuditEntry.objects.filter(offering=offering).update(offering=None, deleted_offering_id=offering_id)
        offering.delete()

        for action in TrashAction.objects.select_for_update().order_by("pk"):
            if offering_id not in action.offering_ids:
                continue
            action.offering_ids.remove(offering_id)
            if action.offering_ids:
                action.save(update_fields=["offering_ids"])
            else:
                action.delete()

    @transaction.atomic
    def change(self, actor, *, offering_id=None, period=None, trash=True, undo=False, expected_ids=None):
        get_user_model().objects.select_for_update().get(pk=actor.id)
        rows = self.courses(actor)
        action = TrashAction.objects.filter(user_id=actor.id).first()
        if undo:
            if action is None:
                raise ValueError("لا توجد عملية سلة قابلة للتراجع")
            rows = rows.filter(pk__in=action.offering_ids)
            trash = not action.moved_to_trash
        elif offering_id is not None:
            rows = rows.filter(pk=offering_id)
        else:
            rows = rows.filter(hijri_year=period[0], semester=period[1], report__state="draft", trashed_at__isnull=True)
        # Avoid locking nullable joins on PostgreSQL.
        locked = list(CourseOffering.objects.filter(pk__in=rows.values("pk")).order_by("pk").select_for_update())
        if expected_ids is not None and {row.id for row in locked} != set(expected_ids):
            raise ValueError("تغيرت المقررات بعد العملية الأخيرة")
        if not locked:
            raise ValueError("لا توجد مقررات متاحة لهذه العملية")
        expected = None if trash else (action.occurred_at if undo else None)
        for row in locked:
            allowed_state = row.report.state == "draft" or (
                actor.role == "administrator" and row.report.state == "section_submitted")
            if not allowed_state or (row.trashed_at is None) != trash:
                raise ValueError("يمكن نقل المسودات فقط. تحقق من الحالة الحالية للمقررات")
            if undo and expected is not None and row.trashed_at != expected:
                raise ValueError("تغيرت المقررات بعد العملية الأخيرة")
            if undo and not action.moved_to_trash and AuditEntry.objects.filter(offering=row, time__gt=action.occurred_at).exists():
                raise ValueError("تغيرت المقررات بعد العملية الأخيرة")
        if undo and len(locked) != len(action.offering_ids):
            raise ValueError("تغيرت المقررات بعد العملية الأخيرة")
        now = timezone.now()
        ids = [row.id for row in locked]
        CourseOffering.objects.filter(pk__in=ids).update(trashed_at=now if trash else None)
        AuditEntry.objects.bulk_create([
            AuditEntry(user_id=actor.id, offering=row, entity="offering", entity_id=row.id,
                       field="trashed", previous=not trash, current=trash, reason="undo" if undo else "")
            for row in locked
        ])
        if undo:
            action.delete()
        else:
            # Record after the audit rows so they do not invalidate their own undo.
            TrashAction.objects.update_or_create(user_id=actor.id, defaults={
                "offering_ids": ids, "moved_to_trash": trash, "occurred_at": now if trash else timezone.now(),
            })
        return len(ids)

