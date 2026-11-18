"""Pure Python calculation and state tests for SRS 5.2/5.3 and DR3/4."""
from dataclasses import replace
from decimal import Decimal as D, localcontext, ROUND_DOWN
import pytest
from domain.calculation import auto_mark, compute, exam_total, grade_table, half_up, section_level, validate_mark, weighted_level
from domain.objects import Group, Item, Learner, Level, Objective, Snapshot
from domain.rules import RuleViolation, submission_blockers, transition


def example():
    """One linked question, two included learners, no framework objects."""
    item = Item(1, 1, "1", D(10), (1, 2))
    students = (Learner(1, "1", "أ", "active", "A", {1: D(8)}), Learner(2, "2", "ب", "active", "A", {1: D(9)}))
    group = Group(1, "7", 1, True, students, (item,), ({"id": 1, "kind": "midterm"}, {"id": 2, "kind": "final"}))
    objective = Objective(1, "1.1", "فهم", "knowledge", "P1", D(80))
    return Snapshot(1, "3020", 1447, 1, 2, "draft", "1447-09-15", (group,), (objective,), {})


@pytest.mark.parametrize("value,places,expected", [("44.5", 0, "45"), ("44.49", 0, "44"), ("4.35", 1, "4.4"), ("-2.5", 0, "-3"), ("80.5", 0, "81")])
def test_half_up(value, places, expected):
    assert half_up(D(value), places) == D(expected)


def test_weighted_course_level():
    assert weighted_level((Level(D(90), 1), Level(D(50), 3))) == D(60)
    assert weighted_level((Level(D(80), 1), Level(D(81), 1))) == D(81)
    assert weighted_level((Level(None, 0),)) is None
    assert weighted_level(()) is None


def test_multi_outcome_question_once_in_exam():
    snapshot = example()
    group = snapshot.groups[0]
    assert exam_total(group.learners[0], group.items * 2) == D(8)
    assert section_level(group, 1).actual == section_level(group, 2).actual == D(85)


@pytest.mark.parametrize("status,included", [("active", True), ("incomplete", True), ("continuing", True), ("withdrawn", False), ("denied", False)])
def test_excluded_statuses(status, included):
    group = example().groups[0]
    learner = replace(group.learners[0], status=status)
    result = section_level(replace(group, learners=(learner,)), 1)
    assert result.count == int(included)
    assert (result.actual is not None) == included


def test_missing_data_has_no_level():
    group = example().groups[0]
    assert section_level(replace(group, items=()), 1).actual is None
    assert section_level(replace(group, learners=()), 1).actual is None
    learner = replace(group.learners[0], marks={})
    assert section_level(replace(group, learners=(learner,)), 1).actual is None


def test_achieved_uses_rounded_course_level():
    snapshot = example()
    group = replace(snapshot.groups[0], learners=(replace(snapshot.groups[0].learners[0], marks={1: D("7.95")}),))
    result = compute(replace(snapshot, groups=(group,)))[0]
    assert result.actual == D(80) and result.achieved is True


def test_determinism_ignores_decimal_context():
    snapshot = example()
    expected = compute(snapshot)
    with localcontext() as context:
        context.prec, context.rounding = 6, ROUND_DOWN
        assert compute(snapshot) == expected
    assert compute(replace(snapshot, groups=tuple(reversed(snapshot.groups)))) == expected


def test_srs_sample_grade_denominators():
    students = tuple(Learner(i, str(i), "طالب", "active", "A" if i < 10 else "F") for i in range(22)) + (Learner(22, "22", "منسحب", "withdrawn"),)
    rows = {r.label: r for r in grade_table(students)}
    assert rows["A"].count == 10 and rows["A"].denominator == 22 and rows["A"].percentage == D(45)
    assert rows["withdrawn"].denominator == 23 and str(rows["withdrawn"].percentage) == "4.3"
    assert rows["pass"].percentage == D(45) and rows["fail"].percentage == D(55)


def test_grade_empty_denominator_and_statuses():
    rows = {r.label: r for r in grade_table((Learner(1, "1", "مستمر", "continuing", "A"),))}
    assert rows["A"].percentage is None
    assert str(rows["continuing"].percentage) == "100.0"


def test_blocking_rules_name_section_outcome_comment():
    snapshot = example()
    group = replace(snapshot.groups[0], learners=tuple(replace(s, marks={}) for s in snapshot.groups[0].learners))
    errors = "\n".join(submission_blockers(replace(snapshot, groups=(group,))))
    assert "7" in errors and "1.1" in errors and "لا توجد درجات" in errors
    objective = replace(snapshot.objectives[0], target=D(90))
    assert any("تعليق القياس" in e and "1.1" in e for e in submission_blockers(replace(snapshot, objectives=(objective,))))


@pytest.mark.parametrize("value,maximum", [("11", "10"), ("-1", "10"), ("NaN", "10"), ("0", "0"), ("1.001", "10"), ("Infinity", "10")])
def test_invalid_marks(value, maximum):
    with pytest.raises(ValueError):
        validate_mark(D(value), D(maximum))


def test_mcq_exact_key():
    item = replace(example().groups[0].items[0], answer_key="B")
    assert auto_mark(item, " B ") == D(10)
    assert auto_mark(item, "b") == D(0)
    assert auto_mark(item, "") == D(0)
    with pytest.raises(ValueError):
        auto_mark(replace(item, answer_key=""), "B")


def test_state_rules():
    state = transition("draft", "submit_section", "instructor")
    state = transition(state, "submit_course", "coordinator")
    state = transition(state, "approve", "department_head")
    assert transition(state, "reopen", "administrator", "Council authorized correction") == "draft"
    for event, role in (("reopen", "administrator"), ("approve", "coordinator")):
        with pytest.raises(RuleViolation):
            transition("approved", event, role)
