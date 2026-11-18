"""Dashboard privacy, missing-mark counts and bounded-query regression checks."""
import pytest
from django.utils import timezone
from repository import models as m
from services.reports import ReportService


def test_dashboard_counts_and_access(course, django_assert_num_queries):
    service = ReportService()
    instructor = course["users"]["instructor"].id
    m.Mark.objects.filter(enrollment=course["enrollments"][0]).first().delete()
    with django_assert_num_queries(6):
        data = service.dashboard(instructor)
    assert len(data["dashboard_sections"]) == 1
    assert data["dashboard_students"] == 1
    assert data["dashboard_missing"] == 1
    assert data["dashboard_sections"][0]["next_anchor"] == "marks"
    with pytest.raises(PermissionError):
        service.dashboard(course["users"]["coordinator"].id)
    enrollment = course["enrollments"][0]
    enrollment.status = "withdrawn"
    enrollment.save()
    assert service.dashboard(instructor)["dashboard_missing"] == 0
    offering = course["offering"]
    offering.trashed_at = timezone.now()
    offering.save()
    assert service.dashboard(instructor)["dashboard_sections"] == []


def test_dashboard_empty_locked_and_bilingual(course, client):
    service = ReportService()
    instructor = course["users"]["instructor"]
    client.force_login(instructor)
    client.cookies["django_language"] = "en"
    response = client.get("/")
    assert response.status_code == 200
    assert b"My classes" in response.content
    assert f'/sections/{course["sections"][1].id}/'.encode() not in response.content
    report = course["offering"].report
    report.state = "approved"
    report.save()
    assert service.dashboard(instructor.id)["dashboard_sections"][0]["locked"]
    assert b"View class" in client.get("/").content
    client.cookies["django_language"] = "ar"
    assert "شعبي الدراسية" in client.get("/").content.decode()
    course["enrollments"][0].delete()
    assert service.dashboard(instructor.id)["dashboard_sections"][0]["next_anchor"] == "add-student"

def test_course_search_and_submission_review(course, client):
    client.force_login(course["users"]["coordinator"])
    assert len(client.get("/", {"q": "3020", "semester": "1"}).context["offerings"]) == 1
    assert client.get("/", {"q": "unknown"}).context["offerings"] == []
    assert client.get("/", {"q": "instructor"}).status_code == 200
    response = client.get(f"/courses/{course['offering'].pk}/submission-review/")
    assert response.status_code == 200
    assert len(response.context["summary_sections"]) == 2

def test_course_cards_show_counts_and_coordinator_independent_of_search(course, client):
    client.force_login(course["users"]["coordinator"])
    page = client.get("/")
    row = page.context["offerings"][0]
    assert row["student_count"] == 2
    assert row["coordinator_name"] == "coordinator"
    assert "طالب مسجل" in page.content.decode()
    filtered = client.get("/", {"q": "other"})
    assert filtered.context["offerings"][0]["student_count"] == 2
    client.force_login(course["users"]["instructor"])
    assert client.get("/").context["dashboard_sections"][0]["coordinator_name"] == "coordinator"
