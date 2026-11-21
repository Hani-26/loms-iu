"""Keep deterministic Arabic fallback PDFs byte-identical during control-flow refactoring."""

from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path

import pytest
from reportlab import rl_config

from services.exporting import ExportService
from services.faculty_report import render_faculty_word
from services.report_pdf import render_pdf_fallback


def fallback_digest(course, case, monkeypatch):
    """Render stable report inputs with volatile PDF timestamps and IDs disabled."""
    monkeypatch.setattr(rl_config, "invariant", 1)
    service = ExportService()
    data = service.report(course["users"]["coordinator"].pk, course["offering"].pk)
    snapshot = data["snapshot"]
    data["report_names"] = service.repository.identity.report_names(
        {
            snapshot.coordinator_id,
            *(group.instructor_id for group in snapshot.groups),
        }
    )
    if case == "long_narrative":
        data["snapshot"] = replace(
            snapshot,
            narratives={
                **snapshot.narratives,
                "results": "تعليق على نتائج الطلاب وقياس نواتج التعلم. " * 40,
            },
        )
    return sha256(render_pdf_fallback(render_faculty_word(data))).hexdigest()


@pytest.mark.parametrize("case", ["normal", "long_narrative"])
def test_fallback_pdf_preserves_pre_refactor_bytes(course, case, monkeypatch):
    expected = json.loads(Path("tests/fixtures/fallback_pdf_hashes.json").read_text())
    assert fallback_digest(course, case, monkeypatch) == expected[case]
