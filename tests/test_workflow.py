"""Service-boundary integration for state, locks, completeness, and audit."""
from dataclasses import replace
from datetime import date
from decimal import Decimal as D
import pytest
from django.db import DatabaseError, transaction
from domain.objects import MarkSpec, QuestionSpec
from domain.rules import RuleViolation
from repository import models as m
from services.course import CourseService
from services.reports import ReportService
from services.roster import ImportService
from services.teaching import TeachingService
from services.workflow import WorkflowService


def submit_all(course):
    """Both instructors submit, followed by the coordinator."""
    service = WorkflowService()
    oid = course["offering"].id
    for section in course["sections"]:
        service.submit_section(section.instructor_id, oid, section.id)
    service.submit_course(course["users"]["coordinator"].id, oid)


def approve(course):
    """Reach the locked state through real service operations."""
    submit_all(course)
    WorkflowService().approve(course["users"]["department_head"].id, course["offering"].id)


def test_workflow_and_reopen_audit(course):
    approve(course)
    oid = course["offering"].id
    assert m.Report.objects.get(offering_id=oid).state == "approved"
    with pytest.raises(RuleViolation):
        WorkflowService().reopen(course["users"]["administrator"].id, oid, " ")
    WorkflowService().reopen(course["users"]["administrator"].id, oid, "تفويض مجلس القسم لتصحيح خطأ")
    assert m.Report.objects.get(offering_id=oid).state == "draft"
    assert not m.Section.objects.filter(offering_id=oid, submitted=True).exists()
    event = m.AuditEntry.objects.get(field="state")
    assert event.previous == "approved" and event.current == "draft" and event.reason and event.time


@pytest.mark.parametrize("change", ["mark", "grade", "question", "target", "narrative", "import", "assessment"])
def test_approval_locks_every_write(course, change):
    approve(course)
    oid, sid = course["offering"].id, course["sections"][0].id
    instructor, coordinator = course["users"]["instructor"].id, course["users"]["coordinator"].id
    q = course["questions"][0]
    objective = ReportService().snapshot(oid).objectives[0]
    calls = {
        "mark": lambda: TeachingService().save_marks(instructor, oid, sid, (MarkSpec(course["enrollments"][0].id, q.id, D(9)),)),
        "grade": lambda: TeachingService().save_grades(instructor, oid, sid, {course["enrollments"][0].id: "F"}),
        "question": lambda: TeachingService().save_question(instructor, oid, sid, QuestionSpec(q.assessment_id, "1", D(10), (objective.id,), id=q.id)),
        "target": lambda: CourseService().save_outcome(coordinator, oid, replace(objective, target=D(90))),
        "narrative": lambda: CourseService().save_narratives(coordinator, oid, dict.fromkeys(("results", "recommendations", "topics", "plan"), "نص")),
        "import": lambda: ImportService().import_file(instructor, oid, sid, "x.csv", b"number,name,status\n3,Three,active\n"),
        "assessment": lambda: TeachingService().add_assessment(instructor, oid, sid, "quiz"),
    }
    with pytest.raises(ValueError, match="مقفل"):
        calls[change]()


def test_course_submitted_frozen(course):
    submit_all(course)
    with pytest.raises(RuleViolation):
        TeachingService().save_grades(course["users"]["instructor"].id, course["offering"].id, course["sections"][0].id, {})


def test_comments_and_missing_outcome_block(course):
    oid = course["offering"].id
    service = CourseService()
    objective = replace(service.snapshot(oid).objectives[0], target=D(90))
    service.save_outcome(course["users"]["coordinator"].id, oid, objective)
    for section in course["sections"]:
        WorkflowService().submit_section(section.instructor_id, oid, section.id)
    with pytest.raises(RuleViolation, match="تعليق القياس"):
        WorkflowService().submit_course(course["users"]["coordinator"].id, oid)
    service.save_outcome(course["users"]["coordinator"].id, oid, replace(objective, measurement_comment="خطة تحسين"))
    assert m.Section.objects.filter(offering_id=oid, submitted=True).count() == 2
    WorkflowService().submit_course(course["users"]["coordinator"].id, oid)


def test_empty_marks_and_missing_grade_block(course):
    section = course["sections"][0]
    m.Mark.objects.filter(enrollment__section=section).delete()
    with pytest.raises(RuleViolation, match="الشعبة 1"):
        WorkflowService().submit_section(section.instructor_id, course["offering"].id, section.id)
    m.Enrollment.objects.filter(section=course["sections"][1]).update(letter_grade="")
    with pytest.raises(RuleViolation, match="تقدير"):
        WorkflowService().submit_section(course["sections"][1].instructor_id, course["offering"].id, course["sections"][1].id)


def test_unmeasured_outcome_blocks(course):
    m.Outcome.objects.create(offering=course["offering"], code="3.2", statement="القيم", domain="values", program_code="P3", target=D(80))
    with pytest.raises(RuleViolation, match="3.2"):
        WorkflowService().submit_course(course["users"]["coordinator"].id, course["offering"].id)


def test_all_required_changes_audited(course):
    oid, section = course["offering"].id, course["sections"][0]
    uid = section.instructor_id
    q = course["questions"][0]
    TeachingService().save_marks(uid, oid, section.id, (MarkSpec(course["enrollments"][0].id, q.id, D(7)),))
    TeachingService().save_grades(uid, oid, section.id, {course["enrollments"][0].id: "B"})
    new = m.Outcome.objects.create(offering=course["offering"], code="2.1", statement="مهارة", domain="skills", program_code="P2", target=D(80))
    TeachingService().save_question(uid, oid, section.id, QuestionSpec(q.assessment_id, "1", D(10), (course["outcome"].id, new.id), id=q.id))
    objective = replace(CourseService().snapshot(oid).objectives[0], target=D(75))
    CourseService().save_outcome(course["users"]["coordinator"].id, oid, objective)
    assert set(m.AuditEntry.objects.values_list("field", flat=True)) == {"value", "letter_grade", "grade_override", "links", "target"}
    assert D(m.AuditEntry.objects.get(field="value").previous) == D(8)
    assert all(e.user_id and e.time for e in m.AuditEntry.objects.all())


def test_audit_database_immutable(course):
    oid, section = course["offering"].id, course["sections"][0]
    TeachingService().save_grades(section.instructor_id, oid, section.id, {course["enrollments"][0].id: "B"})
    for operation in (lambda: m.AuditEntry.objects.all().delete(), lambda: m.AuditEntry.objects.all().update(previous="erased")):
        with pytest.raises(DatabaseError), transaction.atomic():
            operation()
    assert m.AuditEntry.objects.filter(field="letter_grade").count() == 1
    assert m.AuditEntry.objects.filter(field="grade_override").count() == 1


def test_edit_invalidates_section_signoff(course):
    section = course["sections"][0]
    WorkflowService().submit_section(section.instructor_id, course["offering"].id, section.id)
    TeachingService().save_grades(section.instructor_id, course["offering"].id, section.id, {course["enrollments"][0].id: "B"})
    assert not m.Section.objects.get(pk=section.id).submitted


def test_report_date_is_stamped_only_on_successful_course_submission(course, monkeypatch):
    args = (course["users"]["coordinator"].id, course["offering"].id, dict.fromkeys(("results", "recommendations", "topics", "plan"), "نص عربي"))
    report = m.Report.objects.get(offering=course["offering"])
    report.hijri_date = ""
    report.save(update_fields=["hijri_date"])
    monkeypatch.setattr("services.workflow.timezone.localdate", lambda: date(2024, 2, 29))
    CourseService().save_narratives(*args)
    assert m.NarrativeSection.objects.count() == 4
    with pytest.raises(RuleViolation):
        WorkflowService().submit_course(*args[:2])
    report.refresh_from_db()
    assert report.hijri_date == ""
    approve(course)
    report.refresh_from_db()
    assert report.hijri_date == "1445-08-19"
    WorkflowService().reopen(course["users"]["administrator"].id, args[1], "Authorized correction")
    report.refresh_from_db()
    assert report.hijri_date == ""
    monkeypatch.setattr("services.workflow.timezone.localdate", lambda: date(2024, 3, 1))
    submit_all(course)
    report.refresh_from_db()
    assert report.hijri_date == "1445-08-20"
