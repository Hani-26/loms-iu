"""NFR1-2 reproducible full-screen timing at 30 sections and 2,000 students."""
from time import perf_counter
import json
from pathlib import Path
import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from repository import models as m
from services.provisioning import ProvisionService


@pytest.mark.django_db
def test_report_30_sections_2000_students(client):
    """Include session/auth, ORM graph load, Decimal calculations and template rendering."""
    offering_id = ProvisionService().seed(30, 2000, "Timing!Course#1447")
    offering = m.CourseOffering.objects.get(pk=offering_id)
    assert m.Section.objects.filter(offering=offering).count() == 30
    assert m.Enrollment.objects.filter(section__offering=offering).count() == 2000
    client.force_login(offering.coordinator)
    durations, query_counts = [], []
    for _ in range(3):
        with CaptureQueriesContext(connection) as queries:
            start = perf_counter()
            response = client.get(f"/courses/{offering_id}/")
            durations.append(perf_counter() - start)
        query_counts.append(len(queries))
        assert response.status_code == 200
        assert b"2000" in response.content
    result = {"sections": 30, "students": 2000, "questions": 180, "marks": 12000, "database": connection.vendor, "seconds": durations, "query_counts": query_counts, "budget_seconds": 10, "scope": "Django test-client complete HTTP render; excludes network/browser paint"}
    Path("docs/PERFORMANCE.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    assert max(durations) < 10, result
    assert max(query_counts) <= 25, result
