"""Domain lookup and grade-command behavior after responsibility extraction."""

from dataclasses import replace
from decimal import Decimal as D

import pytest

from domain.grade_updates import planned_grades
from domain.mark_import import HEADERS, inspect_marks
from domain.objects import GradeUpdate
from tests.test_domain import example


def test_domain_lookups_stay_inside_the_supplied_aggregate():
    snapshot = example()
    group = snapshot.groups[0]
    assert group.learner(1) == group.learners[0]
    assert group.learner(999) is None
    assert group.question(1) == group.items[0]
    assert group.question(None) is None
    assert snapshot.outcome(1) == snapshot.objectives[0]
    assert snapshot.outcome(999) is None
    assert group.assessment_kinds() == {1: "midterm", 2: "final"}


def test_mark_completeness_distinguishes_zero_missing_and_no_configured_questions():
    group = example().groups[0]
    learner = replace(group.learners[0], marks={1: D(0)})
    assert learner.has_marks_for(group.items)
    assert learner.has_marks_for(())
    assert not replace(learner, marks={}).has_marks_for(group.items)


def test_empty_draft_policy_rejects_each_setup_source_independently():
    snapshot = example()
    empty = replace(snapshot, objectives=(), groups=())
    assert empty.is_empty_draft()
    assert not replace(empty, state="approved").is_empty_draft()
    assert not replace(empty, objectives=snapshot.objectives).is_empty_draft()
    assert not replace(empty, groups=snapshot.groups).is_empty_draft()


def test_grade_plan_retains_explicit_override_and_restores_automatic_grade():
    group = example().groups[0]
    learner = replace(group.learners[0], letter_grade="B", grade_override=False)
    group = replace(group, learners=(learner,))
    assert planned_grades(group, {learner.id: "B"}) == [GradeUpdate(learner, "B", True)]
    assert planned_grades(group, {learner.id: "auto"}) == []
    overridden = replace(learner, grade_override=True)
    assert planned_grades(replace(group, learners=(overridden,)), {learner.id: "auto"}) == [
        GradeUpdate(overridden, "B", False)
    ]


@pytest.mark.parametrize("grades", [{1: "A", 999: "B"}, {1: "A", 2: "INVALID"}])
def test_invalid_grade_plan_preserves_all_source_enrollments(grades):
    group = example().groups[0]
    before = tuple((s.letter_grade, s.grade_override) for s in group.learners)
    with pytest.raises(ValueError):
        planned_grades(group, grades)
    assert tuple((s.letter_grade, s.grade_override) for s in group.learners) == before


def test_import_plan_keeps_duplicate_blank_cell_detection_and_unchanged_marks():
    group = example().groups[0]
    assert inspect_marks(group, [HEADERS, ("1", "1", "8")]) == []
    with pytest.raises(ValueError, match="duplicated"):
        inspect_marks(group, [HEADERS, ("1", "1", ""), ("1", "1", "")])
