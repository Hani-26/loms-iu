"""Reviewed use-case mappings cannot silently drift away from code and tests."""

import json
from hashlib import sha256
from pathlib import Path

import pytest

from scripts.check_quality_traceability import (
    QUALITY,
    ROOT,
    declaration,
    mapped_input,
    references,
    validated_cases,
)


def test_quality_traceability_keeps_all_baseline_cases_and_excluded_scope():
    cases = validated_cases()
    assert len(cases) == 45
    assert sum(bool(row["oodm_symbol"]) for row in cases) == 41
    private = [row for row in cases if row["status"] == "excluded"]
    assert len(private) == 1 and private[0]["oodm_symbol"] is None
    assert (QUALITY / "usecases-mapped.txt").read_text(encoding="utf-8") == mapped_input(cases)
    assert (ROOT / "usecases.txt").read_text(encoding="utf-8") == mapped_input(cases)
    assert (ROOT / "docs/USE_CASE_TRACEABILITY.md").read_text(encoding="utf-8") == references(cases)


def test_traceability_rejects_a_nonexistent_implementation():
    with pytest.raises(ValueError, match="Missing declaration"):
        declaration(ROOT / "services/workflow.py", "WorkflowService.unimplemented")


def test_translation_catalogs_preserve_all_pre_refactor_message_pairs():
    expected = json.loads(Path("tests/fixtures/translation_catalog_hashes.json").read_text())
    baseline = json.loads(
        Path("tests/fixtures/pre_refactor_translations.json").read_text(encoding="utf-8")
    )
    for path in Path("presentation/catalogs").glob("*.json"):
        pairs = json.loads(path.read_text(encoding="utf-8"))
        original = baseline[path.stem]
        assert len(original) == expected[path.stem]["entries"]
        assert (
            sha256(json.dumps(original, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
            == expected[path.stem]["sha256"]
        )
        assert all(pairs.get(key) == value for key, value in original.items())
        assert all(isinstance(key, str) and isinstance(value, str) for key, value in pairs.items())
