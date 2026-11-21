"""Course selection and progress reads."""

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from domain.objects import Role
from domain.objects import Role
from services.reports import ReportService
from services.outcome_explanation import OutcomeExplanationService
from .forms import ReopenForm
from .submission_links import issue_links
from .http_errors import handled


@login_required
@handled
def index(request: HttpRequest) -> HttpResponse:
    """FR1-4 authorized course list."""
    service = ReportService()
    actor = service.actor(request.user.pk)
    role = actor.role
    filters = {key: request.GET.get(key, "").strip() for key in ("q", "hijri_year", "semester")}
    offerings = service.offerings(request.user.pk, filters)
    dashboard = service.dashboard(request.user.pk) if actor.has_role("instructor") else {}
    filter_dashboard(dashboard, offerings, filters)
    return render(
        request,
        "index.html",
        {
            "is_reviewer": actor.role == Role.REVIEWER,
            "can_manage_accounts": actor.has_role("administrator"),
            "is_instructor": role == "instructor",
            "has_instructor_dashboard": actor.has_role("instructor"),
            "offerings": offerings,
            "filters": filters,
            **dashboard,
            "can_create_subject": role in ("administrator", "coordinator"),
            "can_review": role == "department_head",
            "can_map": role in ("department_head", "quality_reviewer", "administrator"),
        },
    )


@login_required
@handled
def course(request: HttpRequest, offering_id: int) -> HttpResponse:
    """FR16 progress, results, narratives, and state actions on one course page."""
    data = ReportService().report(request.user.pk, offering_id)
    data["issue_links"] = issue_links(data)
    data["reopen_form"] = ReopenForm()
    snapshot = data["snapshot"]
    data["can_reuse_setup"] = (
        data["actor"].role in {"coordinator", "administrator"} and snapshot.is_empty_draft()
    )
    return render(request, "course.html", data)


@login_required
@handled
def outcome_explanation(request: HttpRequest, offering_id: int, outcome_id: int) -> HttpResponse:
    """Show the evidence behind one result without editing course data."""
    data = OutcomeExplanationService().explain(request.user.pk, offering_id, outcome_id)
    return render(request, "outcome_explanation.html", data)


def filter_dashboard(dashboard: dict, offerings: list, filters: dict) -> None:
    """Keep dashboard counts consistent with the already-authorized filtered course list."""
    if dashboard and any(filters.values()):
        allowed = {row["id"] for row in offerings}
        dashboard["dashboard_sections"] = [
            row for row in dashboard["dashboard_sections"] if row["offering_id"] in allowed
        ]
        summarize_dashboard(dashboard)


def summarize_dashboard(dashboard: dict) -> None:
    """Recompute the visible instructor totals after course filtering."""
    dashboard["dashboard_students"] = sum(
        row["students"] for row in dashboard["dashboard_sections"]
    )
    dashboard["dashboard_missing"] = sum(
        row["missing_marks"] for row in dashboard["dashboard_sections"]
    )
