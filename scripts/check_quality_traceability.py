"""Validate exact use-case symbols and regenerate the two reproducible scoring inputs.

The name-only input is retained unchanged. The mapped input uses OODM's supported
keyword syntax only for a declared implementation backed by regression references.
Framework-owned routes and the excluded professor workspace remain unmapped.
"""

from __future__ import annotations
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
QUALITY = ROOT / "docs/quality"
from scripts.traceability_sources import (
    declaration,
    source_path,
    validate_source,
    validate_test_reference,
    validate_framework_route,
)
from scripts.traceability_catalog import validated_cases
from scripts.traceability_artifacts import mapped_input, references


def main() -> None:
    """Check committed artifacts, or regenerate them after reviewing source mappings."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    cases = validated_cases()
    artifacts = {
        ROOT / "usecases.txt": mapped_input(cases),
        QUALITY / "usecases-mapped.txt": mapped_input(cases),
        ROOT / "docs/USE_CASE_TRACEABILITY.md": references(cases),
    }
    for path, content in artifacts.items():
        if args.write:
            path.write_text(content, encoding="utf-8")
        elif path.read_text(encoding="utf-8") != content:
            raise ValueError(f"Stale generated traceability: {path.relative_to(ROOT)}")
    print(
        f"Validated {len(cases)} use cases; "
        f"{sum(bool(row['oodm_symbol']) for row in cases)} explicit scoring mappings."
    )


if __name__ == "__main__":
    main()
