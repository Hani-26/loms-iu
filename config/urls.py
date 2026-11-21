"""Named presentation routes, without a bypassing Django admin write surface."""

from django.contrib.auth import views as auth
from django.db import connection
from django.http import HttpResponse
from django.urls import path
from django.urls import reverse_lazy
from django.views.i18n import set_language
from presentation import views
from presentation.blackboard import blackboard_import
from presentation.assignments import assignments
from presentation.accounts import manage_accounts, edit_account
from presentation import diagrams
from presentation.marks_import import marks_import
from presentation.roster_import import roster_import


def healthcheck(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        return HttpResponse("unavailable", status=503)
    return HttpResponse("ok")


urlpatterns = [
    path(
        "courses/<int:offering_id>/sections/<int:section_id>/students/<int:enrollment_id>/status/",
        views.student_status,
        name="student_status",
    ),
    path(
        "courses/<int:offering_id>/sections/<int:section_id>/students/add/",
        views.student_add,
        name="student_add",
    ),
    path("courses/<int:offering_id>/changes/", views.report_changes, name="report_changes"),
    path(
        "courses/<int:offering_id>/sections/<int:section_id>/blackboard-import/",
        blackboard_import,
        name="blackboard_import",
    ),
    path(
        "courses/<int:offering_id>/submission-review/",
        views.submission_review,
        name="submission_review",
    ),
    path("courses/<int:offering_id>/assignments/", assignments, name="assignments"),
    path("accounts/manage/<int:user_id>/", edit_account, name="edit_account"),
    path("accounts/manage/", manage_accounts, name="manage_accounts"),
    path("healthz/", healthcheck, name="healthcheck"),
    path("professor/diagrams/", diagrams.workspace, name="diagrams"),
    path("professor/diagrams/<str:key>/<str:extension>/", diagrams.asset, name="diagram_asset"),
    path("language/", set_language, name="set_language"),
    path(
        "accounts/password/change/",
        auth.PasswordChangeView.as_view(
            template_name="registration/password_change.html",
            success_url=reverse_lazy("password_change_done"),
        ),
        name="password_change",
    ),
    path(
        "accounts/password/done/",
        auth.PasswordChangeDoneView.as_view(template_name="registration/password_done.html"),
        name="password_change_done",
    ),
    path("subjects/new/", views.subject_new, name="subject_new"),
    path(
        "accounts/login/",
        auth.LoginView.as_view(template_name="registration/login.html"),
        name="login",
    ),
    path("accounts/logout/", auth.LogoutView.as_view(), name="logout"),
    path("review-queue/", views.review_queue, name="review_queue"),
    path("program-map/", views.program_map, name="program_map"),
    path("", views.index, name="index"),
    path("courses/<int:offering_id>/", views.course, name="course"),
    path(
        "courses/<int:offering_id>/outcomes/<int:outcome_id>/calculation/",
        views.outcome_explanation,
        name="outcome_explanation",
    ),
    path(
        "courses/<int:offering_id>/outcomes/<int:outcome_id>/improvement/",
        views.improvement,
        name="improvement",
    ),
    path("courses/<int:offering_id>/outcomes/new/", views.outcome, name="outcome_new"),
    path("courses/<int:offering_id>/outcomes/<int:outcome_id>/", views.outcome, name="outcome"),
    path("courses/<int:offering_id>/reuse-setup/", views.setup_reuse, name="setup_reuse"),
    path("courses/<int:offering_id>/narratives/", views.narratives, name="narratives"),
    path("courses/<int:offering_id>/workflow/<str:action>/", views.workflow, name="workflow"),
    path("trash/", views.trash_bin, name="trash_bin"),
    path("trash/action/", views.trash_action, name="trash_action"),
    path("courses/<int:offering_id>/preview/", views.report_preview, name="report_preview"),
    path(
        "courses/<int:offering_id>/preview/pdf/",
        views.report_preview_pdf,
        name="report_preview_pdf",
    ),
    path("courses/<int:offering_id>/export/<str:format>/", views.export, name="export"),
    path("courses/<int:offering_id>/sections/<int:section_id>/", views.section, name="section"),
    path(
        "courses/<int:offering_id>/sections/<int:section_id>/questions/new/",
        views.question,
        name="question_new",
    ),
    path(
        "courses/<int:offering_id>/sections/<int:section_id>/questions/<int:question_id>/",
        views.question,
        name="question",
    ),
    path(
        "courses/<int:offering_id>/sections/<int:section_id>/marks-import/",
        marks_import,
        name="marks_import",
    ),
    path(
        "courses/<int:offering_id>/sections/<int:section_id>/roster-import/",
        roster_import,
        name="roster_import",
    ),
    path(
        "courses/<int:offering_id>/sections/<int:section_id>/<str:action>/",
        views.section_action,
        name="section_action",
    ),
]
