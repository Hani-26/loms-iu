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
    service.save(admin.pk, course["offering"].pk, course["users"]["coordinator"].pk,
                 {group.pk: course["users"]["other"].pk for group in groups})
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
    payload = {"coordinator": course["users"]["coordinator"].pk, "form-TOTAL_FORMS": 2, "form-INITIAL_FORMS": 2}
    for index, group in enumerate(course["sections"]):
        payload[f"form-{index}-section_id"] = group.pk
        payload[f"form-{index}-instructor"] = group.instructor_id
    assert client.post(root, payload).status_code == 302
    approve(course)
    assert client.post(root, payload).status_code == 400
