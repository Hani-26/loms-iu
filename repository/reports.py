"""Course report state, sign-offs and submission dates."""

from .contracts import ReportPort

from . import models as m
from django.db.models import Manager


class ReportRepository(ReportPort):
    """Course report state, sign-offs and submission dates."""

    _reports: Manager[m.Report]
    _sections: Manager[m.Section]

    def __init__(
        self,
        *,
        reports: Manager[m.Report] | None = None,
        sections: Manager[m.Section] | None = None
    ) -> None:
        """Share the report/section stores across this report lifecycle adapter."""
        self._reports = reports if reports is not None else m.Report.objects
        self._sections = sections if sections is not None else m.Section.objects

    def invalidate(self, offering_id: int, section_id: int | None = None) -> None:
        """Editing invalidates affected sign-off; report state follows remaining sections."""
        sections = self._sections.filter(offering_id=offering_id)
        (sections.filter(pk=section_id) if section_id else sections).update(submitted=False)
        state = "section_submitted" if sections.filter(submitted=True).exists() else "draft"
        self._reports.filter(offering_id=offering_id).update(state=state)

    def set_state(self, offering_id: int, state: str, section_id: int | None = None) -> None:
        """Persist a validated state transition."""
        if section_id:
            self._sections.filter(pk=section_id, offering_id=offering_id).update(submitted=True)
        if state == "draft":
            self._sections.filter(offering_id=offering_id).update(submitted=False)
        self._reports.filter(offering_id=offering_id).update(state=state)

    def report_id(self, offering_id: int) -> int:
        """Resolve a report FK behind the repository boundary."""
        return self._reports.values_list("id", flat=True).get(offering_id=offering_id)

    def set_report_date(self, offering_id: int, hijri_date: str) -> None:
        """DR5 stores Hijri text rather than an incorrectly labeled Gregorian date."""
        self._reports.filter(offering_id=offering_id).update(hijri_date=hijri_date)
