"""HTTP integration verifies Arabic forms actually reach authorized services."""
from decimal import Decimal
from django.core.files.uploadedfile import SimpleUploadedFile
from repository import models as m
from services.provisioning import ProvisionService
from tests.test_workflow import approve


def test_coordinator_forms_and_exports(course, client):
    client.force_login(course["users"]["coordinator"])
    root = f"/courses/{course['offering'].id}/"
    assert client.get("/").status_code == 200
    assert client.get(root + "outcomes/new/").status_code == 200
    values = {"code": "2.1", "statement": "تطبيق المفاهيم", "domain": "skills", "program_code": "P2", "target": "80", "measurement_comment": ""}
    assert client.post(root + "outcomes/new/", values).status_code == 302
    outcome = m.Outcome.objects.get(code="2.1")
    assert client.get(root + f"outcomes/{outcome.id}/").status_code == 200
    assert client.post(root + f"outcomes/{outcome.id}/", {**values, "target": "81", "revision": client.get(root + f"outcomes/{outcome.id}/").context["edit_revision"]}).status_code == 302
    assert client.post(root + "outcomes/new/", {**values, "target": "200"}).status_code == 200
    assert client.get(root + "narratives/").status_code == 200
    assert client.post(root + "narratives/", {"revision": client.get(root + "narratives/").context["edit_revision"], "hijri_date": "1447-09-15", "results": "نتائج", "recommendations": "توصيات", "topics": "موضوعات", "plan": "تطوير", "course_title": "عنوان مقرر تجريبي", "plan_support": "دعم تجريبي"}).status_code == 302
    response = client.get(root + "export/docx/")
    assert response.status_code == 200 and "attachment" in response["Content-Disposition"]
    from io import BytesIO
    from zipfile import ZipFile
    with ZipFile(BytesIO(response.content)) as report:
        xml = report.read("word/document.xml").decode()
        assert "عنوان مقرر تجريبي" in xml and "دعم تجريبي" in xml
    assert client.get(root + "outcomes/999999/").status_code == 400
    assert client.post(root + "workflow/submit/").status_code == 400
    assert client.post(root + "workflow/unknown/").status_code == 400


def test_instructor_forms_marks_grades_import(course, client):
    client.force_login(course["users"]["instructor"])
    root = f"/courses/{course['offering'].id}/sections/{course['sections'][0].id}/"
    assert client.get(root).status_code == 200
    assert client.post(root + "assessment/", {"kind": "quiz"}).status_code == 302
    assert client.post(root + "assessment/", {"kind": "bad"}).status_code == 400
    assert client.get(root + "questions/new/").status_code == 200
    question = course["questions"][0]
    values = {"assessment_id": question.assessment_id, "number": "1", "max_mark": "10", "outcome_ids": [course["outcome"].id], "answer_key": ""}
    assert client.get(root + f"questions/{question.id}/").status_code == 200
    assert client.post(root + f"questions/{question.id}/", values).status_code == 302
    assert client.get(root + "questions/999999/").status_code == 400
    enrollment = course["enrollments"][0]
    assert client.post(root + "marks/", {f"mark_{enrollment.id}_{question.id}": "7.25", "revision": client.get(root).context["section_revision"]}).status_code == 302
    assert m.Mark.objects.get(enrollment=enrollment, question=question).value == Decimal("7.25")
    html = client.get(root).content.decode()
    assert 'value="7.25"' in html and 'max="10.00"' in html
    assert client.post(root + "marks/", {f"mark_{enrollment.id}_{question.id}": "NaN", "revision": client.get(root).context["section_revision"]}).status_code == 400
    assert client.post(root + "grades/", {f"grade_{enrollment.id}": "B+", "revision": client.get(root).context["section_revision"]}).status_code == 302
    upload = SimpleUploadedFile("roster.csv", b"number,name,status\nNEW,New Student,withdrawn\n")
    assert client.post(root + "import/", {"file": upload}).status_code == 302
    assert client.post(root + "import/", {}).status_code == 400
    assert client.post(root + "unknown/").status_code == 400


def test_http_workflow(course, client):
    root = f"/courses/{course['offering'].id}/"
    for section in course["sections"]:
        client.force_login(section.instructor)
        assert client.post(root + f"sections/{section.id}/submit/").status_code == 302
    client.force_login(course["users"]["coordinator"])
    assert client.post(root + "workflow/submit/").status_code == 302
    client.force_login(course["users"]["department_head"])
    assert client.post(root + "workflow/approve/").status_code == 302
    client.force_login(course["users"]["quality_reviewer"])
    assert client.get(root).status_code == 200
    assert client.post(root + "outcomes/new/", {"code": "X", "statement": "X", "domain": "skills", "program_code": "X", "target": "50"}).status_code == 403
    client.force_login(course["users"]["administrator"])
    assert client.post(root + "workflow/reopen/", {"reason": ""}).status_code == 400
    assert client.post(root + "workflow/reopen/", {"reason": "موافقة مجلس القسم"}).status_code == 302


def test_provisioning_uniqueness_and_no_student_role(db):
    import pytest
    from django.core.exceptions import ValidationError
    service = ProvisionService()
    password = "Valid!Provision#1447"
    service.create_user("coord", "coordinator", password)
    service.create_user("inst", "instructor", password)
    data = {"course_code": "NEW", "hijri_year": 1447, "semester": 2, "coordinator": "coord", "hijri_date": "1447-10-01"}
    key = service.create_offering(data, {"1": "inst", "2": "inst"})
    assert m.Section.objects.filter(offering_id=key).count() == 2
    with pytest.raises(ValidationError):
        service.create_offering(data, {})
    with pytest.raises(ValueError):
        service.create_user("student", "student", password)



def test_submission_checklist_links_to_missing_student_marks(course, client):
    section = course["sections"][0]
    learner = course["enrollments"][0]
    m.Mark.objects.filter(enrollment=learner).delete()
    client.force_login(course["users"]["instructor"])
    course_url = f"/courses/{course['offering'].id}/"
    section_url = f"{course_url}sections/{section.id}/"
    anchor = f"marks-{learner.id}"
    assert f'href="{section_url}#{anchor}"'.encode() in client.get(course_url).content
    assert f'id="{anchor}"'.encode() in client.get(section_url).content

def test_outcome_explanation_shows_weighted_result_and_scopes_instructor(course, client):
    from repository import models

    offering = course["offering"]
    outcome = course["outcome"]
    second = course["enrollments"][1]
    models.Mark.objects.filter(enrollment=second).update(value=6)
    extra = models.Student.objects.create(number="S3", name="Third student")
    enrollment = models.Enrollment.objects.create(section=course["sections"][1], student=extra, status="active")
    for question in course["questions"][2:]:
        models.Mark.objects.create(enrollment=enrollment, question=question, value=6)
    url = f"/courses/{offering.id}/outcomes/{outcome.id}/calculation/"
    client.force_login(course["users"]["coordinator"])
    assert url.encode() in client.get(f"/courses/{offering.id}/").content
    result = client.get(url)
    assert result.context["result"].actual == 67
    assert result.context["weighted_total"] == 200
    assert result.context["included"] == 3
    client.force_login(course["users"]["instructor"])
    result = client.get(url)
    assert result.context["result"].actual == 80
    assert len(result.context["sections"]) == 1
    assert b"S1" in result.content and b"S3" not in result.content
