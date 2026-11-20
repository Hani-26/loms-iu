"""Acceptance tests for user-requested additions beyond SRS v1.0."""
from dataclasses import replace
from io import BytesIO
from zipfile import ZipFile
import pytest
from django.contrib.auth import authenticate
from django.test import Client
from repository import models as m
from services.course import CourseService
from services.subjects import SubjectService
from services.exporting import ExportService
from tests.test_workflow import approve


def test_language_toggle_persists_and_switches_direction(course, client):
    client.force_login(course["users"]["coordinator"])
    assert b'lang="ar" dir="rtl"' in client.get("/").content
    response = client.post("/language/", {"language": "en", "next": "/"}, follow=True)
    assert response.status_code == 200
    assert b'lang="en" dir="ltr"' in response.content
    assert b"Add subject" in response.content and b"Change password" in response.content
    assert "إضافة مادة".encode() not in response.content
    assert b"Subjects" in client.get("/").content
    assert b'lang="ar" dir="rtl"' in client.post("/language/", {"language": "ar", "next": "/"}, follow=True).content


def test_language_on_login_and_forms(course, client):
    client.post("/language/", {"language": "en"})
    assert b"Sign in" in client.get("/accounts/login/").content
    client.force_login(course["users"]["coordinator"])
    response = client.get(f"/courses/{course['offering'].id}/outcomes/new/")
    assert b"Outcome statement" in response.content and b"Add a new domain" in response.content
    assert b"Knowledge and understanding" in response.content


def test_password_change_validates_old_password_and_preserves_session(course, client):
    user = course["users"]["instructor"]
    client.force_login(user)
    url = "/accounts/password/change/"
    assert client.get(url).status_code == 200
    assert client.post(url, {"old_password": "wrong", "new_password1": "Secure!Changed#1447", "new_password2": "Secure!Changed#1447"}).status_code == 200
    user.refresh_from_db()
    assert user.check_password("Strong!Course#1447")
    assert client.post(url, {"old_password": "Strong!Course#1447", "new_password1": "123", "new_password2": "123"}).status_code == 200
    response = client.post(url, {"old_password": "Strong!Course#1447", "new_password1": "Secure!Changed#1447", "new_password2": "Secure!Changed#1447"}, follow=True)
    assert response.status_code == 200 and client.get("/").status_code == 200
    assert authenticate(username=user.username, password="Strong!Course#1447") is None
    assert authenticate(username=user.username, password="Secure!Changed#1447") == user


def test_password_change_requires_authentication_and_csrf(course):
    client = Client(enforce_csrf_checks=True)
    assert client.get("/accounts/password/change/").status_code == 302
    client.force_login(course["users"]["instructor"])
    assert client.post("/accounts/password/change/", {}).status_code == 403


def subject_payload(course):
    return {"course_code": "NEW-101", "hijri_year": 1448, "semester": 1, "coordinator": course["users"]["coordinator"].username}


def test_subject_creation_with_assignments(course, client):
    client.force_login(course["users"]["coordinator"])
    assert client.get("/subjects/new/").status_code == 200
    data = {**subject_payload(course), "sections-TOTAL_FORMS": 2, "sections-INITIAL_FORMS": 0, "sections-0-number": "1", "sections-0-instructor": "instructor", "sections-1-number": "2", "sections-1-instructor": "other"}
    assert client.post("/subjects/new/", data).status_code == 302
    offering = m.CourseOffering.objects.get(course_code="NEW-101")
    assert offering.sections.count() == 2 and offering.report.hijri_date == ""
    count = m.CourseOffering.objects.count()
    assert client.post("/subjects/new/", data).status_code == 400
    assert m.CourseOffering.objects.count() == count


def test_subject_form_skips_removed_row_and_validates_semester(course, client):
    client.force_login(course["users"]["coordinator"])
    url = "/subjects/new/"
    data = {**subject_payload(course), "semester": 4, "sections-TOTAL_FORMS": 2,
            "sections-INITIAL_FORMS": 0, "sections-0-number": "101",
            "sections-0-instructor": "instructor", "sections-1-DELETE": "on"}
    assert "semester" in client.post(url, data).context["form"].errors
    data.update(semester=3, hijri_date="1448-01-01")
    assert "hijri_date" not in client.get(url).context["form"].fields
    assert client.post(url, data).status_code == 302
    offering = m.CourseOffering.objects.get(course_code=data["course_code"])
    assert offering.semester == 3 and offering.report.hijri_date == ""
    assert list(offering.sections.values_list("number", flat=True)) == ["101"]


@pytest.mark.parametrize("role", ["instructor", "department_head", "quality_reviewer"])
def test_subject_service_permissions(course, role):
    with pytest.raises(PermissionError):
        SubjectService().create(course["users"][role].id, subject_payload(course), [{"number": "1", "instructor": "instructor"}])


def test_subject_assignments_validate_atomically(course):
    service = SubjectService()
    uid = course["users"]["administrator"].id
    count = m.CourseOffering.objects.count()
    for rows in ([], [{"number": "1", "instructor": "unknown"}], [{"number": "1", "instructor": "instructor"}] * 2):
        with pytest.raises(ValueError):
            service.create(uid, subject_payload(course), rows)
    assert m.CourseOffering.objects.count() == count


def test_add_domain_save_outcome_and_export(course):
    uid, oid = course["users"]["coordinator"].id, course["offering"].id
    service = CourseService()
    code = service.add_domain(uid, oid, {"name_ar": "التطبيق العملي", "name_en": "Practical application"})
    old = service.snapshot(oid).objectives[0]
    service.save_outcome(uid, oid, replace(old, domain=code))
    assert m.Outcome.objects.get(pk=old.id).domain == code
    data = ExportService().export(uid, oid, "docx")
    with ZipFile(BytesIO(data)) as archive:
        assert "التطبيق العملي" in archive.read("word/document.xml").decode()
    assert len(service.repository.outcomes.domains()) == 4


def test_domain_creation_form_preserves_outcome_draft(course, client):
    client.force_login(course["users"]["coordinator"])
    client.post("/language/", {"language": "en"})
    url = f"/courses/{course['offering'].id}/outcomes/new/"
    data = {"action": "add_domain", "code": "9.1", "statement": "Draft statement", "domain": "skills", "program_code": "P9", "target": "80", "name_ar": "مجال جديد", "name_en": "New domain"}
    response = client.post(url, data)
    assert response.status_code == 200 and b"Draft statement" in response.content
    category = m.OutcomeCategory.objects.get(name_en="New domain")
    assert f'value="{category.code}" selected'.encode() in response.content
    assert not m.Outcome.objects.filter(code="9.1").exists()
    data.pop("action")
    data["domain"] = category.code
    assert client.post(url, data).status_code == 302
    assert m.Outcome.objects.get(code="9.1").domain == category.code


def test_domain_duplicate_permissions_and_lock(course):
    service = CourseService()
    oid, uid = course["offering"].id, course["users"]["coordinator"].id
    with pytest.raises(ValueError):
        service.add_domain(uid, oid, {"name_ar": "المهارات", "name_en": "Other"})
    with pytest.raises(PermissionError):
        service.add_domain(course["users"]["instructor"].id, oid, {"name_ar": "آخر", "name_en": "Other"})
    approve(course)
    with pytest.raises(ValueError):
        service.add_domain(uid, oid, {"name_ar": "آخر", "name_en": "Other"})
