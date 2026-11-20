"""Focused repositories retain graph bounds and one cross-repository transaction."""

from decimal import Decimal

import pytest

from repository.access import DjangoRepository
from repository import models as m


def test_repository_graph_is_detached_and_bounded(course, django_assert_num_queries):
    repository = DjangoRepository()
    with django_assert_num_queries(9):
        snapshot = repository.snapshots.snapshot(course["offering"].pk)
    with django_assert_num_queries(0):
        assert len(snapshot["groups"]) == 2
        learner = snapshot["groups"][0]["learners"][0]
        assert learner["number"] == "S1"
        assert learner["marks"][course["questions"][0].pk] == Decimal(8)
        assert snapshot["objectives"][0]["target"] == Decimal(80)


def test_focused_repository_writes_rollback_together(course):
    repository = DjangoRepository()
    offering = course["offering"].pk
    before = repository.snapshots.snapshot(offering)
    learner = course["enrollments"][0].pk
    question = course["questions"][0].pk
    with pytest.raises(RuntimeError, match="downstream failure"):
        with repository.locked(offering):
            repository.teaching.put(
                "mark", {"value": Decimal(9)}, {"enrollment_id": learner, "question_id": question}
            )
            repository.teaching.set_grade(learner, "A+", override=True)
            repository.roster.set_enrollment_status(learner, "withdrawn")
            repository.reports.set_state(offering, "section_submitted", course["sections"][0].pk)
            repository.outcomes.save_results(
                offering,
                [{"id": course["outcome"].pk, "actual": Decimal(90), "achieved": True}],
                [],
            )
            repository.audit.audit(
                course["users"]["instructor"].pk,
                offering,
                {
                    "entity": "enrollment",
                    "entity_id": learner,
                    "field": "status",
                    "previous": "active",
                    "current": "withdrawn",
                },
            )
            raise RuntimeError("downstream failure")
    assert repository.snapshots.snapshot(offering) == before
    assert not m.AuditEntry.objects.filter(offering_id=offering).exists()
    assert m.Outcome.objects.get(pk=course["outcome"].pk).actual is None
