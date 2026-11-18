"""Verify pilot workflows and their access boundaries."""
from decimal import Decimal
from repository import models
from services.improvement import ImprovementService
from services.setup_reuse import SetupReuseService
from tests.test_workflow import approve


def test_reuse_setup_copies_links_and_targets_without_students(course, client):
    approve(course)
    prior = course["offering"]
    target = models.CourseOffering.objects.create(
        course_code=prior.course_code, hijri_year=prior.hijri_year + 1,
        semester=prior.semester, coordinator=prior.coordinator,
    )
    models.Report.objects.create(offering=target, hijri_date="1448-09-15")
    section = models.Section.objects.create(
        offering=target, number=course["sections"][0].number, instructor=course["users"]["instructor"],
    )
    client.force_login(prior.coordinator)
    url = f"/courses/{target.id}/reuse-setup/"
    assert client.get(url).context["preview"]["outcomes"] == 1
    assert client.post(url, {"source": prior.id}).status_code == 302
    copied = target.outcomes.get()
    assert copied.target == course["outcome"].target
    assert copied.actual is None and copied.questions.count() == 2
    assert not section.enrollments.exists()
    assert client.post(url, {"source": prior.id}).status_code == 400
    assert target.outcomes.count() == 1


def test_review_queue_and_approved_map_enforce_roles(course, client):
    client.force_login(course["users"]["instructor"])
    assert client.get("/review-queue/").status_code == 403
    assert client.get("/program-map/").status_code == 403
    client.force_login(course["users"]["department_head"])
    assert client.get("/review-queue/").context["offerings"][0]["report__state"] == "draft"
    assert client.get("/program-map/").context["groups"] == []
    approve(course)
    client.force_login(course["users"]["quality_reviewer"])
    assert client.get("/program-map/").context["groups"][0]["code"] == "P1"


def test_improvement_is_locked_on_approval_and_visible_in_next_offering(course, client):
    prior = course["offering"]
    outcome = course["outcome"]
    models.Mark.objects.filter(enrollment__section__offering=prior).update(value=7)
    outcome.measurement_comment = "Needs improvement"
    outcome.save()
    client.force_login(prior.coordinator)
    url = f"/courses/{prior.id}/outcomes/{outcome.id}/improvement/"
    action = {"action": "Review question design", "owner": "Coordinator", "follow_up": "2027-01-01"}
    assert client.post(url, action).status_code == 302
    approve(course)
    assert client.post(url, {**action, "owner": "Changed"}).status_code == 400
    target = models.CourseOffering.objects.create(
        course_code=prior.course_code, hijri_year=prior.hijri_year + 1, semester=1, coordinator=prior.coordinator,
    )
    models.Report.objects.create(offering=target, hijri_date="1448-09-15")
    SetupReuseService().copy(prior.coordinator_id, target.id, prior.id)
    result = ImprovementService().follow_up(prior.coordinator_id, target.id, target.outcomes.get().id)
    assert result["previous"]["owner"] == "Coordinator"
    assert result["previous"]["outcome__actual"] == 70


def test_reviewer_dashboard_lists_only_openable_reports(course, client):
    client.force_login(course["users"]["quality_reviewer"])
    assert client.get("/").context["offerings"] == []
    approve(course)
    response = client.get("/")
    assert len(response.context["offerings"]) == 1
    assert client.get(f"/courses/{course['offering'].id}/").status_code == 200

def test_post_reopen_change_summary(course, client):
    from services.workflow import WorkflowService
    from services.teaching import TeachingService
    from domain.objects import MarkSpec
    approve(course)
    WorkflowService().reopen(course["users"]["administrator"].pk, course["offering"].pk, "Faculty review")
    TeachingService().save_marks(course["users"]["instructor"].pk, course["offering"].pk, course["sections"][0].pk,
                                 [MarkSpec(course["enrollments"][0].pk, course["questions"][0].pk, Decimal(9))])
    client.force_login(course["users"]["department_head"])
    response = client.get(f"/courses/{course['offering'].pk}/changes/")
    assert response.status_code == 200
    assert response.context["total"] > 0
    assert response.context["reopened"]["reason"] == "Faculty review"
