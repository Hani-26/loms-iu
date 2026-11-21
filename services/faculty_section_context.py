"""Immutable worksheet inputs and row geometry for the native faculty template."""

from dataclasses import dataclass, field
from openpyxl.worksheet.worksheet import Worksheet
from domain.objects import Group, Snapshot, Item, Learner, Objective


@dataclass(frozen=True)
class SectionRows:
    """Calculate native block boundaries once from the actual question count."""

    start: int
    total: int
    mapping_header: int
    balance_header: int
    attainment_header: int
    actual_row: int
    grades_start: int

    @classmethod
    def for_questions(cls, count: int) -> "SectionRows":
        """Preserve the faculty template's gaps and chart clearance."""
        start = 10
        total = start + count
        mapping = total + 3
        balance = mapping + count + 3
        attainment = balance + count + 3
        actual = attainment + count + 1
        return cls(start, total, mapping, balance, attainment, actual, actual + 22)


@dataclass(frozen=True)
class SectionLayout:
    """Immutable worksheet projection; calculate shared inputs only once."""

    sheet: Worksheet
    source: Worksheet
    snapshot: Snapshot
    group: Group
    names: dict[int, str]
    images: list[tuple[bytes, object]]
    students: tuple[Learner, ...] = field(init=False)
    outcomes: tuple[Objective, ...] = field(init=False)
    items: tuple[Item, ...] = field(init=False)
    kinds: dict[int, str] = field(init=False)
    rows: SectionRows = field(init=False)
    width: int = field(init=False)

    def __post_init__(self) -> None:
        """Resolve one ordered question index and one geometry for every block."""
        items = assessment_ordered_items(self.group)
        values = {
            "students": self.group.learners,
            "outcomes": self.snapshot.objectives,
            "items": items,
            "kinds": self.group.assessment_kinds(),
            "rows": SectionRows.for_questions(len(items)),
            "width": max(19, len(self.group.learners) + 3, len(self.snapshot.objectives) + 3),
        }
        for name, value in values.items():
            object.__setattr__(self, name, value)


def assessment_ordered_items(group: Group) -> tuple[Item, ...]:
    """Retain source assessment order and within-assessment question order exactly."""
    by_assessment = {}
    for item in group.items:
        by_assessment.setdefault(item.assessment_id, []).append(item)
    items = tuple(item for exam in group.assessments for item in by_assessment.get(exam["id"], ()))
    return items
