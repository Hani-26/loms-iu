"""Coordinator-owned outcome and narrative editing (FR6-7, FR19-20, DR5)."""

from dataclasses import asdict
from domain.revisions import require_content_revision
from domain.objects import FACULTY_FIELDS, AuditChange, Objective, Role
from domain.outcomes import (
    validate_outcome_identity,
    validate_outcome_fields,
    structural_outcome_changed,
)
from .base import BaseService


class CourseService(BaseService):
    """All coordinator edits invalidate section sign-off and recompute results."""

    def add_domain(self, user_id: int, offering_id: int, names: dict[str, str]) -> str:
        """Coordinator can add a domain while editing an unlocked assigned offering."""
        with self.writing(user_id, offering_id, (Role.COORDINATOR,)):
            validate_domain_names(names)
            names = {k: v.strip() for k, v in names.items()}
            reject_duplicate_domain(names, self.repository.outcomes.domains())
            return self.repository.outcomes.add_domain(names)

    def save_outcome(
        self,
        user_id: int,
        offering_id: int,
        outcome: Objective,
        expected_revision: str | None = None,
    ) -> int:
        """Save a shared outcome, audit target, and reject foreign outcome IDs."""
        with self.writing(user_id, offering_id, (Role.COORDINATOR,)) as (actor, snapshot):
            validate_outcome_identity(snapshot, outcome, expected_revision)
            validate_outcome_fields(
                outcome, {d["code"] for d in self.repository.outcomes.domains()}
            )
            values = asdict(outcome)
            values.pop("id")
            identity = (
                {"id": outcome.id, "offering_id": offering_id}
                if outcome.id
                else {"offering_id": offering_id, "code": outcome.code}
            )
            key, previous = self.repository.teaching.put("outcome", values, identity)
            self.audit(
                actor,
                offering_id,
                AuditChange(
                    "outcome",
                    key,
                    "target",
                    previous["target"] if previous else None,
                    outcome.target,
                ),
            )
            if structural_outcome_changed(previous, values):
                self.changed(offering_id)
            else:
                self.refresh(offering_id)
            return key

    def save_narratives(
        self,
        user_id: int,
        offering_id: int,
        narratives: dict[str, str],
        expected_revision: str | None = None,
    ) -> None:
        """Store the SRS narrative parts and faculty report details."""
        with self.writing(user_id, offering_id, (Role.COORDINATOR,)) as (_, snapshot):
            require_content_revision(snapshot.narratives, expected_revision)
            required = {"results", "recommendations", "topics", "plan"}
            if not required <= narratives.keys() <= required | FACULTY_FIELDS.keys():
                raise ValueError("أقسام التقرير غير مكتملة")
            if any(len(narratives.get(key, "")) > spec[2] for key, spec in FACULTY_FIELDS.items()):
                raise ValueError("إحدى قيم حقول التقرير أطول من الحد المسموح")
            report_id = self.repository.reports.report_id(offering_id)
            for kind, value in narratives.items():
                self.repository.teaching.put(
                    "narrative", {"text": value}, {"report_id": report_id, "kind": kind}
                )
            self.refresh(offering_id)


def validate_domain_names(names: dict[str, str]) -> None:
    """Require the existing Arabic/English labels and their bounded nonblank values."""
    if set(names) != {"name_ar", "name_en"} or any(
        not isinstance(v, str) or not v.strip() or len(v.strip()) > 120 for v in names.values()
    ):
        raise ValueError("Enter Arabic and English domain names (up to 120 characters each).")


def reject_duplicate_domain(names: dict[str, str], domains: list) -> None:
    """Reject either translated label when it duplicates an existing domain ignoring case."""
    if any(
        names["name_ar"].casefold() == d["name_ar"].casefold()
        or names["name_en"].casefold() == d["name_en"].casefold()
        for d in domains
    ):
        raise ValueError("A domain with this Arabic or English name already exists.")
