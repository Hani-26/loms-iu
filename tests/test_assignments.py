"""Staffing changes preserve courses, existing marks and report state."""

import pytest
from services.assignments import AssignmentService
from repository import models as m


def test_assignments_and_stale_input(course, client):
    admin = course["users"]["administrator"]
    service = AssignmentService()
    groups = course["sections"]
    before = m.Mark.objects.count()
    with pytest.raises(ValueError):
        service.save(admin.pk, course["offering"].pk, course["users"]["coordinator"].pk, {})
    assert m.Mark.objects.count() == before
    service.save(
        admin.pk,
        course["offering"].pk,
        course["users"]["coordinator"].pk,
        {group.pk: course["users"]["other"].pk for group in groups},
    )
    groups[0].refresh_from_db()
    assert groups[0].instructor_id == course["users"]["other"].pk
    assert m.Mark.objects.count() == before
    assert m.AuditEntry.objects.filter(field="instructor_id").count() == 1
    client.force_login(admin)
    assert client.get(f"/courses/{course['offering'].pk}/assignments/").status_code == 200


def test_assignment_post_and_approved_report(course, client):
    from tests.test_workflow import approve

    admin = course["users"]["administrator"]
    client.force_login(admin)
    root = f"/courses/{course['offering'].pk}/assignments/"
    payload = {
        "coordinator": course["users"]["coordinator"].pk,
        "form-TOTAL_FORMS": 2,
        "form-INITIAL_FORMS": 2,
    }
    for index, group in enumerate(course["sections"]):
        payload[f"form-{index}-section_id"] = group.pk
        payload[f"form-{index}-instructor"] = group.instructor_id
    assert client.post(root, payload).status_code == 302
    approve(course)
    assert client.post(root, payload).status_code == 400


def test_new_subject_rechecks_staff_roles_after_its_choices_were_loaded(course, monkeypatch):
    """A course creation form cannot assign someone whose role changed meanwhile."""
    from django.contrib.auth import get_user_model
    from services.accounts import AccountService
    from services.subjects import SubjectService
    from repository import models as m

    teacher = get_user_model().objects.create_user(username="new-subject-teacher")
    m.UserRole.objects.create(user=teacher, role="instructor")
    admin = course["users"]["administrator"].pk
    original = SubjectService.choices

    def stale_choices(self, user_id):
        result = original(self, user_id)
        AccountService().update(
            admin,
            teacher.pk,
            {
                "username": teacher.username,
                "first_name": "",
                "last_name": "",
                "email": "",
                "password": "",
                "is_active": True,
                "roles": ["coordinator"],
            },
        )
        return result

    monkeypatch.setattr(SubjectService, "choices", stale_choices)
    with pytest.raises(ValueError, match="الأدوار المطلوبة"):
        SubjectService().create(
            admin,
            {
                "course_code": "STALE-STAFF",
                "hijri_year": 1448,
                "semester": 1,
                "coordinator": course["users"]["coordinator"].username,
            },
            [{"number": "1", "instructor": teacher.username}],
        )
    assert not m.CourseOffering.objects.filter(course_code="STALE-STAFF").exists()
