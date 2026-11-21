"""Authorized course listings, dashboards and prior offerings."""

from .contracts import CatalogPort

from typing import Any
from django.db.models import Count, Q, OuterRef, Subquery, Value, IntegerField
from django.db.models.functions import Coalesce
from . import models as m


class CatalogRepository(CatalogPort):
    """Authorized course listings, dashboards and prior offerings."""

    def offerings(self, actor: dict, filters: dict | None = None) -> list[dict]:
        """Return only authorized offering headers, using one aggregate query."""
        rows = m.CourseOffering.objects.filter(trashed_at__isnull=True).select_related("report")
        roles = {actor["role"], *actor["additional_roles"]}
        if roles == {"quality_reviewer"}:
            rows = rows.filter(report__state="approved")
        rows, section_scope = scoped_offerings(rows, actor, roles)
        rows = filtered_offerings(rows, filters)
        # Count independently of search joins so searching by instructor does
        # not change the course's displayed total.
        students = scoped_students(actor, roles)
        student_count = (
            students.values("section__offering_id")
            .annotate(total=Count("student_id", distinct=True))
            .values("total")[:1]
        )
        return list(
            rows.annotate(
                student_count=Coalesce(
                    Subquery(student_count), Value(0), output_field=IntegerField()
                ),
                course_title=Subquery(
                    m.NarrativeSection.objects.filter(
                        report__offering_id=OuterRef("pk"), kind="course_title"
                    ).values("text")[:1]
                ),
                section_count=Count("sections", filter=section_scope, distinct=True),
            ).values(
                "id",
                "course_code",
                "course_title",
                "hijri_year",
                "semester",
                "report__state",
                "section_count",
                "student_count",
                "coordinator__username",
                "coordinator__first_name",
                "coordinator__last_name",
            )
        )

    def instructor_dashboard(self, user_id: int) -> list[dict]:
        """Fetch assigned, non-trashed section summaries in four bounded queries."""
        sections = list(
            m.Section.objects.filter(
                instructor_id=user_id, offering__trashed_at__isnull=True
            ).values(
                "id",
                "number",
                "submitted",
                "offering_id",
                "offering__course_code",
                "offering__hijri_year",
                "offering__semester",
                "offering__report__state",
                "offering__coordinator__username",
                "offering__coordinator__first_name",
                "offering__coordinator__last_name",
            )
        )
        ids = [row["id"] for row in sections]
        learners, questions, marks = dashboard_counts(ids)
        for row in sections:
            counts = learners.get(row["id"], {"students": 0, "included": 0})
            row.update(counts)
            row["questions"] = questions.get(row["id"], 0)
            row["missing_marks"] = max(
                0, counts["included"] * row["questions"] - marks.get(row["id"], 0)
            )
        return sections

    def previous_setup_id(self, snapshot, actor):
        """Find the latest earlier approved setup the caller may access."""
        prior = m.CourseOffering.objects.filter(
            course_code=snapshot["course_code"], report__state="approved", trashed_at__isnull=True
        )
        prior = prior.filter(
            Q(hijri_year__lt=snapshot["hijri_year"])
            | Q(hijri_year=snapshot["hijri_year"], semester__lt=snapshot["semester"])
        )
        if actor["role"] == "coordinator":
            prior = prior.filter(coordinator_id=actor["id"])
        return prior.order_by("-hijri_year", "-semester").values_list("id", flat=True).first()

    def previous(self, identity: dict) -> dict[str, Any]:
        """FR24 nearest earlier approved offering, matched by course and outcome code."""
        prior = (
            m.CourseOffering.objects.filter(
                course_code=identity["course_code"],
                report__state="approved",
                trashed_at__isnull=True,
            )
            .filter(
                Q(hijri_year__lt=identity["hijri_year"])
                | Q(hijri_year=identity["hijri_year"], semester__lt=identity["semester"])
            )
            .order_by("-hijri_year", "-semester")
            .first()
        )
        return dict(prior.outcomes.values_list("code", "actual")) if prior else {}


def scoped_offerings(rows, actor: dict, roles: set) -> tuple:
    """Apply staff scope to both the visible offering and its section-count annotation."""
    section_scope = Q()
    if not roles.intersection({"administrator", "department_head", "quality_reviewer"}):
        instructor_scope = (
            Q(sections__instructor_id=actor["id"]) if "instructor" in roles else Q(pk__in=[])
        )
        coordinator_scope = (
            Q(coordinator_id=actor["id"]) if "coordinator" in roles else Q(pk__in=[])
        )
        section_scope = instructor_scope | coordinator_scope
        rows = rows.filter(section_scope)
    return rows, section_scope


def filtered_offerings(rows, filters: dict | None):
    """Apply course, instructor and academic-period filters without changing count scope."""
    filters = filters or {}
    query = filters.get("q", "").strip()
    if query:
        rows = rows.filter(
            Q(course_code__icontains=query)
            | Q(
                report__narratives__kind="course_title",
                report__narratives__text__icontains=query,
            )
            | Q(sections__number__icontains=query)
            | Q(sections__instructor__first_name__icontains=query)
            | Q(sections__instructor__last_name__icontains=query)
            | Q(sections__instructor__username__icontains=query)
        )
    for key in ("hijri_year", "semester"):
        value = filters.get(key, "")
        if value.isdigit():
            rows = rows.filter(**{key: int(value)})
    return rows


def scoped_students(actor: dict, roles: set):
    """Count distinct students within the same whole-course or assigned-section scope."""
    students = m.Enrollment.objects.filter(section__offering_id=OuterRef("pk"))
    if not roles.intersection({"administrator", "department_head", "quality_reviewer"}):
        if "instructor" in roles:
            scope = Q(section__instructor_id=actor["id"])
            if "coordinator" in roles:
                scope |= Q(section__offering__coordinator_id=actor["id"])
            students = students.filter(scope)
    return students


def dashboard_counts(ids: list[int]) -> tuple[dict, dict, dict]:
    """Aggregate students, configured questions and saved included marks in three queries."""
    learners = {
        row["section_id"]: row
        for row in m.Enrollment.objects.filter(section_id__in=ids)
        .values("section_id")
        .annotate(
            students=Count("id"),
            included=Count("id", filter=~Q(status__in=["withdrawn", "denied"])),
        )
    }
    questions = {
        row["assessment__section_id"]: row["total"]
        for row in m.Question.objects.filter(assessment__section_id__in=ids)
        .values("assessment__section_id")
        .annotate(total=Count("id"))
    }
    marks = {
        row["enrollment__section_id"]: row["total"]
        for row in m.Mark.objects.filter(enrollment__section_id__in=ids)
        .exclude(enrollment__status__in=["withdrawn", "denied"])
        .values("enrollment__section_id")
        .annotate(total=Count("id"))
    }
    return learners, questions, marks
