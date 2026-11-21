"""Preserve proposed edits beside current stored values on HTTP 409."""

from dataclasses import asdict
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from services.reports import ReportService
from .forms import NarrativeForm, OutcomeForm
from .i18n import ui_text


def section_conflict(request: HttpRequest, offering_id: int, section_id: int) -> HttpResponse:
    """Preserve proposed entries beside the latest saved values after a conflict."""
    data = ReportService().section(request.user.pk, offering_id, section_id)
    rows = []
    for learner in data["group"].learners:
        for question in data["group"].items:
            prefix = "response" if question.answer_key else "mark"
            name = f"{prefix}_{learner.id}_{question.id}"
            if name in request.POST:
                current = (
                    learner.responses.get(question.id, "")
                    if question.answer_key
                    else learner.marks.get(question.id)
                )
                rows.append(
                    {
                        "student": learner.number,
                        "field": f"{question.assessment_id} · {question.number}",
                        "saved": current,
                        "proposed": request.POST[name],
                    }
                )
        name = f"grade_{learner.id}"
        if name in request.POST:
            rows.append(
                {
                    "student": learner.number,
                    "field": ui_text("التقدير"),
                    "saved": learner.letter_grade,
                    "proposed": request.POST[name],
                }
            )
    return render(request, "section_conflict.html", {**data, "conflict_rows": rows}, status=409)


def editor_conflict(request: HttpRequest, offering_id: int, outcome_id: int | None) -> HttpResponse:
    """Retain proposed narrative/outcome text next to the current saved content."""
    data = ReportService().report(request.user.pk, offering_id)
    if outcome_id:
        current = next(
            (asdict(row) for row in data["snapshot"].objectives if row.id == outcome_id), {}
        )
        form = OutcomeForm(domains=data["domains"])
    else:
        current = data["snapshot"].narratives
        form = NarrativeForm()
    rows = [
        {
            "label": str(field.label),
            "saved": current.get(name, ""),
            "proposed": request.POST.get(name, ""),
        }
        for name, field in form.fields.items()
        if name != "id"
    ]
    return render(
        request, "editor_conflict.html", {"rows": rows, "reload_url": request.path}, status=409
    )
