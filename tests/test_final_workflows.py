"""Protect saved work and active teaching assignments during normal edits."""
from decimal import Decimal
import pytest
from services.accounts import AccountService
from services.assignments import AssignmentService


def test_stale_marks_and_grades_show_conflict_without_overwrite(course, client):
    client.force_login(course["users"]["instructor"])
    root = f"/courses/{course['offering'].pk}/sections/{course['sections'][0].pk}/"
    student = course["enrollments"][0]
    question = course["questions"][0]
    revision = client.get(root).context["section_revision"]
    name = f"mark_{student.pk}_{question.pk}"
    assert client.post(root + "marks/", {name: "9", "revision": revision}).status_code == 302
    response = client.post(root + "marks/", {name: "8", "revision": revision})
    assert response.status_code == 409
    assert response.context["conflict_rows"][0]["proposed"] == "8"
    assert student.marks.get(question=question).value == Decimal(9)
    assert client.post(root + "grades/", {f"grade_{student.pk}": "B", "revision": revision}).status_code == 409
    student.refresh_from_db()
    assert student.letter_grade == "B+"
    assert client.post(root + "marks/", {name: "7"}).status_code == 409


def test_role_removal_requires_reassignment_but_preserves_history(course):
    user = course["users"]["instructor"]
    admin = course["users"]["administrator"]
    service = AccountService()
    values = {"username": user.username, "first_name": "", "last_name": "", "email": "", "is_active": True,
              "roles": {"quality_reviewer"}, "password": ""}
    with pytest.raises(ValueError):
        service.update(admin.pk, user.pk, values)
    assert user.loms_role.filter(role="instructor").exists()
    groups = course["sections"]
    AssignmentService().save(admin.pk, course["offering"].pk, course["users"]["coordinator"].pk,
                             {group.pk: course["users"]["other"].pk for group in groups})
    service.update(admin.pk, user.pk, values)
    assert user.loms_role.filter(role="quality_reviewer").exists()
    assert not user.loms_role.filter(role="instructor").exists()

def test_status_change_is_audited_preserves_marks_and_rejects_stale(course, client):
    from repository import models as m
    client.force_login(course["users"]["administrator"])
    learner = course["enrollments"][0]
    root = f"/courses/{course['offering'].pk}/sections/{course['sections'][0].pk}/students/{learner.pk}/status/"
    page = client.get(root)
    revision = page.context["section_revision"]
    before = list(learner.marks.values_list("question_id", "value"))
    response = client.post(root, {"status": "withdrawn", "revision": revision})
    assert response.status_code == 302
    learner.refresh_from_db()
    assert learner.status == "withdrawn"
    assert list(learner.marks.values_list("question_id", "value")) == before
    assert m.AuditEntry.objects.filter(entity="enrollment", entity_id=learner.pk, field="status", previous="active", current="withdrawn").exists()
    assert client.post(root, {"status": "active", "revision": revision}).status_code == 409
    learner.refresh_from_db()
    assert learner.status == "withdrawn"
    latest = client.get(root).context["section_revision"]
    assert client.post(root, {"status": "active", "revision": latest}).status_code == 302


def test_reviewer_and_empty_class_guidance(course, client):
    client.force_login(course["users"]["quality_reviewer"])
    assert "لا توجد تقارير معتمدة متاحة للمراجعة حتى الآن." in client.get("/").content.decode()
    client.force_login(course["users"]["instructor"])
    course["enrollments"][0].delete()
    page = client.get("/")
    assert page.context["dashboard_sections"][0]["next_anchor"] == "add-student"
    assert "#add-student" in page.content.decode()

def test_narrative_conflict_preserves_both_versions_and_outcome_duplicate(course, client):
    from dataclasses import replace
    from services.course import CourseService
    client.force_login(course["users"]["coordinator"])
    root = f"/courses/{course['offering'].pk}/"
    revision = client.get(root + "narratives/").context["edit_revision"]
    values = {"results": "First saved text", "recommendations": "", "topics": "", "plan": "", "revision": revision}
    assert client.post(root + "narratives/", values).status_code == 302
    response = client.post(root + "narratives/", {**values, "results": "Old tab text"})
    assert response.status_code == 409
    assert response.context["rows"][0]["proposed"] == "Old tab text"
    with pytest.raises(ValueError):
        CourseService().save_outcome(course["users"]["coordinator"].pk, course["offering"].pk,
                                    replace(CourseService().snapshot(course["offering"].pk).objectives[0], id=0, statement="Overwrite"))

def test_status_editor_scope_lock_and_override_preservation(course, client):
    learner = course["enrollments"][0]
    learner.grade_override = True
    learner.letter_grade = "A"
    learner.save()
    client.force_login(course["users"]["instructor"])
    root = f"/courses/{course['offering'].pk}/sections/{course['sections'][0].pk}/students/{learner.pk}/status/"
    revision = client.get(root).context["section_revision"]
    assert client.post(root, {"status": "denied", "revision": revision}).status_code == 302
    learner.refresh_from_db()
    assert learner.grade_override and learner.letter_grade == "A"
    foreign = root.replace(f"/students/{learner.pk}/", f"/students/{course['enrollments'][1].pk}/")
    assert client.get(foreign).status_code == 400
    report = course["offering"].report
    report.state = "approved"
    report.save()
    assert client.get(root).status_code == 400

def test_unchanged_marks_save_does_not_remove_section_signoff(course):
    from services.teaching import TeachingService
    from domain.objects import MarkSpec
    group = course["sections"][0]
    group.submitted = True
    group.save()
    TeachingService().save_marks(course["users"]["instructor"].pk, course["offering"].pk, group.pk,
        (MarkSpec(course["enrollments"][0].pk, course["questions"][0].pk, Decimal(8)),))
    group.refresh_from_db()
    assert group.submitted

def test_assigned_user_deactivation_requires_reassignment(course):
    user = course["users"]["instructor"]
    with pytest.raises(ValueError):
        AccountService().update(course["users"]["administrator"].pk, user.pk,
            {"username": user.username, "first_name": "", "last_name": "", "email": "",
             "is_active": False, "roles": {"instructor"}, "password": ""})
    user.refresh_from_db()
    assert user.is_active


def test_outcome_stale_edit_does_not_replace_new_target(course, client):
    client.force_login(course["users"]["coordinator"])
    outcome = course["outcome"]
    root = f"/courses/{course['offering'].pk}/outcomes/{outcome.pk}/"
    revision = client.get(root).context["edit_revision"]
    values = {"code": outcome.code, "statement": outcome.statement, "domain": outcome.domain,
              "program_code": outcome.program_code, "target": "81", "measurement_comment": "", "revision": revision}
    assert client.post(root, values).status_code == 302
    assert client.post(root, {**values, "target": "82"}).status_code == 409
    outcome.refresh_from_db()
    assert outcome.target == Decimal(81)
