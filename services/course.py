"""Coordinator-owned outcome and narrative editing (FR6-7, FR19-20, DR5)."""

from dataclasses import asdict
from decimal import Decimal
from domain.revisions import require_content_revision
from domain.calculation import half_up
from domain.objects import FACULTY_FIELDS, AuditChange, Objective, OutcomeDomain, Role
from domain.rules import require_role
from .base import BaseService


class CourseService(BaseService):
    """All coordinator edits invalidate section sign-off and recompute results."""

    def add_domain(self, user_id: int, offering_id: int, names: dict[str, str]) -> str:
        """Coordinator can add a domain while editing an unlocked assigned offering."""
        with self.writing(user_id, offering_id, (Role.COORDINATOR,)):
            if set(names) != {"name_ar", "name_en"} or any(
                not isinstance(v, str) or not v.strip() or len(v.strip()) > 120
                for v in names.values()
            ):
                raise ValueError(
                    "Enter Arabic and English domain names (up to 120 characters each)."
                )
            names = {k: v.strip() for k, v in names.items()}
            if any(
                names["name_ar"].casefold() == d["name_ar"].casefold()
                or names["name_en"].casefold() == d["name_en"].casefold()
                for d in self.repository.outcomes.domains()
            ):
                raise ValueError("A domain with this Arabic or English name already exists.")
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
            if not outcome.id and any(row.code == outcome.code for row in snapshot.objectives):
                raise ValueError("رمز مخرج التعلم موجود بالفعل. استخدم تعديل المخرج.")
            if outcome.id:
                stored = next((row for row in snapshot.objectives if row.id == outcome.id), None)
                require_content_revision(stored, expected_revision)
            if outcome.id and outcome.id not in {o.id for o in snapshot.objectives}:
                raise ValueError("المخرج لا ينتمي إلى المقرر")
            if outcome.domain not in {
                d["code"] for d in self.repository.outcomes.domains()
            } or not all(
                x.strip() for x in (outcome.code, outcome.statement, outcome.program_code)
            ):
                raise ValueError("حقول مخرج التعلم غير مكتملة")
            if (
                not outcome.target.is_finite()
                or not Decimal(0) <= outcome.target <= Decimal(100)
                or half_up(outcome.target, 2) != outcome.target
            ):
                raise ValueError("المستهدف يجب أن يكون بين صفر و١٠٠ بمنزلتين عشريتين كحد أقصى")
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
            structural = ("code", "statement", "domain", "program_code", "target")
            if previous is None or any(previous[k] != values[k] for k in structural):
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
