"""Read-only review and coverage views for the pilot."""

from itertools import groupby
from operator import itemgetter

from domain.objects import Role
from domain.rules import require_role
from .reports import ReportService


class PilotService(ReportService):
    """Use existing report states and access roles for pilot dashboards."""

    def review_queue(self, user_id: int) -> list[dict]:
        """Order the department head's queue with submitted reports first."""
        require_role(self.actor(user_id), Role.HEAD)
        order = {"course_submitted": 0, "section_submitted": 1, "draft": 2, "approved": 3}
        return sorted(self.offerings(user_id), key=lambda row: order.get(row["report__state"], 4))

    def program_map(self, user_id: int) -> list[dict]:
        """Group approved evidence by the recorded program outcome code."""
        require_role(self.actor(user_id), Role.REVIEWER, Role.HEAD, Role.ADMINISTRATOR)
        return [
            {"code": code, "rows": list(rows)}
            for code, rows in groupby(
                self.repository.outcomes.approved_outcome_map(), itemgetter("program_code")
            )
        ]
