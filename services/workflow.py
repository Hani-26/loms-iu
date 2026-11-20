"""FR20-23 transactionally validated report workflow."""

from dataclasses import replace
from django.utils import timezone
from hijridate import Gregorian
from domain.objects import AuditChange, Role
from domain.rules import RuleViolation, authorize, section_blockers, submission_blockers, transition
from .base import BaseService


class WorkflowService(BaseService):
    """No state change can bypass validation through a direct service call."""

    def submit_section(self, user_id: int, offering_id: int, section_id: int) -> None:
        """Assigned instructor signs off a complete section."""
        with self.writing(user_id, offering_id, (Role.INSTRUCTOR,), section_id) as (
            actor,
            snapshot,
        ):
            group = self.group(snapshot, section_id)
            errors = section_blockers(group)
            # A course-level missed-target comment belongs to the coordinator.
            from domain.calculation import compute

            for result in compute(replace(snapshot, groups=(group,))):
                errors.extend(
                    f"{reason}؛ المخرج {result.objective.code}"
                    for reason in result.sections[group.id].reasons
                )
            if errors:
                raise RuleViolation("\n".join(errors))
            state = transition(snapshot.state, "submit_section", actor.role)
            self.refresh(offering_id)
            self.repository.reports.set_state(offering_id, state, section_id)

    def submit_course(self, user_id: int, offering_id: int) -> None:
        """Require every section sign-off, every actual level, and missed-target comments."""
        with self.writing(user_id, offering_id, (Role.COORDINATOR,)) as (actor, snapshot):
            errors = submission_blockers(snapshot)
            if errors:
                raise RuleViolation("\n".join(errors))
            state = transition(snapshot.state, "submit_course", actor.role)
            self.refresh(offering_id)
            today = timezone.localdate()
            self.repository.reports.set_report_date(
                offering_id, Gregorian(today.year, today.month, today.day).to_hijri().isoformat()
            )
            self.repository.reports.set_state(offering_id, state)

    def approve(self, user_id: int, offering_id: int) -> None:
        """Department head revalidates and locks the whole offering."""
        with self.repository.locked(offering_id):
            actor = self.actor(user_id)
            snapshot = self.snapshot(offering_id)
            authorize(actor, snapshot)
            state = transition(snapshot.state, "approve", actor.role)
            errors = submission_blockers(snapshot)
            if errors:
                raise RuleViolation("\n".join(errors))
            self.refresh(offering_id)
            self.repository.reports.set_state(offering_id, state)

    def reopen(self, user_id: int, offering_id: int, reason: str) -> None:
        """Administrator attests authorization in a mandatory audited reason."""
        with self.repository.locked(offering_id):
            actor = self.actor(user_id)
            snapshot = self.snapshot(offering_id)
            state = transition(snapshot.state, "reopen", actor.role, reason)
            self.audit(
                actor,
                offering_id,
                AuditChange(
                    "report",
                    self.repository.reports.report_id(offering_id),
                    "state",
                    snapshot.state,
                    state,
                    reason.strip(),
                ),
            )
            self.repository.reports.set_report_date(offering_id, "")
            self.repository.reports.set_state(offering_id, state)
