"""Course report state, sign-offs and submission dates."""

from .contracts import ReportPort

from . import models as m


class ReportRepository(ReportPort):
    """Course report state, sign-offs and submission dates."""

    def invalidate(self, offering_id: int, section_id: int | None = None) -> None:
        """Editing invalidates affected sign-off; report state follows remaining sections."""
        sections = m.Section.objects.filter(offering_id=offering_id)
        (sections.filter(pk=section_id) if section_id else sections).update(submitted=False)
        state = "section_submitted" if sections.filter(submitted=True).exists() else "draft"
        m.Report.objects.filter(offering_id=offering_id).update(state=state)

    def set_state(self, offering_id: int, state: str, section_id: int | None = None) -> None:
        """Persist a validated state transition."""
        if section_id:
            m.Section.objects.filter(pk=section_id, offering_id=offering_id).update(submitted=True)
        if state == "draft":
            m.Section.objects.filter(offering_id=offering_id).update(submitted=False)
        m.Report.objects.filter(offering_id=offering_id).update(state=state)

    def report_id(self, offering_id: int) -> int:
        """Resolve a report FK behind the repository boundary."""
        return m.Report.objects.values_list("id", flat=True).get(offering_id=offering_id)

    def set_report_date(self, offering_id: int, hijri_date: str) -> None:
        """DR5 stores Hijri text rather than an incorrectly labeled Gregorian date."""
        m.Report.objects.filter(offering_id=offering_id).update(hijri_date=hijri_date)
