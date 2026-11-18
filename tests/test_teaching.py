"""FR10-17 assessment, multi-outcome, MCQ, validation, and notices."""
from dataclasses import replace
from decimal import Decimal as D
import pytest
from domain.objects import MarkSpec, QuestionSpec
from repository import models as m
from services.course import CourseService
from services.reports import ReportService
from services.teaching import TeachingService


def test_optional_assessments_and_required_uniqueness(course):
    section = course["sections"][0]
    args = (section.instructor_id, course["offering"].id, section.id)
    for kind in ("quiz", "assignment", "oral"):
        assert TeachingService().add_assessment(*args, kind)
    with pytest.raises(ValueError):
        TeachingService().add_assessment(*args, "midterm")
    with pytest.raises(ValueError):
        TeachingService().add_assessment(*args, "invented")


def test_question_must_have_links_and_positive_max(course):
    section, question = course["sections"][0], course["questions"][0]
    args = (section.instructor_id, course["offering"].id, section.id)
    for maximum, links in ((D(10), ()), (D(0), (course["outcome"].id,)), (D(10), (999999,))):
        with pytest.raises(ValueError):
            TeachingService().save_question(*args, QuestionSpec(question.assessment_id, "2", maximum, links))


def test_mcq_saved_response_and_rekey_audit(course):
    section, question = course["sections"][0], course["questions"][0]
    args = (section.instructor_id, course["offering"].id, section.id)
    service = TeachingService()
    key = service.save_question(*args, QuestionSpec(question.assessment_id, "2", D(4), (course["outcome"].id,), "B"))
    enrollment = course["enrollments"][0]
    service.save_marks(*args, (MarkSpec(enrollment.id, key, D(999), "B"),))
    assert m.Mark.objects.get(question_id=key).value == D(4)
    service.save_question(*args, QuestionSpec(question.assessment_id, "2", D(4), (course["outcome"].id,), "C", key))
    assert m.Mark.objects.get(question_id=key).value == D(0)
    assert m.Mark.objects.get(question_id=key).response == "B"
    assert m.AuditEntry.objects.filter(entity="mark", previous="4.00", current="0").exists()


def test_invalid_mark_batch_atomic(course):
    section, question = course["sections"][0], course["questions"][0]
    args = (section.instructor_id, course["offering"].id, section.id)
    enrollment = course["enrollments"][0].id
    before = list(m.Mark.objects.values_list("id", "value"))
    with pytest.raises(ValueError):
        TeachingService().save_marks(*args, (MarkSpec(enrollment, question.id, D(7)), MarkSpec(enrollment, course["questions"][1].id, D(11))))
    assert list(m.Mark.objects.values_list("id", "value")) == before
    assert not m.AuditEntry.objects.exists()


def test_notifications_and_persisted_results(course):
    section = course["sections"][0]
    TeachingService().save_marks(section.instructor_id, course["offering"].id, section.id, (MarkSpec(course["enrollments"][0].id, course["questions"][0].id, D(0)),))
    outcome = m.Outcome.objects.get(pk=course["outcome"].id)
    assert outcome.actual == D(60) and outcome.achieved is False
    notices = m.Notification.objects.filter(section=section)
    assert set(notices.values_list("recipient_id", flat=True)) == {section.instructor_id, course["users"]["coordinator"].id}
    assert all(n.actual == D(40) and n.target == D(80) and n.outcome_id == outcome.id for n in notices)
    TeachingService().save_marks(section.instructor_id, course["offering"].id, section.id, (MarkSpec(course["enrollments"][0].id, course["questions"][0].id, D(8)),))
    assert not m.Notification.objects.exists()


def test_targets_shared_and_domain_validation(course):
    oid, uid = course["offering"].id, course["users"]["coordinator"].id
    old = CourseService().snapshot(oid).objectives[0]
    CourseService().save_outcome(uid, oid, replace(old, target=D(79)))
    assert ReportService().report(uid, oid)["outcome_rows"][0]["result"].objective.target == D(79)
    for invalid in (replace(old, target=D(101)), replace(old, domain="other"), replace(old, statement="")):
        with pytest.raises(ValueError):
            CourseService().save_outcome(uid, oid, invalid)


def test_previous_offering_approved_only(course):
    old = m.CourseOffering.objects.create(course_code="3020", hijri_year=1446, semester=2, coordinator=course["users"]["coordinator"])
    report = m.Report.objects.create(offering=old, hijri_date="1446-12-01", state="draft")
    m.Outcome.objects.create(offering=old, code="1.1", statement="old", domain="knowledge", program_code="P1", target=D(80), actual=D(75), achieved=False)
    args = (course["users"]["coordinator"].id, course["offering"].id)
    assert ReportService().report(*args)["outcome_rows"][0]["previous"] is None
    report.state = "approved"
    report.save()
    assert ReportService().report(*args)["outcome_rows"][0]["previous"] == D(75)


def test_automatic_grade_and_instructor_override(course):
    from decimal import Decimal
    from domain.objects import MarkSpec
    from repository.models import Enrollment
    from services.teaching import TeachingService

    service = TeachingService()
    section = course["sections"][0]
    learner = course["enrollments"][0]
    item = course["questions"][0]
    args = (section.instructor_id, course["offering"].id, section.id)

    service.save_marks(*args, (MarkSpec(learner.id, item.id, Decimal("7")),))
    assert Enrollment.objects.get(pk=learner.id).letter_grade == "C+"
    service.save_grades(*args, {learner.id: "A"})
    service.save_marks(*args, (MarkSpec(learner.id, item.id, Decimal("4")),))
    learner.refresh_from_db()
    assert learner.letter_grade == "A" and learner.grade_override
    service.save_grades(*args, {learner.id: "auto"})
    learner.refresh_from_db()
    assert learner.letter_grade == "D" and not learner.grade_override
