"""FR1-4 / NFR9 enforce scope in direct services as well as HTTP."""
from decimal import Decimal as D
import pytest
from django.contrib.auth import get_user_model
from domain.objects import MarkSpec
from services.reports import ReportService
from services.teaching import TeachingService
from services.workflow import WorkflowService
from services.exporting import ExportService
from services.provisioning import ProvisionService
from repository.models import UserRole
from tests.test_workflow import approve


def test_instructor_scoped_read_and_write(course):
    oid = course["offering"].id
    uid = course["users"]["instructor"].id
    data = ReportService().report(uid, oid)
    assert len(data["snapshot"].groups) == 1
    assert data["snapshot"].groups[0].learners[0].number == "S1"
    with pytest.raises((PermissionError, ValueError)):
        ReportService().section(uid, oid, course["sections"][1].id)
    with pytest.raises(PermissionError):
        TeachingService().save_grades(uid, oid, course["sections"][1].id, {})


@pytest.mark.parametrize("role", ["coordinator", "department_head", "quality_reviewer", "administrator"])
def test_whole_course_roles(course, role):
    if role == "quality_reviewer":
        approve(course)
    data = ReportService().report(course["users"][role].id, course["offering"].id)
    assert len(data["snapshot"].groups) == 2


@pytest.mark.parametrize("role", ["coordinator", "department_head", "quality_reviewer", "administrator"])
def test_only_assigned_instructor_can_mark(course, role):
    with pytest.raises(PermissionError):
        TeachingService().save_marks(course["users"][role].id, course["offering"].id, course["sections"][0].id, ())


def test_reviewer_read_only_approved(course):
    uid, oid = course["users"]["quality_reviewer"].id, course["offering"].id
    with pytest.raises(PermissionError):
        ReportService().report(uid, oid)
    approve(course)
    assert ReportService().report(uid, oid)["editable"] is False
    with pytest.raises(ValueError):
        WorkflowService().reopen(uid, oid, "unauthorized")


def test_forged_mark_ids_rejected(course):
    with pytest.raises(ValueError):
        TeachingService().save_marks(course["users"]["instructor"].id, course["offering"].id, course["sections"][0].id, (MarkSpec(course["enrollments"][1].id, course["questions"][0].id, D(1)),))


def test_inactive_and_roleless_denied(course):
    user = get_user_model().objects.create_user("roleless")
    with pytest.raises(PermissionError):
        ReportService().offerings(user.id)
    user = course["users"]["instructor"]
    user.is_active = False
    user.save()
    with pytest.raises(PermissionError):
        ReportService().offerings(user.id)


def test_login_required_and_private_cache(course, client):
    url = f"/courses/{course['offering'].id}/"
    response = client.get(url)
    assert response.status_code == 302 and "/accounts/login/" in response.url
    client.force_login(course["users"]["instructor"])
    response = client.get(url)
    assert response.status_code == 200 and b'dir="rtl"' in response.content
    assert "الطالب 2".encode() not in response.content
    assert "no-store" in response["Cache-Control"]
    assert client.get(f"{url}sections/{course['sections'][1].id}/").status_code in (400, 403)


def test_csrf_and_post_only(course):
    from django.test import Client
    client = Client(enforce_csrf_checks=True)
    client.force_login(course["users"]["coordinator"])
    url = f"/courses/{course['offering'].id}/workflow/submit/"
    assert client.get(url).status_code == 405
    assert client.post(url).status_code == 403


def test_instructor_export_blocked(course):
    with pytest.raises(PermissionError):
        ExportService().export(course["users"]["instructor"].id, course["offering"].id, "pdf")


def test_dual_role_respects_course_and_section_assignments(course, client):
    """One login can submit its section and coordinate its course without scope leaks."""
    password = "Strong!DualRole#1447"
    uid = ProvisionService().create_user(
        "dual_staff", ("instructor", "coordinator"), password, full_name="أحمد الحارثي"
    )
    assert set(UserRole.objects.filter(user_id=uid).values_list("role", flat=True)) == {
        "instructor", "coordinator"
    }
    user = get_user_model().objects.get(pk=uid)
    offering = course["offering"]
    own, other = course["sections"]
    own.instructor = user
    own.save(update_fields=["instructor"])
    reports = ReportService()
    assert client.login(username=user.username, password=password)
    assert client.get("/").context["dashboard_sections"][0]["id"] == own.id
    assert reports.offerings(uid)[0]["section_count"] == 1
    assert reports.report(uid, offering.id)["actor"].role == "instructor"
    with pytest.raises(PermissionError):
        WorkflowService().submit_course(uid, offering.id)
    offering.coordinator = user
    offering.save(update_fields=["coordinator"])
    assert reports.offerings(uid)[0]["section_count"] == 2
    assert reports.report(uid, offering.id)["actor"].role == "coordinator"
    url = f"/courses/{offering.id}/sections/"
    assert client.get(f"{url}{own.id}/").context["actor"].role == "instructor"
    assert client.get(f"{url}{other.id}/").context["actor"].role == "coordinator"
    with pytest.raises(PermissionError):
        TeachingService().save_grades(uid, offering.id, other.id, {})
    workflow = WorkflowService()
    workflow.submit_section(uid, offering.id, own.id)
    workflow.submit_section(course["users"]["other"].id, offering.id, other.id)
    workflow.submit_course(uid, offering.id)
    offering.report.refresh_from_db()
    assert offering.report.state == "course_submitted"
