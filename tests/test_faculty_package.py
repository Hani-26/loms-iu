"""Workbook package regression: layout, formulas, charts and artwork stay intact."""

from dataclasses import replace
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from domain.objects import Group, Item, Learner, Objective, Snapshot
from services.faculty_template_export import render_template

FIXTURE = Path(__file__).parent / "fixtures" / "faculty_package_hashes.json"
CASES = ("mixed", "expanded", "no_students", "no_questions", "no_outcomes", "no_sections")


def export_case(case: str) -> dict:
    """Exercise native template boundaries with stable, non-database input."""
    count = 39 if case == "expanded" else 6
    outcomes = tuple(
        Objective(i, f"1.{i}", "نواتج التعلم", "knowledge", "P1", Decimal(80))
        for i in range(1, 19 if case == "expanded" else 4)
    )
    assessments = tuple(
        {"id": i, "kind": kind}
        for i, kind in enumerate(("midterm", "final", "quiz", "assignment", "oral"), 1)
    )
    items = tuple(
        Item(i, (i - 1) % 5 + 1, str(i), Decimal(10), (1, 2))
        for i in range(1, 15 if case == "expanded" else 11)
    )
    statuses = ("active", "withdrawn", "denied", "incomplete", "continuing", "active")
    students = tuple(
        Learner(
            i,
            f"00{i:04}",
            f"طالب {i}",
            statuses[i % 6],
            "A",
            {q.id: Decimal(i % 11) for q in items if (i + q.id) % 7},
        )
        for i in range(1, count + 1)
    )
    group = Group(1, "101", 1, False, students, items, assessments)
    if case == "no_students":
        group = replace(group, learners=())
    if case == "no_questions":
        group = replace(group, items=())
    snapshot = Snapshot(
        1,
        "حديث 471",
        1448,
        1,
        2,
        "draft",
        "1448-05-01",
        (group,),
        outcomes,
        {"course_title": "مصطلح الحديث"},
    )
    if case == "no_outcomes":
        snapshot = replace(snapshot, objectives=())
    if case == "no_sections":
        snapshot = replace(snapshot, groups=())
    return {"snapshot": snapshot, "report_names": {1: "أحمد الحارثي"}}


def package_hashes(content: bytes) -> dict[str, str]:
    """Ignore ZIP timestamps and core creation dates, but compare every other part."""
    with ZipFile(BytesIO(content)) as archive:
        return {
            name: sha256(archive.read(name)).hexdigest()
            for name in sorted(archive.namelist())
            if name != "docProps/core.xml"
        }


@pytest.mark.parametrize("case", CASES)
def test_faculty_package_preserved(case):
    expected = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert package_hashes(render_template(export_case(case))) == expected[case]
