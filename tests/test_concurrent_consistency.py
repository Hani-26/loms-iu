"""Committed reads and staffing changes stay consistent across database sessions."""

from concurrent.futures import ThreadPoolExecutor, TimeoutError
from decimal import Decimal
from threading import Barrier, Event

import pytest
from django.contrib.auth import get_user_model
from django.db import connection, connections

from domain.objects import MarkSpec
from repository import models as m
from repository.staffing import StaffingRepository
from services.accounts import AccountService
from services.assignments import AssignmentService
from services.reports import ReportService
from services.teaching import TeachingService
from services.workflow import WorkflowService

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(
        connection.vendor != "postgresql", reason="Requires PostgreSQL isolation and row locks"
    ),
]


def test_report_snapshot_keeps_one_committed_version_during_mark_save(course):
    oid, section = course["offering"].pk, course["sections"][0]
    WorkflowService().submit_section(section.instructor_id, oid, section.pk)
    reading, committed = Event(), Event()

    def writer():
        try:
            assert reading.wait(5)
            TeachingService().save_marks(
                section.instructor_id,
                oid,
                section.pk,
                (MarkSpec(course["enrollments"][0].pk, course["questions"][0].pk, Decimal(9)),),
            )
        finally:
            committed.set()
            connections.close_all()

    def interleave(execute, sql, params, many, context):
        result = execute(sql, params, many, context)
        if (
            not reading.is_set()
            and 'FROM "repository_courseoffering"' in sql
            and 'JOIN "repository_report"' in sql
        ):
            reading.set()
            assert committed.wait(8), "Concurrent mark writer did not finish"
        return result

    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(writer)
        with connection.execute_wrapper(interleave):
            snapshot = ReportService().snapshot(oid)
        future.result(timeout=5)
    group = next(g for g in snapshot.groups if g.id == section.pk)
    assert snapshot.state == "section_submitted"
    assert group.submitted
    assert group.learners[0].marks[course["questions"][0].pk] == Decimal(8)
    assert m.Mark.objects.get(
        enrollment=course["enrollments"][0], question=course["questions"][0]
    ).value == Decimal(9)
    assert m.Report.objects.get(offering_id=oid).state == "draft"


def test_staff_assignment_serializes_with_loss_of_instructor_role(course, monkeypatch):
    target = get_user_model().objects.create_user(username="available-instructor")
    m.UserRole.objects.create(user=target, role="instructor")
    m.UserRole.objects.create(user=target, role="coordinator")
    admin = course["users"]["administrator"].pk
    oid = course["offering"].pk
    choices_read, finish_assignment, update_attempted = Event(), Event(), Event()
    original = StaffingRepository.assignment_choices

    def pause_choices(self):
        choices = original(self)
        choices_read.set()
        assert finish_assignment.wait(8), "Staffing test was not released"
        return choices

    def assign():
        try:
            AssignmentService().save(
                admin,
                oid,
                course["users"]["coordinator"].pk,
                {section.pk: target.pk for section in course["sections"]},
            )
        finally:
            connections.close_all()

    def update():
        def observe(execute, sql, params, many, context):
            if 'FROM "auth_user"' in sql and "FOR NO KEY UPDATE" in sql:
                update_attempted.set()
            return execute(sql, params, many, context)

        try:
            with connection.cursor() as cursor:
                cursor.execute("SET lock_timeout='5s'")
            with connection.execute_wrapper(observe):
                AccountService().update(
                    admin,
                    target.pk,
                    {
                        "username": target.username,
                        "first_name": "",
                        "last_name": "",
                        "email": "",
                        "password": "",
                        "is_active": True,
                        "roles": ["coordinator"],
                    },
                )
        finally:
            connections.close_all()

    monkeypatch.setattr(StaffingRepository, "assignment_choices", pause_choices)
    with ThreadPoolExecutor(max_workers=2) as pool:
        assignment = pool.submit(assign)
        try:
            assert choices_read.wait(5)
            role_update = pool.submit(update)
            assert update_attempted.wait(5)
            with pytest.raises(TimeoutError):
                role_update.result(timeout=0.3)
        finally:
            finish_assignment.set()
        assignment.result(timeout=8)
        with pytest.raises(ValueError, match="أعد تعيين"):
            role_update.result(timeout=8)
    assert m.UserRole.objects.filter(user=target, role="instructor").exists()
    assert all(g.instructor_id == target.pk for g in m.Section.objects.filter(offering_id=oid))


def test_account_edit_waiting_for_mark_save_does_not_block_its_audit_commit(course, monkeypatch):
    from repository.audit import AuditRepository

    admin = course["users"]["administrator"].pk
    teacher = course["users"]["instructor"]
    oid, sid = course["offering"].pk, course["sections"][0].pk
    audit_started, allow_audit, account_waiting = Event(), Event(), Event()
    original = AuditRepository.audit

    def pause_audit(self, *args, **kwargs):
        if not audit_started.is_set():
            audit_started.set()
            assert allow_audit.wait(8)
        return original(self, *args, **kwargs)

    def save_marks():
        try:
            TeachingService().save_marks(
                teacher.pk,
                oid,
                sid,
                (MarkSpec(course["enrollments"][0].pk, course["questions"][0].pk, Decimal(9)),),
            )
        finally:
            connections.close_all()

    def update_role():
        def observe(execute, sql, params, many, context):
            if 'FROM "repository_courseoffering"' in sql and "FOR UPDATE" in sql:
                account_waiting.set()
            return execute(sql, params, many, context)

        try:
            with connection.cursor() as cursor:
                cursor.execute("SET lock_timeout='5s'")
            with connection.execute_wrapper(observe):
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
        finally:
            connections.close_all()

    monkeypatch.setattr(AuditRepository, "audit", pause_audit)
    with ThreadPoolExecutor(max_workers=2) as pool:
        save = pool.submit(save_marks)
        try:
            assert audit_started.wait(5)
            update = pool.submit(update_role)
            assert account_waiting.wait(5)
        finally:
            allow_audit.set()
        save.result(timeout=8)
        with pytest.raises(ValueError, match="أعد تعيين"):
            update.result(timeout=8)
    assert m.Mark.objects.get(
        enrollment=course["enrollments"][0], question=course["questions"][0]
    ).value == Decimal(9)
    assert m.AuditEntry.objects.filter(user=teacher, entity="mark", current="9").exists()


def test_two_sections_cannot_commit_the_same_new_student(course):
    from services.roster import ImportService

    both_previews = Barrier(2)
    oid = course["offering"].pk
    original_marks = dict(m.Mark.objects.values_list("pk", "value"))

    def import_section(index):
        section = course["sections"][index]
        content = (
            "number,name,status\n"
            + f"ONLY-{index},طالب خاص {index},active\n"
            + "SHARED,طالب مشترك,active\n"
        ).encode("utf-8")
        try:
            service = ImportService()
            preview = service.preview(section.instructor_id, oid, section.pk, "race.csv", content)
            both_previews.wait(timeout=5)
            try:
                count = service.confirm(section.instructor_id, oid, section.pk, preview)
                return index, count
            except ValueError as exc:
                assert "another section" in str(exc)
                return index, None
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(import_section, index) for index in range(2)]
        results = [future.result(timeout=10) for future in futures]
    assert sorted(count for _, count in results if count is not None) == [2]
    loser = next(index for index, count in results if count is None)
    assert not m.Student.objects.filter(number=f"ONLY-{loser}").exists()
    assert m.Enrollment.objects.filter(student__number="SHARED").count() == 1
    assert m.Enrollment.objects.filter(section__offering_id=oid).count() == 4
    assert dict(m.Mark.objects.values_list("pk", "value")) == original_marks


def test_course_submission_waits_for_last_section_signoff(course):
    oid = course["offering"].pk
    first, last = course["sections"]
    workflow = WorkflowService()
    workflow.submit_section(first.instructor_id, oid, first.pk)
    waiting = Event()

    def submit_course():
        def observe(execute, sql, params, many, context):
            if "FOR UPDATE" in sql:
                waiting.set()
            return execute(sql, params, many, context)

        try:
            with connection.execute_wrapper(observe):
                WorkflowService().submit_course(course["users"]["coordinator"].pk, oid)
        finally:
            connections.close_all()

    from repository.access import DjangoRepository

    with ThreadPoolExecutor(max_workers=1) as pool:
        with DjangoRepository().locked(oid):
            future = pool.submit(submit_course)
            assert waiting.wait(5)
            assert not future.done()
            workflow.submit_section(last.instructor_id, oid, last.pk)
        future.result(timeout=10)
    assert m.Report.objects.get(offering_id=oid).state == "course_submitted"
    assert m.Section.objects.filter(offering_id=oid, submitted=True).count() == 2
