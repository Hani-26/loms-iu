"""Current and prior course improvement actions."""

from .contracts import ImprovementPort

from . import models as m


class ImprovementRepository(ImprovementPort):
    """Current and prior course improvement actions."""

    def improvement_actions(self, offering_id):
        """Read actions keyed by the course outcome ID."""
        return {
            row["outcome_id"]: row
            for row in m.ImprovementAction.objects.filter(outcome__offering_id=offering_id).values(
                "outcome_id", "action", "owner", "follow_up"
            )
        }

    def previous_improvement_actions(self, prior_id):
        """Match prior approved actions by outcome code rather than database ID."""
        return {
            row["outcome__code"]: row
            for row in m.ImprovementAction.objects.filter(
                outcome__offering_id=prior_id, outcome__offering__report__state="approved"
            ).values("outcome__code", "outcome__actual", "action", "owner", "follow_up")
        }

    def save_improvement_action(self, outcome_id, values):
        """Save one validated action."""
        m.ImprovementAction.objects.update_or_create(outcome_id=outcome_id, defaults=values)
