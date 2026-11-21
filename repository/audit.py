"""Append-only change history and bounded reopening summaries."""

from .contracts import AuditPort

from . import models as m


class AuditRepository(AuditPort):
    """Append-only change history and bounded reopening summaries."""

    def audit(self, actor_id: int, offering_id: int, change: dict) -> None:
        """Append user/time/old/new and optional reopen reason, NFR8."""
        m.AuditEntry.objects.create(user_id=actor_id, offering_id=offering_id, **change)

    def reopened_changes(self, offering_id: int) -> dict:
        """Return a bounded, readable summary after the latest audited reopening."""
        reopened = (
            m.AuditEntry.objects.filter(
                offering_id=offering_id, entity="report", field="state", current="draft"
            )
            .order_by("-id")
            .first()
        )
        if reopened is None:
            return {"reopened": None, "changes": [], "total": 0}
        entries = (
            m.AuditEntry.objects.filter(offering_id=offering_id, id__gt=reopened.id)
            .select_related("user")
            .order_by("-id")
        )
        total = entries.count()
        rows = list(entries[:100])
        labels = audit_labels(rows)
        return {
            "reopened": {
                "time": reopened.time,
                "reason": reopened.reason,
                "user": reopened.user_id,
            },
            "total": total,
            "changes": [
                {
                    "time": row.time,
                    "user": row.user.get_full_name() or row.user.username,
                    "entity": row.entity,
                    "label": labels.get((row.entity, row.entity_id), str(row.entity_id)),
                    "field": row.field,
                    "previous": row.previous,
                    "current": row.current,
                }
                for row in rows
            ],
        }


def audit_labels(rows: list) -> dict:
    """Resolve stable human-readable labels in four bounded entity queries."""
    ids = audit_entity_ids(rows)
    labels = {}
    for item in m.Enrollment.objects.filter(pk__in=ids.get("enrollment", set())).select_related(
        "student"
    ):
        labels[("enrollment", item.pk)] = item.student.number
    for item in m.Question.objects.filter(pk__in=ids.get("question", set())).select_related(
        "assessment"
    ):
        labels[("question", item.pk)] = f"{item.assessment.kind} · {item.number}"
    for item in m.Outcome.objects.filter(pk__in=ids.get("outcome", set())):
        labels[("outcome", item.pk)] = item.code
    for item in m.Section.objects.filter(pk__in=ids.get("section", set())):
        labels[("section", item.pk)] = item.number
    return labels


def audit_entity_ids(rows: list) -> dict[str, set[int]]:
    """Deduplicate each entity's referenced identities before the bounded label queries."""
    ids = {}
    for row in rows:
        ids.setdefault(row.entity, set()).add(row.entity_id)
    return ids
