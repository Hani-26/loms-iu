"""Recoverable course and semester trash adapters."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from services.trash import TrashService
from .i18n import ui_text
from .http_errors import handled


@login_required
@handled
def trash_bin(request):
    """Group managed drafts by semester and list recoverable courses."""
    data = TrashService().listing(request.user.pk)
    periods = {}
    for row in data["drafts"]:
        period = (row["hijri_year"], row["semester"])
        periods.setdefault(period, []).append(row)
    data["periods"] = [
        {"year": year, "semester": semester, "courses": courses}
        for (year, semester), courses in periods.items()
    ]
    return render(request, "trash.html", data)


@login_required
@require_POST
@handled
def trash_action(request):
    """Move, restore, permanently delete, or undo a course trash operation."""
    action = request.POST.get("action")
    offering = request.POST.get("offering_id")
    period = (
        (int(request.POST["year"]), int(request.POST["semester"])) if action == "semester" else None
    )
    expected = [int(pk) for pk in request.POST.getlist("course_ids")] if period else None
    TrashService().change(
        request.user.pk, action, int(offering) if offering else None, period, expected
    )
    messages.success(
        request, ui_text("تم حذف المقرر نهائياً." if action == "purge" else "تم الحفظ بنجاح")
    )
    return redirect("trash_bin")
