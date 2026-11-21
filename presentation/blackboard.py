"""Upload, explicitly map columns, review and confirm Blackboard exports."""

from uuid import uuid4
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
from .signed_previews import verified_preview
from django.core.cache import cache
from django.shortcuts import render, redirect
from domain.objects import Role
from domain.rules import editable, require_role
from services.blackboard import BlackboardImportService, read_export
from services.marks_import import FILE_LIMIT
from services.reports import ReportService
from .i18n import ui_text
from .http_errors import handled

SALT = "blackboard-column-import"


def source_rows(request, scope: list, action: str) -> tuple:
    """Read an upload or reload its scoped, expiring source without writing marks."""
    if action == "upload":
        return uploaded_source(request, scope)
    return cached_source(request, scope)


def column_form(rows: list[list[str]], group, post) -> forms.Form:
    """Build the existing student-column and manual-question mapping fields."""
    columns = [(str(index), f"{index + 1} · {label}") for index, label in enumerate(rows[0])]
    mapping_form = forms.Form(post)
    mapping_form.fields["student_column"] = forms.TypedChoiceField(
        label=ui_text("عمود رقم الطالب"), choices=columns, coerce=int
    )
    targets = [("", ui_text("تجاهل العمود")), ("grade", ui_text("التقدير النهائي"))]
    targets += [
        (
            str(question.id),
            f"{question.assessment_id} · {question.number} / {question.max_mark}",
        )
        for question in group.items
        if not question.answer_key
    ]
    for index, label in enumerate(rows[0]):
        mapping_form.fields[f"column_{index}"] = forms.ChoiceField(
            label=label, choices=targets, required=False
        )
    for field in mapping_form.fields.values():
        field.widget.attrs["class"] = "form-select"
    return mapping_form


@login_required
@handled
def blackboard_import(request, offering_id, section_id):
    """Confirm only a user-bound preview and expire temporary source rows."""
    scope = [request.user.pk, offering_id, section_id]
    data = ReportService().section(*scope)
    require_role(data["actor"], Role.INSTRUCTOR)
    editable(data["snapshot"])
    service = BlackboardImportService()
    error, source_token, preview_token = "", "", ""
    mapping_form, sample, preview = None, None, None
    if request.method == "POST":
        try:
            action = request.POST.get("action", "upload")
            if action == "confirm":
                return confirm_mapping(request, scope)
            rows, key, source_token = source_rows(request, scope, action)
            mapping_form = column_form(
                rows, data["group"], request.POST if action == "map" else None
            )
            sample = {"headers": rows[0], "rows": rows[1:4]}
            if action == "map" and mapping_form.is_valid():
                preview, preview_token = preview_mapping((rows, key), mapping_form, scope)
        except signing.BadSignature:
            error = ui_text("المعاينة منتهية أو غير صالحة. أعد رفع الملف")
        except ValueError as exc:
            error = str(exc)
    return render(
        request,
        "blackboard_import.html",
        {
            **data,
            "import_error": error,
            "source_token": source_token,
            "mapping_form": mapping_form,
            "sample": sample,
            "preview": preview,
            "preview_token": preview_token,
        },
    )


def confirm_mapping(request, scope: list):
    """Commit a signed preview for its original user, offering and section."""
    uid, offering_id, section_id = scope
    service = BlackboardImportService()
    payload = verified_preview(request.POST.get("preview", ""), scope, SALT)
    service.confirm_columns(*scope, payload["preview"])
    cache.delete(payload["key"])
    messages.success(request, ui_text("تم الحفظ بنجاح"))
    return redirect("section", offering_id=offering_id, section_id=section_id)


def preview_mapping(source: tuple, mapping_form: forms.Form, scope: list) -> tuple:
    """Build a signable preview only when mapped marks or grades actually change."""
    rows, key = source
    service = BlackboardImportService()
    preview_token = ""
    values = mapping_form.cleaned_data
    preview = service.preview_columns(
        *scope,
        rows,
        values["student_column"],
        {index: values[f"column_{index}"] for index in range(len(rows[0]))},
    )
    if preview["marks"] or preview["grades"]:
        preview_token = signing.dumps(
            {"scope": scope, "preview": preview, "key": key}, salt=SALT, compress=True
        )
    return preview, preview_token


def uploaded_source(request, scope: list) -> tuple:
    """Store bounded source rows temporarily and sign their original ownership scope."""
    upload = request.FILES.get("file")
    if not upload:
        raise ValueError("اختر ملف درجات Blackboard.")
    rows = read_export(upload.name, upload.read(FILE_LIMIT + 1))
    key = "blackboard-source:" + uuid4().hex
    cache.set(key, rows, timeout=1800)
    source_token = signing.dumps({"scope": scope, "key": key}, salt=SALT)
    return rows, key, source_token


def cached_source(request, scope: list) -> tuple:
    """Retrieve the same reviewed source only while both token and cache remain valid."""
    source_token = request.POST.get("source", "")
    payload = verified_preview(source_token, scope, SALT)
    key = payload["key"]
    rows = cache.get(key)
    if rows is None:
        raise ValueError("انتهت صلاحية الملف. أعد رفعه.")
    return rows, key, source_token
