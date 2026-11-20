"""Authorized report/progress reads and FR24 previous offering comparison."""

from dataclasses import asdict, replace
from domain.revisions import section_revision
from domain.calculation import automatic_grade, compute, exam_total, grade_table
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
            row["next_anchor"] = (
                "add-student"
                if not row["students"]
                else (
                    "questions"
                    if not row["questions"]
                    else "marks" if row["missing_marks"] else "submit"
                )
            )
            row["status_label"] = (
                "معتمد ومقفل"
                if row["offering__report__state"] == "approved"
                else (
                    "مقدم للاعتماد"
                    if locked
                    else "تم تقديم الشعبة" if row["submitted"] else "قيد الإعداد"
                )
            )
        return {
            "dashboard_sections": sections,
            "dashboard_students": sum(s["students"] for s in sections),
            "dashboard_missing": sum(s["missing_marks"] for s in sections),
        }

    def report(self, user_id: int, offering_id: int) -> dict:
        """Build a bounded-query report model; reviewer reads approved reports only."""
        actor = self.actor(user_id)
        snapshot = self.snapshot(offering_id)
        if (
            actor.role == Role.COORDINATOR
            and snapshot.coordinator_id != actor.id
            and actor.has_role(Role.INSTRUCTOR)
        ):
            actor = Actor(actor.id, Role.INSTRUCTOR)
        authorize(actor, snapshot)
        if actor.role == Role.REVIEWER and snapshot.state != "approved":
            raise AccessDenied("يمكن لمراجع الجودة فتح التقارير المعتمدة فقط")
        if actor.role == Role.INSTRUCTOR:
            snapshot = replace(
                snapshot, groups=tuple(g for g in snapshot.groups if g.instructor_id == actor.id)
            )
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
        learners = tuple(s for group in snapshot.groups for s in group.learners)
        outcome_rows = [
            {
                "result": r,
                "previous": previous.get(r.objective.code),
                "sections": [{"group": g, "level": r.sections[g.id]} for g in snapshot.groups],
            }
            for r in results
        ]
        domains = self.repository.outcomes.domains()
        return {
            "actor": actor,
            "snapshot": snapshot,
            "outcome_rows": outcome_rows,
            "domains": domains,
            "domain_names_ar": {d["code"]: d["name_ar"] for d in domains},
            "grades": grade_table(learners),
            "started": len(learners),
            "finished": sum(s.status == "active" and bool(s.letter_grade) for s in learners),
            "notices": self.repository.outcomes.notifications(actor.id, offering_id),
            "issues": submission_issues(snapshot, results=results),
            "editable": snapshot.state not in ("approved", "course_submitted"),
        }

    def section(self, user_id: int, offering_id: int, section_id: int) -> dict:
        """Read assigned section marks and once-only examination totals."""
        report = self.report(user_id, offering_id)
        group = self.group(report["snapshot"], section_id)
        authorize(report["actor"], report["snapshot"], section_id)
        rows = []
        for learner in group.learners:
            percentage, suggested_grade = automatic_grade(learner, group.items)
            rows.append(
                {
                    "learner": learner,
                    "percentage": percentage,
                    "suggested_grade": suggested_grade,
                    "missing": any(q.id not in learner.marks for q in group.items),
                    "marks": [
                        {
                            "question": q,
                            "value": learner.marks.get(q.id),
                            "response": learner.responses.get(q.id, ""),
                        }
                        for q in group.items
                    ],
                    "totals": [
                        {
                            "assessment": a,
                            "value": exam_total(
                                learner, tuple(q for q in group.items if q.assessment_id == a["id"])
                            ),
                        }
                        for a in group.assessments
                    ],
                }
            )
        steps = [
            {"anchor": "roster", "label": "قائمة الطلاب", "complete": bool(group.learners)},
            {
                "anchor": "assessment",
                "label": "التقييمات",
                "complete": {"midterm", "final"}.issubset({a["kind"] for a in group.assessments}),
            },
            {
                "anchor": "questions",
                "label": "ربط الأسئلة",
                "complete": bool(group.items) and all(q.outcome_ids for q in group.items),
            },
            {
                "anchor": "marks",
                "label": "الدرجات",
                "complete": bool(group.items)
                and bool(group.learners)
                and all(
                    not r["missing"]
                    for r in rows
                    if r["learner"].status not in ("withdrawn", "denied")
                ),
            },
            {"anchor": "submit", "label": "تقديم الشعبة للمنسق", "complete": group.submitted},
        ]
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
