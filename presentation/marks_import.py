"""Upload, preview, and confirm marks on a single section page."""

from io import BytesIO

from django.contrib import messages
from openpyxl import Workbook

from django.contrib.auth.decorators import login_required
from django.core import signing
from .signed_previews import verified_preview
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from domain.objects import Role
from domain.rules import editable, require_role
from services.marks_import import FILE_LIMIT, HEADERS, MarksImportService
from services.reports import ReportService
from .forms import RosterForm
from .i18n import error_text, ui_text
from .http_errors import handled

SALT = "loms-marks-import"


@login_required
@require_http_methods(["GET", "POST"])
@handled
def marks_import(request: HttpRequest, offering_id: int, section_id: int) -> HttpResponse:
    """Use a signed, user-bound preview to confirm exactly what was reviewed."""
    uid = request.user.pk
    data = ReportService().section(uid, offering_id, section_id)
    require_role(data["actor"], Role.INSTRUCTOR)
    editable(data["snapshot"])
    group = data["group"]
    if request.method == "GET" and request.GET.get("template") == "xlsx":
        return template_response(group)
    form = RosterForm(request.POST or None, request.FILES or None)
    changes, token, error = None, "", ""
    scope = [uid, offering_id, section_id]
    service = MarksImportService()
    if request.method == "POST":
        try:
            if request.POST.get("action") == "confirm":
                return confirm_preview(request, scope)
            if form.is_valid():
                changes, token = preview_upload(request, form, scope)
        except signing.BadSignature:
            error = error_text("المعاينة منتهية أو غير صالحة. أعد رفع الملف")
        except ValueError as exc:
            error = error_text(exc)
    return render(
        request,
        "marks_import.html",
        {**data, "form": form, "changes": changes, "token": token, "import_error": error},
    )


def template_response(group) -> HttpResponse:
    """Return an editable marks workbook for this already-authorized section."""
    workbook = Workbook()
    sheet = template_marks(workbook, group)
    guide = template_questions(workbook, group)
    for tab in (sheet, guide):
        tab.freeze_panes = "A2"
        for col in "ABCDE"[: tab.max_column]:
            tab.column_dimensions[col].width = 23
    buffer = BytesIO()
    workbook.save(buffer)
    response = HttpResponse(
        buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = 'attachment; filename="loms-marks-template.xlsx"'
    return response


def confirm_preview(request: HttpRequest, scope: list) -> HttpResponse:
    """Verify preview ownership and expiry, then reauthorize through the service."""
    uid, offering_id, section_id = scope
    service = MarksImportService()
    payload = verified_preview(request.POST.get("preview", ""), scope, SALT)
    service.confirm(uid, offering_id, section_id, payload["changes"])
    messages.success(request, ui_text("تم الحفظ بنجاح"))
    return redirect("section", offering_id=offering_id, section_id=section_id)


def preview_upload(request: HttpRequest, form: RosterForm, scope: list) -> tuple:
    """Adapt an ordinary or faculty upload into the existing preview pipeline."""
    uid, offering_id, section_id = scope
    service = MarksImportService()
    token = ""
    upload = form.cleaned_data["file"]
    content = upload.read(FILE_LIMIT + 1)
    tab = request.POST.get("faculty_tab", "").strip()
    if tab:
        changes = service.preview_faculty(
            uid,
            offering_id,
            section_id,
            content,
            tab,
            request.POST.get("student_numbers", ""),
        )
    else:
        changes = service.preview(uid, offering_id, section_id, upload.name, content)
    token = (
        signing.dumps({"scope": scope, "changes": changes}, salt=SALT, compress=True)
        if changes
        else ""
    )
    return changes, token


def template_marks(workbook: Workbook, group):
    """Keep student identifiers as text and leave manual entry cells blank."""
    sheet = workbook.active
    sheet.title = "Marks"
    sheet.append(HEADERS)
    for student in group.learners:
        template_student_marks(sheet, student, group.items)
    return sheet


def template_questions(workbook: Workbook, group):
    """List question identifiers, maxima and marking types alongside the input sheet."""
    guide = workbook.create_sheet("Questions")
    guide.append(("question_id", "assessment_id", "question_number", "maximum", "type"))
    for item in group.items:
        guide.append(
            (
                item.id,
                item.assessment_id,
                item.number,
                item.max_mark,
                "MCQ" if item.answer_key else "Manual",
            )
        )
        guide.cell(guide.max_row, 3).data_type = "s"
    return guide


def template_student_marks(sheet, student, items: tuple) -> None:
    """Append editable blank cells while preserving textual IDs and explicit question identities."""
    for item in items:
        sheet.append((student.number, item.id, None))
        sheet.cell(sheet.max_row, 1).data_type = "s"
        sheet.cell(sheet.max_row, 3).number_format = "@"
