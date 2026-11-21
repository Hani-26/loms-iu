"""Concurrent instructor writes and full report HTTP renders at the SRS dataset size."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import json
import sys
from pathlib import Path
from threading import Barrier
from time import perf_counter

import pytest
from django.contrib.auth import get_user_model
from django.db import connection, connections
from django.test import Client
from django.test.utils import CaptureQueriesContext

from domain.objects import MarkSpec
from domain.revisions import section_revision
from repository import models as m
from services.assignments import AssignmentService
from services.provisioning import ProvisionService
from services.reports import ReportService
from services.roster import ImportService
from services.teaching import TeachingService
from services.workflow import WorkflowService


@pytest.mark.django_db(transaction=True)
@pytest.mark.skipif(
    connection.vendor != "postgresql", reason="Concurrent production database workload"
)
def test_four_instructors_write_while_four_readers_render_2000_student_report():
    oid = ProvisionService().seed(30, 2000, "Concurrent!Course1448")
    offering = m.CourseOffering.objects.get(pk=oid)
    sections = list(m.Section.objects.filter(offering_id=oid).order_by("pk"))
    admin = get_user_model().objects.get(username="administrator")
    instructors = []
    assignments = {section.pk: section.instructor_id for section in sections}
    for index, section in enumerate(sections[:4]):
        teacher = get_user_model().objects.create_user(username=f"concurrent-{index}")
        m.UserRole.objects.create(user=teacher, role="instructor")
        instructors.append(teacher.pk)
        assignments[section.pk] = teacher.pk
    AssignmentService().save(admin.pk, oid, offering.coordinator_id, assignments)
    old_marks = dict(m.Mark.objects.values_list("pk", "value"))
    barrier = Barrier(8)

    def reader():
        try:
            client = Client()
            client.force_login(get_user_model().objects.get(pk=offering.coordinator_id))
            barrier.wait(timeout=10)
            timings, counts = [], []
            for _ in range(3):
                with CaptureQueriesContext(connection) as queries:
                    start = perf_counter()
                    response = client.get(f"/courses/{oid}/")
                    timings.append(perf_counter() - start)
                counts.append(len(queries))
                assert response.status_code == 200
                assert response.context is not None
                assert response.context["started"] >= 2000
            return {"kind": "reader", "seconds": timings, "queries": counts}
        finally:
            connections.close_all()

    def writer(index):
        try:
            section, teacher = sections[index], instructors[index]
            current = ReportService().snapshot(oid)
            group = next(g for g in current.groups if g.id == section.pk)
            first = group.learners[0]
            new_number = f"LOAD-{index}"
            content = (
                "number,name,status\n"
                + f"{first.number},{first.name},withdrawn\n"
                + f"{new_number},طالب اختبار متزامن {index},active\n"
            ).encode("utf-8")
            barrier.wait(timeout=10)
            start = perf_counter()
            actions = {}

            def measure(name, command):
                beginning = perf_counter()
                result = command()
                actions[name] = perf_counter() - beginning
                return result

            roster = ImportService()
            preview = measure(
                "roster_preview",
                lambda: roster.preview(teacher, oid, section.pk, "load.csv", content),
            )
            assert (
                measure("roster_confirm", lambda: roster.confirm(teacher, oid, section.pk, preview))
                == 2
            )
            current = ReportService().snapshot(oid)
            group = next(g for g in current.groups if g.id == section.pk)
            added = next(s for s in group.learners if s.number == new_number)
            measure(
                "mark_save",
                lambda: TeachingService().save_marks(
                    teacher,
                    oid,
                    section.pk,
                    tuple(MarkSpec(added.id, q.id, Decimal(8)) for q in group.items),
                    expected_revision=section_revision(group),
                ),
            )
            current = ReportService().snapshot(oid)
            group = next(g for g in current.groups if g.id == section.pk)
            measure(
                "grade_save",
                lambda: TeachingService().save_grades(
                    teacher,
                    oid,
                    section.pk,
                    {added.id: "B"},
                    expected_revision=section_revision(group),
                ),
            )
            measure(
                "section_submit", lambda: WorkflowService().submit_section(teacher, oid, section.pk)
            )
            return {
                "kind": "writer",
                "section": section.pk,
                "seconds": perf_counter() - start,
                "actions_seconds": actions,
            }
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(reader) for _ in range(4)]
        futures += [pool.submit(writer, i) for i in range(4)]
        rows = [future.result(timeout=90) for future in futures]
    durations = [value for row in rows if row["kind"] == "reader" for value in row["seconds"]]
    report = {
        "database": "postgresql",
        "tracing_enabled": sys.gettrace() is not None,
        "sections": 30,
        "initial_students": 2000,
        "concurrent_readers": 4,
        "concurrent_instructors": 4,
        "scope": "Django full HTTP render with concurrent roster preview/confirm, mark/grade saves and section submission; excludes network and browser paint",
        "results": rows,
        "maximum_report_seconds": max(durations),
        "final_students": m.Enrollment.objects.filter(section__offering_id=oid).count(),
    }
    Path("docs/CONCURRENT_PERFORMANCE.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    assert max(durations) < 10, report
    assert all(
        count <= 25 for row in rows if row["kind"] == "reader" for count in row["queries"]
    ), report
    assert report["final_students"] == 2004
    assert (
        m.Section.objects.filter(pk__in=[s.pk for s in sections[:4]], submitted=True).count() == 4
    )
    assert dict(m.Mark.objects.filter(pk__in=old_marks).values_list("pk", "value")) == old_marks
    assert (
        m.Enrollment.objects.filter(
            student__number__startswith="LOAD-", grade_override=True, letter_grade="B"
        ).count()
        == 4
    )
    assert m.AuditEntry.objects.filter(field="status", current="withdrawn").count() == 4
