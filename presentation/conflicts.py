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
        rows.extend(student_conflicts(learner, data["group"].items, request.POST))
    return render(request, "section_conflict.html", {**data, "conflict_rows": rows}, status=409)


def editor_conflict(request: HttpRequest, offering_id: int, outcome_id: int | None) -> HttpResponse:
    """Retain proposed narrative/outcome text next to the current saved content."""
    data = ReportService().report(request.user.pk, offering_id)
    if outcome_id:
        stored = data["snapshot"].outcome(outcome_id)
        current = asdict(stored) if stored is not None else {}
        form = OutcomeForm(domains=data["domains"])
    else:
        current = data["snapshot"].narratives
        form = NarrativeForm()
    rows = editor_rows(form, current, request.POST)
    return render(
        request, "editor_conflict.html", {"rows": rows, "reload_url": request.path}, status=409
    )


def student_conflicts(learner, items: tuple, post) -> list[dict]:
    """Compare one student's submitted question fields and grade with current stored values."""
    rows = []
    for question in items:
        prefix = "response" if question.answer_key else "mark"
        name = f"{prefix}_{learner.id}_{question.id}"
        if name in post:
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
                    "proposed": post[name],
                }
            )
    name = f"grade_{learner.id}"
    if name in post:
        rows.append(
            {
                "student": learner.number,
                "field": ui_text("التقدير"),
                "saved": learner.letter_grade,
                "proposed": post[name],
            }
        )
    return rows


def editor_rows(form, current: dict, post) -> list[dict]:
    """Retain the original translated field labels and omit the hidden identity field."""
    rows = [
        {
            "label": str(field.label),
            "saved": current.get(name, ""),
            "proposed": post.get(name, ""),
        }
        for name, field in form.fields.items()
        if name != "id"
    ]
    return rows
