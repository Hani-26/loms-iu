"""Real PostgreSQL row-lock races with committed data and independent connections."""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Event

import pytest
from django.db import connection, connections

from domain.objects import MarkSpec
from domain.revisions import StaleEdit, section_revision
from domain.rules import RuleViolation
from repository.access import DjangoRepository
from repository import models as m
from services.reports import ReportService
from services.teaching import TeachingService
from services.workflow import WorkflowService

pytestmark = [pytest.mark.django_db(transaction=True),
              pytest.mark.skipif(connection.vendor != 'postgresql', reason='Requires PostgreSQL row locks')]


def blocked_save(course, revision, attempted):
    """Attempt the normal service save from a separate thread and DB session."""
    def observe(execute, sql, params, many, context):
        if 'FOR UPDATE' in sql:
            attempted.set()
        return execute(sql, params, many, context)
    try:
        with connection.cursor() as cursor:
            cursor.execute("SET lock_timeout = '5s'")
        with connection.execute_wrapper(observe):
            TeachingService().save_marks(
                course['users']['instructor'].pk, course['offering'].pk,
                course['sections'][0].pk,
                (MarkSpec(course['enrollments'][0].pk, course['questions'][0].pk, Decimal(7)),),
                expected_revision=revision)
    finally:
        connections.close_all()


def test_competing_mark_save_waits_then_rejects_stale_revision(course):
    service = TeachingService()
    oid, sid = course['offering'].pk, course['sections'][0].pk
    snapshot = ReportService().snapshot(oid)
    revision = section_revision(service.group(snapshot, sid))
    attempted = Event()
    with ThreadPoolExecutor(max_workers=1) as executor:
        with DjangoRepository().locked(oid):
            future = executor.submit(blocked_save, course, revision, attempted)
            assert attempted.wait(3), 'Competing writer never reached the offering lock'
            assert not future.done()
            service.save_marks(course['users']['instructor'].pk, oid, sid,
                               (MarkSpec(course['enrollments'][0].pk,
                                         course['questions'][0].pk, Decimal(9)),),
                               expected_revision=revision)
        with pytest.raises(StaleEdit):
            future.result(timeout=8)
    assert m.Mark.objects.get(enrollment=course['enrollments'][0], question=course['questions'][0]).value == Decimal(9)


def test_approval_commits_before_waiting_mark_save_rechecks_state(course):
    workflow = WorkflowService()
    oid = course['offering'].pk
    for section in course['sections']:
        workflow.submit_section(section.instructor_id, oid, section.pk)
    workflow.submit_course(course['users']['coordinator'].pk, oid)
    attempted = Event()
    before = list(m.Mark.objects.order_by('pk').values_list('pk', 'value'))
    with ThreadPoolExecutor(max_workers=1) as executor:
        with DjangoRepository().locked(oid):
            future = executor.submit(blocked_save, course, None, attempted)
            assert attempted.wait(3), 'Waiting writer never reached the offering lock'
            assert not future.done()
            workflow.approve(course['users']['department_head'].pk, oid)
        with pytest.raises(RuleViolation):
            future.result(timeout=8)
    assert m.Report.objects.get(offering_id=oid).state == 'approved'
    assert list(m.Mark.objects.order_by('pk').values_list('pk', 'value')) == before
