"""Manual roster creation uses existing assignment, conflict and report-state rules."""
import pytest
from domain.objects import RosterRow
from repository import models as m
from services.roster import ImportService


def test_manual_student_http_and_duplicate_preserves_status(course, client):
    instructor = course["users"]["instructor"]
    client.force_login(instructor)
    root = f"/courses/{course['offering'].pk}/sections/{course['sections'][0].pk}/"
    assert "إضافة طالب" in client.get(root).content.decode()
    values = {"number": "001234", "name": "طالب تجريبي", "status": "active"}
    assert client.post(root + "students/add/", values).status_code == 302
    enrollment = m.Enrollment.objects.get(student__number="001234")
    assert enrollment.student.name == values["name"]
    assert client.post(root + "students/add/", {**values, "status": "withdrawn"}).status_code == 400
    enrollment.refresh_from_db()
    assert enrollment.status == "active"
    assert m.Enrollment.objects.filter(student__number="001234").count() == 1
    client.cookies["django_language"] = "en"
    assert b"Add student" in client.get(root).content


def test_manual_student_rejects_conflicts_and_locked_reports(course):
    service = ImportService()
    args = [course["users"]["instructor"].pk, course["offering"].pk, course["sections"][0].pk]
    for row in [RosterRow("S1", "Different name", "active"),
                RosterRow("NEW", "Name", "unknown"), RosterRow("=bad", "Name", "active")]:
        with pytest.raises(ValueError):
            service.add_student(*args, row)
    with pytest.raises(PermissionError):
        service.add_student(course["users"]["other"].pk, *args[1:], RosterRow("NEW", "Name", "active"))
    report = course["offering"].report
    report.state = "approved"
    report.save()
    with pytest.raises(ValueError):
        service.add_student(*args, RosterRow("NEW", "Name", "active"))
    assert not m.Student.objects.filter(number="NEW").exists()

def test_administrator_can_add_students_without_instructor_role(course, client):
    client.force_login(course["users"]["administrator"])
    root = f"/courses/{course['offering'].pk}/sections/{course['sections'][0].pk}/"
    assert 'id="add-student"' in client.get(root).content.decode()
    response = client.post(root + "students/add/", {"number": "ADMIN-001", "name": "طالب جديد", "status": "active"})
    assert response.status_code == 302
    assert m.Enrollment.objects.filter(section=course["sections"][0], student__number="ADMIN-001").exists()
    report = course["offering"].report
    report.state = "approved"
    report.save()
    assert client.post(root + "students/add/", {"number": "LOCKED-001", "name": "Name", "status": "active"}).status_code == 400
    assert not m.Student.objects.filter(number="LOCKED-001").exists()
    client.force_login(course["users"]["coordinator"])
    assert client.post(root + "students/add/", {"number": "COORD-001", "name": "Name", "status": "active"}).status_code == 403
