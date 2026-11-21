"""Coordinator outcome, narrative and improvement editors."""

from dataclasses import asdict
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from domain.objects import Objective
from domain.revisions import content_revision
from services.course import CourseService
from services.reports import ReportService
from services.improvement import ImprovementService
from .forms import NarrativeForm, OutcomeForm
from .forms import ImprovementForm
from .i18n import ui_text, error_text
from .http_errors import handled


@login_required
@handled
def outcome(request: HttpRequest, offering_id: int, outcome_id: int = 0) -> HttpResponse:
    """FR7 shared outcome editor, guarded by service on every save."""
    data = ReportService().report(request.user.pk, offering_id)
    initial = outcome_initial(data["snapshot"], outcome_id)
    post = request.POST.copy() if request.method == "POST" else None
    data, domain_error = apply_domain(request, data, post)
    form = OutcomeForm(post, initial=initial, domains=data["domains"])
    if request.method == "POST" and post.get("action") != "add_domain" and form.is_valid():
        save_outcome_form(request, form, (offering_id, outcome_id))
        return redirect("course", offering_id=offering_id)
    return render(
        request,
        "form.html",
        {
            **data,
            "form": form,
            "allow_domain": data["actor"].role == "coordinator" and data["editable"],
            "domain_error": domain_error,
            "edit_revision": (
                request.POST.get("revision", content_revision(initial))
                if request.method == "POST"
                else content_revision(initial)
            ),
            "title": "تعريف مخرجات التعلم",
        },
    )


@login_required
@handled
def narratives(request: HttpRequest, offering_id: int) -> HttpResponse:
    """FR19 coordinator narrative editor."""
    data = ReportService().report(request.user.pk, offering_id)
    form = NarrativeForm(request.POST or None, initial=data["snapshot"].narratives)
    if request.method == "POST" and form.is_valid():
        values = dict(form.cleaned_data)
        CourseService().save_narratives(
            request.user.pk, offering_id, values, expected_revision=request.POST.get("revision", "")
        )
        return redirect("course", offering_id=offering_id)
    return render(
        request,
        "form.html",
        {
            **data,
            "form": form,
            "edit_revision": (
                request.POST.get("revision", content_revision(data["snapshot"].narratives))
                if request.method == "POST"
                else content_revision(data["snapshot"].narratives)
            ),
            "title": "أقسام التقرير",
        },
    )


@login_required
@handled
def improvement(request: HttpRequest, offering_id: int, outcome_id: int) -> HttpResponse:
    """Review an earlier action or record a new one for a missed target."""
    service = ImprovementService()
    data = service.follow_up(request.user.pk, offering_id, outcome_id)
    form = ImprovementForm(request.POST or None, initial=data["current"])
    if request.method == "POST" and form.is_valid():
        service.save(request.user.pk, offering_id, outcome_id, form.cleaned_data)
        messages.success(request, ui_text("تم الحفظ بنجاح"))
        return redirect("improvement", offering_id=offering_id, outcome_id=outcome_id)
    return render(request, "improvement.html", {**data, "form": form})


def outcome_initial(snapshot, outcome_id: int) -> dict:
    """Resolve the initial outcome strictly within the authorized offering."""
    stored = snapshot.outcome(outcome_id)
    initial = asdict(stored) if stored is not None else {}
    if outcome_id and not initial:
        raise ValueError("المخرج غير موجود في المقرر")
    return initial


def apply_domain(request: HttpRequest, data: dict, post) -> tuple:
    """Create a requested domain and refresh choices without submitting the outcome."""
    offering_id = data["snapshot"].id
    domain_error = ""
    if post is not None and post.get("action") == "add_domain":
        try:
            post["domain"] = CourseService().add_domain(
                request.user.pk,
                offering_id,
                {"name_ar": post.get("name_ar", ""), "name_en": post.get("name_en", "")},
            )
            data = ReportService().report(request.user.pk, offering_id)
        except ValueError as exc:
            domain_error = error_text(exc)
    return data, domain_error


def save_outcome_form(request: HttpRequest, form: OutcomeForm, identity: tuple) -> None:
    """Adapt the validated outcome and its revision to the existing atomic service."""
    offering_id, outcome_id = identity
    values = dict(form.cleaned_data)
    values["id"] = outcome_id
    CourseService().save_outcome(
        request.user.pk,
        offering_id,
        Objective(**values),
        expected_revision=request.POST.get("revision", "") if outcome_id else None,
    )
