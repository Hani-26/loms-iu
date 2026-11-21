"""Reviewable, signed and expiring roster uploads."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from services.roster import ImportService
from services.reports import ReportService
from domain.rules import editable, require_role
from domain.objects import Role
from .forms import RosterForm
from .i18n import ui_text, error_text
from .http_errors import handled


@login_required
@require_http_methods(["GET", "POST"])
@handled
def roster_import(request, offering_id: int, section_id: int):
    """Bind confirmation to user, section and a thirty-minute preview."""
    uid = request.user.pk
    data = ReportService().section(uid, offering_id, section_id)
    require_role(data["actor"], Role.INSTRUCTOR)
    editable(data["snapshot"])
    form = RosterForm(request.POST or None, request.FILES or None)
    scope = [uid, offering_id, section_id]
    token, error, changes = "", "", None
    service = ImportService()
    if request.method == "POST":
        try:
            if request.POST.get("action") == "confirm":
                payload = signing.loads(
                    request.POST.get("preview", ""), salt="loms-roster", max_age=1800
                )
                if payload["scope"] != scope:
                    raise signing.BadSignature()
                service.confirm(uid, offering_id, section_id, payload["preview"])
                messages.success(request, ui_text("تم الحفظ بنجاح"))
                return redirect("section", offering_id=offering_id, section_id=section_id)
            if form.is_valid():
                upload = form.cleaned_data["file"]
                preview = service.preview(
                    uid, offering_id, section_id, upload.name, upload.read(8 * 1024 * 1024 + 1)
                )
                changes = preview["changes"]
                token = signing.dumps(
                    {"scope": scope, "preview": preview}, salt="loms-roster", compress=True
                )
        except signing.BadSignature:
            error = error_text("المعاينة منتهية أو غير صالحة. أعد رفع الملف")
        except ValueError as exc:
            error = error_text(exc)
    return render(
        request,
        "roster_import.html",
        {**data, "form": form, "changes": changes, "token": token, "import_error": error},
    )
