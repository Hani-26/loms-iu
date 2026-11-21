"""Bounded course graph reads detached from ORM instances."""

from .contracts import SnapshotPort

from django.db import connection, transaction
from django.db.models import Prefetch
from . import models as m


class SnapshotRepository(SnapshotPort):
    """Bounded course graph reads detached from ORM instances."""

    def snapshot(self, offering_id: int) -> dict:
        """Read one committed graph, or join the caller's protected write transaction."""
        if connection.in_atomic_block:
            return self._load(offering_id)
        with transaction.atomic():
            if connection.vendor == "postgresql":
                with connection.cursor() as cursor:
                    cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            return self._load(offering_id)

    def _load(self, offering_id: int) -> dict:
        """Materialize the entire detached graph with nine bounded data queries."""
        enrollments = m.Enrollment.objects.select_related("student").prefetch_related("marks")
        assessments = m.Assessment.objects.prefetch_related("questions__links")
        sections = m.Section.objects.prefetch_related(
            Prefetch("enrollments", queryset=enrollments),
            Prefetch("assessments", queryset=assessments),
        )
        offering = (
            m.CourseOffering.objects.select_related("report")
            .prefetch_related(
                "outcomes", "report__narratives", Prefetch("sections", queryset=sections)
            )
            .filter(pk=offering_id, trashed_at__isnull=True)
            .first()
        )
        if offering is None:
            raise ValueError("المقرر غير موجود")
        groups = []
        for section in offering.sections.all():
            learners = []
            for enrollment in section.enrollments.all():
                marks = list(enrollment.marks.all())
                learners.append(
                    {
                        "id": enrollment.id,
                        "number": enrollment.student.number,
                        "name": enrollment.student.name,
                        "status": enrollment.status,
                        "letter_grade": enrollment.letter_grade,
                        "grade_override": enrollment.grade_override,
                        "marks": {x.question_id: x.value for x in marks},
                        "responses": {x.question_id: x.response for x in marks},
                    }
                )
            exams = list(section.assessments.all())
            items = [
                {
                    "id": q.id,
                    "assessment_id": exam.id,
                    "number": q.number,
                    "max_mark": q.max_mark,
                    "answer_key": q.answer_key,
                    "outcome_ids": tuple(link.outcome_id for link in q.links.all()),
                }
                for exam in exams
                for q in exam.questions.all()
            ]
            groups.append(
                {
                    "id": section.id,
                    "number": section.number,
                    "instructor_id": section.instructor_id,
                    "submitted": section.submitted,
                    "learners": learners,
                    "items": items,
                    "assessments": tuple({"id": a.id, "kind": a.kind} for a in exams),
                }
            )
        objectives = [
            {
                key: getattr(o, key)
                for key in (
                    "id",
                    "code",
                    "statement",
                    "domain",
                    "program_code",
                    "target",
                    "measurement_comment",
                )
            }
            for o in offering.outcomes.all()
        ]
        return {
            "id": offering.id,
            "course_code": offering.course_code,
            "hijri_year": offering.hijri_year,
            "semester": offering.semester,
            "coordinator_id": offering.coordinator_id,
            "state": offering.report.state,
            "hijri_date": offering.report.hijri_date,
            "groups": groups,
            "objectives": objectives,
            "narratives": {n.kind: n.text for n in offering.report.narratives.all()},
        }
