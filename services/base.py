"""Common identity, transaction, snapshot mapping, and recalculation behavior."""

from contextlib import contextmanager
from collections.abc import Iterator
from dataclasses import asdict
from decimal import Decimal
from domain.calculation import automatic_grade, compute
from domain.objects import Actor, AuditChange, Group, Item, Learner, Objective, Snapshot
from domain.rules import authorize, editable, require_role
from repository.access import DjangoRepository
from repository.contracts import Repository


class BaseService:
    """Every mutation locks one offering before permission/state validation."""

    def __init__(self, repository: Repository | None = None) -> None:
        self.repository = repository if repository is not None else DjangoRepository()

    def actor(self, user_id: int) -> Actor:
        """Reload the active user's stored roles on every operation."""
        return Actor(**self.repository.identity.identity(user_id))

    def snapshot(self, offering_id: int) -> Snapshot:
        """Map plain repository data into immutable domain input objects."""
        data = self.repository.snapshots.snapshot(offering_id)
        groups = []
        for group in data.pop("groups"):
            groups.append(domain_group(group))
        data["groups"] = tuple(groups)
        data["objectives"] = tuple(Objective(**o) for o in data["objectives"])
        return Snapshot(**data)

    @contextmanager
    def writing(
        self, user_id: int, offering_id: int, roles: tuple[str, ...], section_id: int | None = None
    ) -> Iterator[tuple[Actor, Snapshot]]:
        """Authorize and check editability inside the same database transaction."""
        with self.repository.locked(offering_id):
            actor = self.actor(user_id)
            snapshot = self.snapshot(offering_id)
            require_role(actor, *roles)
            actor = Actor(actor.id, next(role for role in roles if actor.has_role(role)))
            authorize(actor, snapshot, section_id)
            editable(snapshot)
            yield actor, snapshot

    def audit(self, actor: Actor, offering_id: int, change: AuditChange) -> None:
        """Normalize Decimal values to exact strings before appending audit JSON."""
        payload = audit_payload(change)
        if payload is not None:
            self.repository.audit.audit(actor.id, offering_id, payload)

    def refresh(self, offering_id: int) -> None:
        """Persist actual levels and current notices in the caller's transaction."""
        snapshot = self.snapshot(offering_id)
        results = compute(snapshot)
        notices = outcome_notices(snapshot, results)
        self.repository.outcomes.save_results(
            offering_id,
            [{"id": r.objective.id, "actual": r.actual, "achieved": r.achieved} for r in results],
            notices,
        )

    def update_automatic_grades(self, actor: Actor, offering_id: int, section_id: int) -> None:
        """Recompute eligible grades from the saved marks in the current transaction."""
        group = self.group(self.snapshot(offering_id), section_id)
        for learner in group.learners:
            if learner.grade_override:
                continue
            _, grade = automatic_grade(learner, group.items)
            if grade != learner.letter_grade:
                old = self.repository.teaching.set_grade(learner.id, grade)
                self.audit(
                    actor,
                    offering_id,
                    AuditChange("enrollment", learner.id, "letter_grade", old, grade),
                )

    def changed(self, offering_id: int, section_id: int | None = None) -> None:
        """Invalidate stale sign-offs and refresh results after any data mutation."""
        self.repository.reports.invalidate(offering_id, section_id)
        self.refresh(offering_id)

    @staticmethod
    def group(snapshot: Snapshot, section_id: int) -> Group:
        """Resolve a section within the offering, preventing cross-course ID writes."""
        for group in snapshot.groups:
            if group.id == section_id:
                return group
        raise ValueError("الشعبة لا تنتمي إلى هذا المقرر")


def audit_payload(change: AuditChange) -> dict | None:
    """Normalize exact numeric values and omit equivalent no-reason audit events."""
    old, new, reason = change.previous, change.current, change.reason
    if old == new and not reason:
        return None
    old, new = audit_value(old), audit_value(new)
    if old == new and not reason:
        return None
    return {
        "entity": change.entity,
        "entity_id": change.entity_id,
        "field": change.field,
        "previous": old,
        "current": new,
        "reason": reason,
    }


def outcome_notices(snapshot: Snapshot, results: tuple) -> list[dict]:
    """Generate section-specific notices for current unmet outcome evidence."""
    notices = []
    for result in results:
        for section in snapshot.groups:
            notices.extend(section_notices(snapshot, section, result))
    return notices


def section_notices(snapshot: Snapshot, section: Group, result) -> list[dict]:
    """Address each notice once to the section instructor and course coordinator."""
    notices = []
    level = result.sections[section.id]
    if level.actual is not None and (
        level.actual < result.objective.target or result.achieved is False
    ):
        for recipient in {section.instructor_id, snapshot.coordinator_id}:
            notices.append(
                {
                    "recipient_id": recipient,
                    "outcome_id": result.objective.id,
                    "section_id": section.id,
                    "actual": level.actual,
                    "target": result.objective.target,
                }
            )
    return notices


def domain_group(group: dict) -> Group:
    """Map a detached repository section record into its typed domain graph."""
    group["learners"] = tuple(Learner(**s) for s in group["learners"])
    group["items"] = tuple(Item(**q) for q in group["items"])
    return Group(**group)


def audit_value(value):
    """Keep JSON-compatible values unchanged and encode Decimal values as exact strings."""
    return str(value) if isinstance(value, Decimal) else value
