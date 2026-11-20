"""Reuse an approved offering's setup in an empty draft of the same course."""

from dataclasses import asdict

from domain.objects import AuditChange, Role
from .base import BaseService


class SetupReuseService(BaseService):
    """Copy only setup records under the destination offering's write lock."""

    def plan(self, actor, target):
        """Resolve eligible source and section pairs for preview and confirmation."""
        if (
            target.state != "draft"
            or target.objectives
            or any(group.assessments for group in target.groups)
        ):
            raise ValueError("يمكن نسخ الإعداد فقط إلى مسودة لا تحتوي على مخرجات أو تقييمات")
        prior_id = self.repository.catalog.previous_setup_id(
            {
                "course_code": target.course_code,
                "hijri_year": target.hijri_year,
                "semester": target.semester,
            },
            asdict(actor),
        )
        if prior_id is None:
            raise ValueError("لا يوجد إعداد معتمد سابق متاح لهذا المقرر")
        prior = self.snapshot(prior_id)
        if prior.state != "approved" or not prior.objectives:
            raise ValueError("لا يوجد إعداد معتمد سابق متاح لهذا المقرر")
        by_number = {group.number: group for group in prior.groups}
        pairs = [
            (by_number[group.number], group) for group in target.groups if group.number in by_number
        ]
        return prior, pairs

    def preview(self, user_id, offering_id):
        """Return a summary without student data or answer keys."""
        with self.writing(user_id, offering_id, (Role.COORDINATOR, Role.ADMINISTRATOR)) as (
            actor,
            target,
        ):
            prior, pairs = self.plan(actor, target)
            return {
                "source": prior.id,
                "year": prior.hijri_year,
                "semester": prior.semester,
                "outcomes": len(prior.objectives),
                "outcome_details": prior.objectives,
                "sections": [
                    (new.number, len(old.assessments), len(old.items)) for old, new in pairs
                ],
            }

    def copy(self, user_id, offering_id, source_id):
        """Copy outcomes, targets, assessments and mappings without importing student records."""
        with self.writing(user_id, offering_id, (Role.COORDINATOR, Role.ADMINISTRATOR)) as (
            actor,
            target,
        ):
            prior, pairs = self.plan(actor, target)
            if prior.id != source_id:
                raise ValueError("تغير الإعداد السابق. راجع المعاينة مرة أخرى")
            outcomes = {}
            for outcome in prior.objectives:
                values = {
                    key: getattr(outcome, key)
                    for key in ("code", "statement", "domain", "program_code", "target")
                }
                key, _ = self.repository.teaching.put(
                    "outcome", values, {"offering_id": offering_id, "code": outcome.code}
                )
                outcomes[outcome.id] = key
                self.audit(
                    actor, offering_id, AuditChange("outcome", key, "target", None, outcome.target)
                )
            for old, new in pairs:
                assessments = {}
                for exam in old.assessments:
                    key, _ = self.repository.teaching.put(
                        "assessment", {"section_id": new.id, "kind": exam["kind"]}, {"id": None}
                    )
                    assessments[exam["id"]] = key
                for item in old.items:
                    values = {
                        "assessment_id": assessments[item.assessment_id],
                        "number": item.number,
                        "max_mark": item.max_mark,
                        "answer_key": item.answer_key,
                    }
                    key, _ = self.repository.teaching.put("question", values, {"id": None})
                    links = sorted(outcomes[old_id] for old_id in item.outcome_ids)
                    self.repository.teaching.set_links(key, links)
                    self.audit(actor, offering_id, AuditChange("question", key, "links", [], links))
            self.changed(offering_id)
