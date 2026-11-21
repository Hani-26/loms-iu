"""Upload, preview, and confirm marks on a single section page."""

from io import BytesIO

from django.contrib import messages
from openpyxl import Workbook

from django.contrib.auth.decorators import login_required
from django.core import signing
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
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Marks"
        sheet.append(HEADERS)
        for student in group.learners:
            for item in group.items:
                sheet.append((student.number, item.id, None))
                sheet.cell(sheet.max_row, 1).data_type = "s"
                sheet.cell(sheet.max_row, 3).number_format = "@"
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
    form = RosterForm(request.POST or None, request.FILES or None)
    changes, token, error = None, "", ""
    scope = [uid, offering_id, section_id]
    service = MarksImportService()
    if request.method == "POST":
        try:
            if request.POST.get("action") == "confirm":
                payload = signing.loads(request.POST.get("preview", ""), salt=SALT, max_age=1800)
                if payload["scope"] != scope:
                    raise signing.BadSignature()
                service.confirm(uid, offering_id, section_id, payload["changes"])
                messages.success(request, ui_text("تم الحفظ بنجاح"))
                return redirect("section", offering_id=offering_id, section_id=section_id)
            if form.is_valid():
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
                if changes:
                    token = signing.dumps(
                        {"scope": scope, "changes": changes}, salt=SALT, compress=True
                    )
        except signing.BadSignature:
            error = error_text("المعاينة منتهية أو غير صالحة. أعد رفع الملف")
        except ValueError as exc:
            error = error_text(exc)
    return render(
        request,
        "marks_import.html",
        {**data, "form": form, "changes": changes, "token": token, "import_error": error},
    )
