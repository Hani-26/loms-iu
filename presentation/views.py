"""Thin HTTP adapters: services own all permissions, calculations, and mutations."""

from dataclasses import asdict
from decimal import Decimal, InvalidOperation
from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django.views.decorators.clickjacking import xframe_options_sameorigin
from domain.objects import RosterRow, MarkSpec, Objective, QuestionSpec, Role
from domain.revisions import StaleEdit, content_revision
from domain.rules import require_role
from services.course import CourseService
from services.trash import TrashService
from domain.objects import Role
from services.exporting import ExportBusy, ExportService, ReportConversionError
from services.reports import ReportService
from services.pilot import PilotService
from services.improvement import ImprovementService
from services.outcome_explanation import OutcomeExplanationService
from services.roster import ImportService
from services.teaching import TeachingService
from services.setup_reuse import SetupReuseService
from services.workflow import WorkflowService
from .forms import (
    StudentStatusForm,
    StudentForm,
    AssessmentForm,
    NarrativeForm,
    OutcomeForm,
    QuestionForm,
    ReopenForm,
    RosterForm,
)
from .forms import ImprovementForm, SubjectForm, SectionFormSet
from .i18n import ui_text, error_text
from .submission_links import issue_links
from services.subjects import SubjectService


def handled(view: object) -> object:
    """Render actionable Arabic errors without leaking tracebacks or private data."""

    @wraps(view)
    def wrapped(request: HttpRequest, *args: object, **kwargs: object) -> HttpResponse:
        try:
            response = view(request, *args, **kwargs)
        except PermissionError as exc:
            response = render(request, "error.html", {"error": error_text(exc)}, status=403)
        except StaleEdit:
            response = editor_conflict(request, kwargs.get("offering_id"), kwargs.get("outcome_id"))
        except ExportBusy as exc:
            response = render(request, "error.html", {"error": error_text(exc)}, status=429)
            response["Retry-After"] = "3"
        except ReportConversionError as exc:
            response = render(request, "error.html", {"error": error_text(exc)}, status=503)
        except (ValueError, InvalidOperation, KeyError) as exc:
            response = render(request, "error.html", {"error": error_text(exc)}, status=400)
        response["Cache-Control"] = "no-store, private"
        return response

    return wrapped


@login_required
@handled
def index(request: HttpRequest) -> HttpResponse:
    """FR1-4 authorized course list."""
    service = ReportService()
    actor = service.actor(request.user.pk)
    role = actor.role
    filters = {key: request.GET.get(key, "").strip() for key in ("q", "hijri_year", "semester")}
    offerings = service.offerings(request.user.pk, filters)
    dashboard = service.dashboard(request.user.pk) if actor.has_role("instructor") else {}
    if dashboard and any(filters.values()):
        allowed = {row["id"] for row in offerings}
        dashboard["dashboard_sections"] = [
            row for row in dashboard["dashboard_sections"] if row["offering_id"] in allowed
        ]
        dashboard["dashboard_students"] = sum(
            row["students"] for row in dashboard["dashboard_sections"]
        )
        dashboard["dashboard_missing"] = sum(
            row["missing_marks"] for row in dashboard["dashboard_sections"]
        )
    return render(
        request,
        "index.html",
        {
            "is_reviewer": actor.role == Role.REVIEWER,
            "can_manage_accounts": actor.has_role("administrator"),
            "is_instructor": role == "instructor",
            "has_instructor_dashboard": actor.has_role("instructor"),
            "offerings": offerings,
            "filters": filters,
            **dashboard,
            "can_create_subject": role in ("administrator", "coordinator"),
            "can_review": role == "department_head",
            "can_map": role in ("department_head", "quality_reviewer", "administrator"),
        },
    )


@login_required
@handled
def course(request: HttpRequest, offering_id: int) -> HttpResponse:
    """FR16 progress, results, narratives, and state actions on one course page."""
    data = ReportService().report(request.user.pk, offering_id)
    data["issue_links"] = issue_links(data)
    data["reopen_form"] = ReopenForm()
    snapshot = data["snapshot"]
    data["can_reuse_setup"] = (
        data["actor"].role in {"coordinator", "administrator"}
        and snapshot.state == "draft"
        and not snapshot.objectives
        and not any(group.assessments for group in snapshot.groups)
    )
    return render(request, "course.html", data)


@login_required
@handled
def outcome_explanation(request: HttpRequest, offering_id: int, outcome_id: int) -> HttpResponse:
    """Show the evidence behind one result without editing course data."""
    data = OutcomeExplanationService().explain(request.user.pk, offering_id, outcome_id)
    return render(request, "outcome_explanation.html", data)


@login_required
@handled
def outcome(request: HttpRequest, offering_id: int, outcome_id: int = 0) -> HttpResponse:
    """FR7 shared outcome editor, guarded by service on every save."""
    data = ReportService().report(request.user.pk, offering_id)
    initial = next((asdict(o) for o in data["snapshot"].objectives if o.id == outcome_id), {})
    if outcome_id and not initial:
        raise ValueError("المخرج غير موجود في المقرر")
    post = request.POST.copy() if request.method == "POST" else None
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
    form = OutcomeForm(post, initial=initial, domains=data["domains"])
    if request.method == "POST" and post.get("action") != "add_domain" and form.is_valid():
        values = dict(form.cleaned_data)
        values["id"] = outcome_id
        CourseService().save_outcome(
            request.user.pk,
            offering_id,
            Objective(**values),
            expected_revision=request.POST.get("revision", "") if outcome_id else None,
        )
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
    initial = next((asdict(q) for q in data["group"].items if q.id == question_id), {})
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
    uid = request.user.pk
    if action == "assessment":
        form = AssessmentForm(request.POST)
        if not form.is_valid():
            raise ValueError(form.errors.as_text())
        TeachingService().add_assessment(uid, offering_id, section_id, form.cleaned_data["kind"])
    elif action == "import":
        form = RosterForm(request.POST, request.FILES)
        if not form.is_valid():
            raise ValueError(form.errors.as_text())
        upload = form.cleaned_data["file"]
        ImportService().import_file(
            uid, offering_id, section_id, upload.name, upload.read(8 * 1024 * 1024 + 1)
        )
    elif action == "marks":
        marks = []
        for key, value in request.POST.items():
            if key.startswith("mark_") and value.strip():
                _, enrollment_id, question_id = key.split("_")
                marks.append(MarkSpec(int(enrollment_id), int(question_id), Decimal(value)))
            elif key.startswith("response_"):
                _, enrollment_id, question_id = key.split("_")
                # Blank means unanswered; explicit zero is saved for MCQ.
                marks.append(MarkSpec(int(enrollment_id), int(question_id), response=value))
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
    elif action == "grades":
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
    elif action == "submit":
        WorkflowService().submit_section(uid, offering_id, section_id)
    else:
        raise ValueError("عملية غير معروفة")
    messages.success(request, ui_text("تم الحفظ بنجاح"))
    return redirect("section", offering_id=offering_id, section_id=section_id)


@login_required
@require_POST
@handled
def workflow(request: HttpRequest, offering_id: int, action: str) -> HttpResponse:
    """FR21-23 state transitions are POST-only and CSRF protected."""
    service = WorkflowService()
    if action == "submit":
        service.submit_course(request.user.pk, offering_id)
    elif action == "approve":
        service.approve(request.user.pk, offering_id)
    elif action == "reopen":
        form = ReopenForm(request.POST)
        if not form.is_valid():
            raise ValueError(form.errors.as_text())
        service.reopen(request.user.pk, offering_id, form.cleaned_data["reason"])
    else:
        raise ValueError("عملية غير معروفة")
    return redirect("course", offering_id=offering_id)


@login_required
@handled
def export(request: HttpRequest, offering_id: int, format: str) -> HttpResponse:
    """Authorized Arabic Word/PDF attachment."""
    content = ExportService().export(request.user.pk, offering_id, format)
    content_type = {
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }[format]
    response = HttpResponse(content, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="loms-{offering_id}.{format}"'
    return response


@login_required
@handled
def subject_new(request: HttpRequest) -> HttpResponse:
    """Create a subject and assigned sections in one validated transaction."""
    service = SubjectService()
    choices = service.choices(request.user.pk)
    form = SubjectForm(request.POST or None, coordinators=choices["coordinators"])
    sections = SectionFormSet(
        request.POST or None, prefix="sections", form_kwargs={"instructors": choices["instructors"]}
    )
    if request.method == "POST" and form.is_valid() and sections.is_valid():
        key = service.create(
            request.user.pk,
            form.cleaned_data,
            [
                f.cleaned_data
                for f in sections
                if f.cleaned_data and not f.cleaned_data.get("DELETE")
            ],
        )
        return redirect("course", offering_id=key)
    return render(request, "subject_new.html", {"form": form, "sections": sections})


@login_required
@handled
def setup_reuse(request: HttpRequest, offering_id: int) -> HttpResponse:
    """Preview and confirm reuse of an approved course setup."""
    service = SetupReuseService()
    if request.method == "POST":
        service.copy(request.user.pk, offering_id, int(request.POST.get("source", "0")))
        messages.success(request, ui_text("تم الحفظ بنجاح"))
        return redirect("course", offering_id=offering_id)
    preview = service.preview(request.user.pk, offering_id)
    return render(request, "setup_reuse.html", {"offering_id": offering_id, "preview": preview})


@login_required
@handled
def review_queue(request: HttpRequest) -> HttpResponse:
    """Show authorized department-head report work."""
    rows = PilotService().review_queue(request.user.pk)
    state = request.GET.get("state", "")
    if state in {"draft", "section_submitted", "course_submitted", "approved"}:
        rows = [row for row in rows if row["report__state"] == state]
    return render(request, "review_queue.html", {"offerings": rows, "state_filter": state})


@login_required
@handled
def program_map(request: HttpRequest) -> HttpResponse:
    """Show approved outcome coverage."""
    return render(
        request, "program_map.html", {"groups": PilotService().program_map(request.user.pk)}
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


@login_required
@handled
def report_preview(request, offering_id):
    """Open the report in the browser before download."""
    data = ReportService().report(request.user.pk, offering_id)
    require_role(data["actor"], Role.COORDINATOR, Role.HEAD, Role.REVIEWER, Role.ADMINISTRATOR)
    return render(request, "report_preview.html", {"offering_id": offering_id})


@login_required
@xframe_options_sameorigin
@handled
def report_preview_pdf(request, offering_id):
    """Serve the same PDF as the download using inline disposition."""
    content = ExportService().export(request.user.pk, offering_id, "pdf")
    response = HttpResponse(content, content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="loms-{offering_id}.pdf"'
    return response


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


@login_required
@handled
def submission_review(request, offering_id):
    """Review calculated completion and overrides before course submission."""
    data = ReportService().report(request.user.pk, offering_id)
    require_role(data["actor"], Role.COORDINATOR)
    data["issue_links"] = issue_links(data)
    data["summary_sections"] = [
        {
            "group": group,
            "students": len(group.learners),
            "overrides": sum(learner.grade_override for learner in group.learners),
        }
        for group in data["snapshot"].groups
    ]
    return render(request, "submission_review.html", data)


@login_required
@handled
def report_changes(request, offering_id):
    """Read the latest reopening reason and subsequent audited changes."""
    return render(
        request,
        "report_changes.html",
        ReportService().changes_since_reopen(request.user.pk, offering_id),
    )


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
    student = next((row for row in data["group"].learners if row.id == enrollment_id), None)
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
