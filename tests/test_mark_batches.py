"""Pure batch boundaries retain atomic validation and MCQ response changes."""

from copy import deepcopy
from dataclasses import replace
from decimal import Decimal as D

import pytest

from domain.mark_batches import changed_marks
from domain.objects import MarkSpec
from tests.test_domain import example


def test_changed_response_is_retained_when_mcq_score_is_unchanged():
    group = example().groups[0]
    item = replace(group.items[0], answer_key="A")
    learner = replace(group.learners[0], marks={item.id: D(0)}, responses={item.id: "B"})
    group = replace(group, items=(item,), learners=(learner,))
    change = MarkSpec(learner.id, item.id, response="C")
    assert changed_marks(group, (change,)) == [replace(change, value=D(0))]
    assert changed_marks(group, (replace(change, response="B"),)) == []


@pytest.mark.parametrize(
    "invalid",
    [MarkSpec(999, 1, D(1)), MarkSpec(1, 999, D(1)), MarkSpec(1, 1, D(11)), MarkSpec(1, 1)],
)
def test_invalid_later_mark_does_not_mutate_earlier_student_data(invalid):
    group = example().groups[0]
    before = deepcopy(group)
    with pytest.raises(ValueError):
        changed_marks(group, (MarkSpec(2, 1, D(7)), invalid))
    assert group == before


def test_duplicate_cells_are_rejected_even_if_values_match():
    mark = MarkSpec(1, 1, D(8))
    with pytest.raises(ValueError, match="مكررة"):
        changed_marks(example().groups[0], (mark, mark))
