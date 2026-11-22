"""Assigned section assessment, marking and roster adapters."""

from dataclasses import asdict
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from domain.objects import RosterRow, MarkSpec, QuestionSpec, Role
from domain.revisions import StaleEdit
from domain.rules import require_role
from domain.objects import Role
from services.reports import ReportService
from services.roster import ImportService
from services.teaching import TeachingService
from services.workflow import WorkflowService
from .forms import StudentStatusForm, StudentForm, AssessmentForm, QuestionForm, RosterForm
from .i18n import ui_text, error_text
from .submission_links import issue_links
from .http_errors import handled
from .conflicts import section_conflict


@login_required
@handled
def section(request: HttpRequest, offering_id: int, section_id: int) -> HttpResponse:
    """Assigned section's roster, marks, assessments, and grade entry."""
    data = ReportService().section(request.user.pk, offering_id, section_id)
    data["issue_links"] = issue_links(data)
    data.update(
        student_form=StudentForm(),
        assessment_form=AssessmentForm(),
        roster_form=RosterForm(),
        grade_choices=("A+", "A", "B+", "B", "C+", "C", "D+", "D", "F"),
    )
    return render(request, "section.html", data)


@login_required
@handled
def question(
    request: HttpRequest, offering_id: int, section_id: int, question_id: int = 0
) -> HttpResponse:
    """FR11-12 create or replace links with a single atomic form."""
    data = ReportService().section(request.user.pk, offering_id, section_id)
    item = data["group"].question(question_id)
    initial = asdict(item) if item is not None else {}
    if question_id and not initial:
        raise ValueError("السؤال لا ينتمي إلى الشعبة")
    form = QuestionForm(
        request.POST or None,
        initial=initial,
        assessments=data["group"].assessments,
        outcomes=data["snapshot"].objectives,
    )
    if request.method == "POST" and form.is_valid():
        values = dict(form.cleaned_data)
        values["id"] = question_id or None
        values["outcome_ids"] = tuple(values["outcome_ids"])
        TeachingService().save_question(
            request.user.pk, offering_id, section_id, QuestionSpec(**values)
        )
        return redirect("section", offering_id=offering_id, section_id=section_id)
    return render(request, "form.html", {**data, "form": form, "title": "السؤال وروابط المخرجات"})


@login_required
@require_POST
@handled
def section_action(
    request: HttpRequest, offering_id: int, section_id: int, action: str
) -> HttpResponse:
    """Adapt POST commands; direct or forged requests still pass service authorization."""
    command = SECTION_COMMANDS.get(action)
    if command is None:
        raise ValueError("عملية غير معروفة")
    response = command(request, offering_id, section_id)
    if response is not None:
        return response
    messages.success(request, ui_text("تم الحفظ بنجاح"))
    return redirect("section", offering_id=offering_id, section_id=section_id)


@login_required
@require_POST
@handled
def student_add(request: HttpRequest, offering_id: int, section_id: int) -> HttpResponse:
    """Manually enroll a student through the same transactional roster rules."""
    data = ReportService().section(request.user.pk, offering_id, section_id)
    require_role(data["actor"], Role.INSTRUCTOR, Role.ADMINISTRATOR)
    from domain.rules import editable

    editable(data["snapshot"])
    form = StudentForm(request.POST)
    if form.is_valid():
        try:
            ImportService().add_student(
                request.user.pk, offering_id, section_id, RosterRow(**form.cleaned_data)
            )
        except ValueError as exc:
            form.add_error(None, error_text(exc))
        else:
            messages.success(request, ui_text("تمت إضافة الطالب إلى الشعبة."))
            return redirect("section", offering_id=offering_id, section_id=section_id)
    data["issue_links"] = issue_links(data)
    data.update(
        student_form=form,
        assessment_form=AssessmentForm(),
        roster_form=RosterForm(),
        grade_choices=("A+", "A", "B+", "B", "C+", "C", "D+", "D", "F"),
    )
    return render(request, "section.html", data, status=400)


@login_required
@handled
def student_status(
    request: HttpRequest, offering_id: int, section_id: int, enrollment_id: int
) -> HttpResponse:
    """Review a student's current status and save through the roster service."""
    data = ReportService().section(request.user.pk, offering_id, section_id)
    require_role(data["actor"], Role.INSTRUCTOR, Role.ADMINISTRATOR)
    from domain.rules import editable

    editable(data["snapshot"])
    student = data["group"].learner(enrollment_id)
    if student is None:
        raise ValueError("الطالب لا ينتمي إلى هذه الشعبة.")
    form = StudentStatusForm(
        request.POST or None,
        initial={"status": student.status, "revision": data["section_revision"]},
    )
    status_code = 200
    if request.method == "POST" and form.is_valid():
        try:
            ImportService().change_status(
                request.user.pk,
                offering_id,
                section_id,
                enrollment_id,
                status=form.cleaned_data["status"],
                expected_revision=form.cleaned_data["revision"],
            )
        except StaleEdit:
            form.add_error(
                None, ui_text("تغيرت بيانات الشعبة. أعد فتح صفحة الحالة وراجع البيانات قبل الحفظ.")
            )
            status_code = 409
        else:
            messages.success(request, ui_text("تم تحديث حالة الطالب وحفظ سجل التغيير."))
            return redirect("section", offering_id=offering_id, section_id=section_id)
    return render(
        request,
        "student_status.html",
        {**data, "student": student, "form": form},
        status=status_code,
    )


def command_assessment(request: HttpRequest, offering_id: int, section_id: int):
    """Adapt the assessment command; the application service enforces scope and locks."""
    uid = request.user.pk
    form = AssessmentForm(request.POST)
    if not form.is_valid():
        raise ValueError(form.errors.as_text())
    TeachingService().add_assessment(uid, offering_id, section_id, form.cleaned_data["kind"])


def command_import(request: HttpRequest, offering_id: int, section_id: int):
    """Adapt the import command; the application service enforces scope and locks."""
    uid = request.user.pk
    form = RosterForm(request.POST, request.FILES)
    if not form.is_valid():
        raise ValueError(form.errors.as_text())
    upload = form.cleaned_data["file"]
    ImportService().import_file(
        uid, offering_id, section_id, upload.name, upload.read(8 * 1024 * 1024 + 1)
    )


def command_marks(request: HttpRequest, offering_id: int, section_id: int):
    """Adapt the marks command; the application service enforces scope and locks."""
    uid = request.user.pk
    marks = parsed_marks(request.POST)
    try:
        TeachingService().save_marks(
            uid,
            offering_id,
            section_id,
            tuple(marks),
            expected_revision=request.POST.get("revision", ""),
        )
    except StaleEdit:
        return section_conflict(request, offering_id, section_id)


def command_grades(request: HttpRequest, offering_id: int, section_id: int):
    """Adapt the grades command; the application service enforces scope and locks."""
    uid = request.user.pk
    grades = {
        int(key.removeprefix("grade_")): value
        for key, value in request.POST.items()
        if key.startswith("grade_")
    }
    try:
        TeachingService().save_grades(
            uid,
            offering_id,
            section_id,
            grades,
            expected_revision=request.POST.get("revision", ""),
        )
    except StaleEdit:
        return section_conflict(request, offering_id, section_id)


def command_submit(request: HttpRequest, offering_id: int, section_id: int):
    """Adapt the submit command; the application service enforces scope and locks."""
    uid = request.user.pk
    WorkflowService().submit_section(uid, offering_id, section_id)


SECTION_COMMANDS = {
    "assessment": command_assessment,
    "import": command_import,
    "marks": command_marks,
    "grades": command_grades,
    "submit": command_submit,
}


def parsed_marks(post) -> list[MarkSpec]:
    """Preserve blank manual marks and explicit unanswered MCQ responses."""
    marks = []
    for key, value in post.items():
        if key.startswith("mark_") and value.strip():
            _, enrollment_id, question_id = key.split("_")
            marks.append(MarkSpec(int(enrollment_id), int(question_id), Decimal(value)))
        elif key.startswith("response_"):
            _, enrollment_id, question_id = key.split("_")
            # Blank means unanswered; explicit zero is saved for MCQ.
            marks.append(MarkSpec(int(enrollment_id), int(question_id), response=value))
        elif key.startswith("estimated_response_") and value.strip():
            _, _, enrollment_id, question_id = key.split("_")
            marks.append(MarkSpec(int(enrollment_id), int(question_id), response=value))
    return marks
