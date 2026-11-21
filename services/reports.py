"""Authorized report/progress reads and FR24 previous offering comparison."""

from dataclasses import asdict, replace
from domain.revisions import section_revision
from domain.calculation import compute, grade_table
from .section_readmodel import student_rows, setup_steps
from domain.objects import Actor, Role
from domain.rules import AccessDenied, authorize, section_issues, submission_issues
from .base import BaseService


class ReportService(BaseService):
    """Read models contain only the caller's permitted student information."""

    def offerings(self, user_id: int, filters: dict | None = None) -> list[dict]:
        """FR1-4 course selection after authentication."""
        rows = self.repository.catalog.offerings(asdict(self.actor(user_id)), filters)
        for row in rows:
            row["coordinator_name"] = (
                " ".join((row["coordinator__first_name"], row["coordinator__last_name"])).strip()
                or row["coordinator__username"]
            )
        return rows

    def dashboard(self, user_id: int) -> dict:
        """FR16: instructor-only overview; never expose another instructor's class."""
        if not self.actor(user_id).has_role(Role.INSTRUCTOR):
            raise AccessDenied("Instructor dashboard requires an instructor role")
        sections = self.repository.catalog.instructor_dashboard(user_id)
        for row in sections:
            prepare_dashboard_row(row)
        return {
            "dashboard_sections": sections,
            "dashboard_students": sum(s["students"] for s in sections),
            "dashboard_missing": sum(s["missing_marks"] for s in sections),
        }

    def report(self, user_id: int, offering_id: int) -> dict:
        """Build a bounded-query report model; reviewer reads approved reports only."""
        actor = self.actor(user_id)
        snapshot = self.snapshot(offering_id)
        actor, snapshot = authorized_report(actor, snapshot)
        results = compute(snapshot)
        previous = (
            self.repository.catalog.previous(
                {
                    "course_code": snapshot.course_code,
                    "hijri_year": snapshot.hijri_year,
                    "semester": snapshot.semester,
                }
            )
            if actor.role != Role.INSTRUCTOR
            else {}
        )
        content = course_content(snapshot, results, previous)
        domains = self.repository.outcomes.domains()
        return {
            "actor": actor,
            "snapshot": snapshot,
            **content,
            "domains": domains,
            "domain_names_ar": {d["code"]: d["name_ar"] for d in domains},
            "notices": self.repository.outcomes.notifications(actor.id, offering_id),
            "issues": submission_issues(snapshot, results=results),
            "editable": snapshot.state not in ("approved", "course_submitted"),
        }

    def section(self, user_id: int, offering_id: int, section_id: int) -> dict:
        """Read assigned section marks and once-only examination totals."""
        report = self.report(user_id, offering_id)
        group = self.group(report["snapshot"], section_id)
        authorize(report["actor"], report["snapshot"], section_id)
        rows = student_rows(group)
        steps = setup_steps(group, rows)
        actor = report["actor"]
        if group.instructor_id == actor.id and actor.has_role(Role.INSTRUCTOR):
            actor = Actor(actor.id, Role.INSTRUCTOR)
        return {
            **report,
            "actor": actor,
            "group": group,
            "section_revision": section_revision(group),
            "student_rows": rows,
            "setup_steps": steps,
            "issues": section_issues(group),
        }

    def changes_since_reopen(self, user_id: int, offering_id: int) -> dict:
        """Only whole-course readers can inspect the post-reopen summary."""
        data = self.report(user_id, offering_id)
        if data["actor"].role == Role.INSTRUCTOR:
            raise AccessDenied("Course review requires a whole-course role.")
        return {**data, **self.repository.audit.reopened_changes(offering_id)}


def prepare_dashboard_row(row: dict) -> None:
    """Attach coordinator identity, workflow state and the instructor's next step."""
    row["coordinator_name"] = (
        " ".join(
            (
                row["offering__coordinator__first_name"],
                row["offering__coordinator__last_name"],
            )
        ).strip()
        or row["offering__coordinator__username"]
    )
    locked = row["offering__report__state"] in ("approved", "course_submitted")
    row["locked"] = locked
    row["next_anchor"] = next_dashboard_step(row)
    row["status_label"] = dashboard_status(row)


def authorized_report(actor: Actor, snapshot):
    """Resolve the effective teaching role and filter before computing any student data."""
    actor = effective_report_actor(actor, snapshot)
    authorize(actor, snapshot)
    if actor.role == Role.REVIEWER and snapshot.state != "approved":
        raise AccessDenied("يمكن لمراجع الجودة فتح التقارير المعتمدة فقط")
    if actor.role == Role.INSTRUCTOR:
        snapshot = replace(
            snapshot, groups=tuple(g for g in snapshot.groups if g.instructor_id == actor.id)
        )
    return actor, snapshot


def course_content(snapshot, results: tuple, previous: dict) -> dict:
    """Build outcome comparisons and grade populations from an authorized snapshot."""
    learners = tuple(s for group in snapshot.groups for s in group.learners)
    outcome_rows = course_outcome_rows(snapshot, results, previous)
    return {
        "outcome_rows": outcome_rows,
        "grades": grade_table(learners),
        "started": len(learners),
        "finished": sum(s.status == "active" and bool(s.letter_grade) for s in learners),
    }


def next_dashboard_step(row: dict) -> str:
    """Choose the first incomplete step in the existing instructor setup workflow."""
    return (
        "add-student"
        if not row["students"]
        else (
            "questions" if not row["questions"] else "marks" if row["missing_marks"] else "submit"
        )
    )


def dashboard_status(row: dict) -> str:
    """Describe approval, submission lock, section submission or draft in priority order."""
    locked = row["locked"]
    return (
        "معتمد ومقفل"
        if row["offering__report__state"] == "approved"
        else (
            "مقدم للاعتماد" if locked else "تم تقديم الشعبة" if row["submitted"] else "قيد الإعداد"
        )
    )


def effective_report_actor(actor: Actor, snapshot) -> Actor:
    """Use teaching access when a dual-role coordinator is assigned only as an instructor."""
    if (
        actor.role == Role.COORDINATOR
        and snapshot.coordinator_id != actor.id
        and actor.has_role(Role.INSTRUCTOR)
    ):
        actor = Actor(actor.id, Role.INSTRUCTOR)

    return actor


def course_outcome_rows(snapshot, results: tuple, previous: dict) -> list[dict]:
    """Join each computed outcome with prior course evidence and ordered section contributions."""
    outcome_rows = [
        {
            "result": r,
            "previous": previous.get(r.objective.code),
            "sections": [{"group": g, "level": r.sections[g.id]} for g in snapshot.groups],
        }
        for r in results
    ]
    return outcome_rows
