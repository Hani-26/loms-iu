"""Outcome follow-up using the normal report access and locking rules."""

from dataclasses import asdict

from domain.objects import Role
from domain.rules import require_role
from .reports import ReportService


class ImprovementService(ReportService):
    """Record actions before approval and show earlier approved actions beside results."""

    def follow_up(self, user_id, offering_id, outcome_id):
        """Return the current result, action and authorized prior action."""
        data = self.report(user_id, offering_id)
        require_role(data["actor"], Role.COORDINATOR, Role.HEAD, Role.REVIEWER, Role.ADMINISTRATOR)
        result = next(
            (
                row["result"]
                for row in data["outcome_rows"]
                if row["result"].objective.id == outcome_id
            ),
            None,
        )
        if result is None:
            raise ValueError("المخرج غير موجود في المقرر")
        snapshot = data["snapshot"]
        prior = self.repository.catalog.previous_setup_id(
            {
                "course_code": snapshot.course_code,
                "hijri_year": snapshot.hijri_year,
                "semester": snapshot.semester,
            },
            asdict(data["actor"]),
        )
        previous = (
            self.repository.improvements.previous_improvement_actions(prior).get(
                result.objective.code
            )
            if prior
            else None
        )
        return {
            "snapshot": snapshot,
            "result": result,
            "previous": previous,
            "current": self.repository.improvements.improvement_actions(offering_id).get(
                outcome_id
            ),
            "can_edit": data["actor"].role == Role.COORDINATOR
            and data["editable"]
            and result.achieved is False,
        }

    def save(self, user_id, offering_id, outcome_id, values):
        """Require a below-target outcome and a complete action."""
        from domain.calculation import compute

        with self.writing(user_id, offering_id, (Role.COORDINATOR,)) as (_, snapshot):
            result = next(
                (item for item in compute(snapshot) if item.objective.id == outcome_id), None
            )
            if result is None or result.achieved is not False:
                raise ValueError("يمكن تسجيل إجراء تحسين لمخرج دون المستهدف فقط")
            if (
                not values["action"].strip()
                or not values["owner"].strip()
                or not values["follow_up"]
            ):
                raise ValueError("أكمل بيانات إجراء التحسين")
            self.repository.improvements.save_improvement_action(outcome_id, values)
