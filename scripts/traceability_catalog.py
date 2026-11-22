"""Validate the unchanged use-case catalog and its tested scoring mappings."""

import json
from pathlib import Path
from scripts.traceability_sources import validate_source, validate_test_reference

ROOT = Path(__file__).resolve().parents[1]
QUALITY = ROOT / "docs/quality"


def validate_case_references(case: dict) -> None:
    """Check implementation declarations, named tests and review scope for one case."""
    for reference in case["sources"]:
        validate_source(reference)
    for reference in case["tests"]:
        validate_test_reference(reference)
    if case["status"] not in {"tested", "excluded"}:
        raise ValueError("Each case needs an explicit regression scope.")
    if case["status"] == "tested" and not case["tests"]:
        raise ValueError(f"Missing regression evidence: {case['name']}")
    validate_scoring_symbol(case)


def validate_scoring_symbol(case: dict) -> None:
    """Allow scoring aliases only for exact tested implementation declarations."""
    symbol = case["oodm_symbol"]
    if symbol and (
        case["status"] != "tested"
        or not any(
            item["kind"] in {"python", "javascript"} and item["symbol"] == symbol
            for item in case["sources"]
        )
    ):
        raise ValueError("Scored keywords must be exact, tested implementation symbols.")


def baseline_labels() -> list[str]:
    """Read the unchanged use-case labels independently of the selected mapping."""
    return [
        line.strip()
        for line in (QUALITY / "usecases-name-only.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]


def validated_cases() -> list[dict]:
    """Fail on stale symbols, missing test functions or changes to the baseline use-case list."""
    cases = json.loads((QUALITY / "use_cases.json").read_text(encoding="utf-8"))
    baseline = baseline_labels()
    if [row["name"] for row in cases] != baseline or len(set(baseline)) != 44:
        raise ValueError("Keep all 44 baseline use-case labels, in their original order.")
    extensions = json.loads((QUALITY / "use_cases_extensions.json").read_text(encoding="utf-8"))
    combined = cases + extensions
    if len({case["name"] for case in combined}) != len(combined):
        raise ValueError("Duplicate baseline or extension use-case label.")
    for case in combined:
        validate_case_references(case)
    return combined
