"""Report submission, preview and download adapters."""

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django.views.decorators.clickjacking import xframe_options_sameorigin
from domain.objects import Role
from domain.rules import require_role
from domain.objects import Role
from services.exporting import ExportService
from services.reports import ReportService
from services.workflow import WorkflowService
from .forms import ReopenForm
from .submission_links import issue_links
from .http_errors import handled


@login_required
@require_POST
@handled
def workflow(request: HttpRequest, offering_id: int, action: str) -> HttpResponse:
    """FR21-23 state transitions are POST-only and CSRF protected."""
    service = WorkflowService()
    if action == "submit":
        service.submit_course(request.user.pk, offering_id)
    elif action == "approve":
        service.approve(request.user.pk, offering_id)
    elif action == "reopen":
        form = ReopenForm(request.POST)
        if not form.is_valid():
            raise ValueError(form.errors.as_text())
        service.reopen(request.user.pk, offering_id, form.cleaned_data["reason"])
    else:
        raise ValueError("عملية غير معروفة")
    return redirect("course", offering_id=offering_id)


@login_required
@handled
def export(request: HttpRequest, offering_id: int, format: str) -> HttpResponse:
    """Authorized Arabic Word/PDF attachment."""
    content = ExportService().export(request.user.pk, offering_id, format)
    content_type = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }[format]
    response = HttpResponse(content, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="loms-{offering_id}.{format}"'
    return response


@login_required
@handled
def report_preview(request, offering_id):
    """Open the report in the browser before download."""
    data = ReportService().report(request.user.pk, offering_id)
    require_role(data["actor"], Role.COORDINATOR, Role.HEAD, Role.REVIEWER, Role.ADMINISTRATOR)
    return render(request, "report_preview.html", {"offering_id": offering_id})


@login_required
@xframe_options_sameorigin
@handled
def report_preview_pdf(request, offering_id):
    """Serve the same PDF as the download using inline disposition."""
    content = ExportService().export(request.user.pk, offering_id, "pdf")
    response = HttpResponse(content, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="loms-{offering_id}.pdf"'
    return response


@login_required
@handled
def submission_review(request, offering_id):
    """Review calculated completion and overrides before course submission."""
    data = ReportService().report(request.user.pk, offering_id)
    require_role(data["actor"], Role.COORDINATOR)
    data["issue_links"] = issue_links(data)
    data["summary_sections"] = [
        {
            "group": group,
            "students": len(group.learners),
            "overrides": sum(learner.grade_override for learner in group.learners),
        }
        for group in data["snapshot"].groups
    ]
    return render(request, "submission_review.html", data)


@login_required
@handled
def report_changes(request, offering_id):
    """Read the latest reopening reason and subsequent audited changes."""
    return render(
        request,
        "report_changes.html",
        ReportService().changes_since_reopen(request.user.pk, offering_id),
    )
