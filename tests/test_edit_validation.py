"""Preserve outcome and mapped-grade invariants after extracting pure validation."""

from dataclasses import replace
from decimal import Decimal

import pytest

from domain.column_mapping import mapped_changes
from domain.outcomes import validate_outcome_fields, validate_outcome_identity
from domain.revisions import StaleEdit
from tests.test_domain import example


@pytest.mark.parametrize("target", ["NaN", "Infinity", "-0.01", "100.01", "80.001"])
def test_outcome_target_limits_survive_validation_extraction(target):
    outcome = replace(example().objectives[0], target=Decimal(target))
    with pytest.raises(ValueError):
        validate_outcome_fields(outcome, {"knowledge"})


@pytest.mark.parametrize("target", ["0", "100", "80.50"])
def test_outcome_target_boundaries_remain_allowed(target):
    validate_outcome_fields(replace(example().objectives[0], target=Decimal(target)), {"knowledge"})


def test_outcome_duplicate_foreign_id_and_stale_check_order_are_preserved():
    snapshot = example()
    outcome = snapshot.objectives[0]
    with pytest.raises(ValueError, match="رمز"):
        validate_outcome_identity(snapshot, replace(outcome, id=0), None)
    with pytest.raises(ValueError, match="لا ينتمي"):
        validate_outcome_identity(snapshot, replace(outcome, id=999), None)
    with pytest.raises(StaleEdit):
        validate_outcome_identity(snapshot, replace(outcome, id=999), "stale-revision")


def test_matching_grade_still_requests_explicit_override_and_blank_marks_stay_blank():
    group = example().groups[0]
    student = group.learners[0]
    rows = [["ID", "Mark", "Grade"], [student.number, "", student.letter_grade]]
    marks, grades = mapped_changes(group, rows, 0, {1: "1", 2: "grade"})
    assert marks == []
    assert grades == [
        {
            "enrollment": student.id,
            "student": student.number,
            "old": student.letter_grade,
            "value": student.letter_grade,
        }
    ]
    overridden = replace(group, learners=(replace(student, grade_override=True),))
    assert mapped_changes(overridden, rows, 0, {1: "1", 2: "grade"}) == ([], [])


def test_mapping_keeps_duplicate_students_invalid_even_when_their_cells_are_blank():
    group = example().groups[0]
    rows = [["ID", "Mark"], [group.learners[0].number, ""], [group.learners[0].number, ""]]
    with pytest.raises(ValueError, match="مكرر"):
        mapped_changes(group, rows, 0, {1: "1"})
