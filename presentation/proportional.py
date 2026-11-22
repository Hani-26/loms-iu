"""Explicit preview/confirmation UI for one student's overall-score estimates."""

from decimal import Decimal
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from domain.objects import OverallScore, Role
from domain.rules import editable, require_role
from services.proportional import ProportionalService
from services.reports import ReportService
from .http_errors import handled
from .assessment_forms import ASSESSMENTS
from .i18n import ui_text, error_text
from .signed_previews import verified_preview

SALT = "loms-proportional-marks"


def score_form(post, group) -> forms.Form:
    """Use decimal inputs with an explicit all-assessments or single-assessment scope."""
    form = forms.Form(post)
    form.fields["earned"] = forms.DecimalField(
        label=ui_text("الدرجة الإجمالية للطالب"), min_value=0, max_digits=8, decimal_places=2
    )
    form.fields["maximum"] = forms.DecimalField(
        label=ui_text("من درجة قصوى"),
        initial=100,
        min_value=Decimal("0.01"),
        max_digits=8,
        decimal_places=2,
    )
    form.fields["assessment"] = forms.TypedChoiceField(
        label=ui_text("نطاق التوزيع"),
        choices=[("", ui_text("جميع أسئلة الشعبة"))]
        + [(str(a["id"]), f"{a['id']} · {ui_text(dict(ASSESSMENTS)[a['kind']])}") for a in group.assessments],
        coerce=int,
        empty_value=None,
        required=False,
    )
    for field in form.fields.values():
        field.widget.attrs["class"] = (
            "form-select" if isinstance(field, forms.ChoiceField) else "form-control"
        )
    return form


@login_required
@require_http_methods(["GET", "POST"])
@handled
def proportional_marks(request, offering_id: int, section_id: int, enrollment_id: int):
    """Bind a signed preview to its actor, offering, section and selected student."""
    scope = [request.user.pk, offering_id, section_id]
    data = ReportService().section(*scope)
    require_role(data["actor"], Role.INSTRUCTOR)
    editable(data["snapshot"])
    student = data["group"].learner(enrollment_id)
    if student is None:
        raise ValueError("الطالب لا ينتمي إلى هذه الشعبة.")
    form = score_form(request.POST if request.method == "POST" else None, data["group"])
    service = ProportionalService()
    preview, token, error = None, "", ""
    if request.method == "POST":
        try:
            if request.POST.get("action") == "confirm":
                return confirm_score(request, scope, enrollment_id, service)
            if form.is_valid():
                preview = service.preview(*scope, form_score(enrollment_id, form.cleaned_data))
                token = signing.dumps(
                    {"scope": scope + [enrollment_id], "preview": preview}, salt=SALT, compress=True
                )
        except signing.BadSignature:
            error = error_text("المعاينة منتهية أو غير صالحة. أعد رفع الملف")
        except ValueError as exc:
            error = error_text(exc)
    return render(
        request,
        "proportional_marks.html",
        {
            **data,
            "student": student,
            "form": form,
            "preview": preview,
            "token": token,
            "import_error": error,
        },
    )


def form_score(enrollment_id: int, values: dict) -> OverallScore:
    """Build one typed command from Django-validated score and assessment choices."""
    return OverallScore(enrollment_id, values["earned"], values["maximum"], values["assessment"])


def confirm_score(request, scope: list[int], enrollment_id: int, service: ProportionalService):
    """Confirm only the scoped thirty-minute token, then return to the section."""
    payload = verified_preview(request.POST.get("preview", ""), scope + [enrollment_id], SALT)
    service.confirm(*scope, payload["preview"])
    messages.success(request, ui_text("تم حفظ الدرجات التقديرية."))
    return redirect("section", offering_id=scope[1], section_id=scope[2])
