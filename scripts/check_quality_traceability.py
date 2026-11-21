"""Validate exact use-case symbols and regenerate the two reproducible scoring inputs.

The name-only input is retained unchanged. The mapped input uses OODM's supported
keyword syntax only for a declared implementation backed by regression references.
Framework-owned routes and the excluded professor workspace remain unmapped.
"""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
QUALITY = ROOT / "docs/quality"


def declaration(path: Path, symbol: str) -> ast.AST:
    """Resolve a real Python declaration, including class-qualified test methods."""
    node = ast.parse(path.read_text(encoding="utf-8"))
    for part in symbol.split("."):
        members = getattr(node, "body", ())
        node = next(
            (
                item
                for item in members
                if isinstance(item, (ast.ClassDef, ast.FunctionDef)) and item.name == part
            ),
            None,
        )
        if node is None:
            raise ValueError(f"Missing declaration: {path.relative_to(ROOT)}#{symbol}")
    return node


def source_path(reference: dict) -> Path:
    """Reject missing or out-of-project implementation/test references."""
    path = (ROOT / reference["path"]).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise ValueError(f"Invalid source path: {reference['path']}")
    return path


def validate_framework_route(tree: ast.Module, reference: dict) -> None:
    """Require the named route to use the declared imported framework handler."""
    routes = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "path"
        and any(
            item.arg == "name"
            and isinstance(item.value, ast.Constant)
            and item.value.value == reference["route_name"]
            for item in node.keywords
        )
    ]
    if len(routes) != 1 or len(routes[0].args) < 2:
        raise ValueError(f"Missing or ambiguous framework route: {reference['route_name']}")
    handler = routes[0].args[1]
    if isinstance(handler, ast.Call) and isinstance(handler.func, ast.Attribute):
        if handler.func.attr != "as_view":
            raise ValueError("Expected the framework class view factory.")
        handler = handler.func.value
    if ast.unparse(handler) != reference["symbol"]:
        raise ValueError(f"Framework route handler changed: {reference['route_name']}")
    root, *members = reference["symbol"].split(".")
    providers = [
        ".".join([node.module, alias.name, *members])
        for node in tree.body
        if isinstance(node, ast.ImportFrom) and node.module
        for alias in node.names
        if (alias.asname or alias.name) == root
    ]
    if providers != [reference["provider"]]:
        raise ValueError(f"Framework import changed: {reference['symbol']}")


def validate_source(reference: dict) -> None:
    """Check declared Python/JavaScript functions and externally supplied route bindings."""
    path = source_path(reference)
    symbol = reference["symbol"]
    kind = reference["kind"]
    if kind == "python":
        declaration(path, symbol)
    elif kind == "javascript":
        if not re.search(
            r"\bfunction\s+" + re.escape(symbol) + r"\s*\(", path.read_text(encoding="utf-8")
        ):
            raise ValueError(f"Missing JavaScript function: {symbol}")
    elif kind == "external-route":
        tree = ast.parse(path.read_text(encoding="utf-8"))
        validate_framework_route(tree, reference)
    else:
        raise ValueError(f"Unsupported reference kind: {kind}")


def validated_cases() -> list[dict]:
    """Fail on stale symbols, missing test functions or changes to the baseline use-case list."""
    cases = json.loads((QUALITY / "use_cases.json").read_text(encoding="utf-8"))
    baseline = [
        line.strip()
        for line in (QUALITY / "usecases-name-only.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]
    if [row["name"] for row in cases] != baseline or len(set(baseline)) != 44:
        raise ValueError("Keep all 44 baseline use-case labels, in their original order.")
    for case in cases:
        for reference in case["sources"]:
            validate_source(reference)
        for reference in case["tests"]:
            node = declaration(source_path(reference), reference["symbol"])
            if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
                raise ValueError("Regression evidence must name a real test function.")
        if case["status"] not in {"tested", "excluded"}:
            raise ValueError("Each case needs an explicit regression scope.")
        if case["status"] == "tested" and not case["tests"]:
            raise ValueError(f"Missing regression evidence: {case['name']}")
        symbol = case["oodm_symbol"]
        if symbol and (
            case["status"] != "tested"
            or not any(
                item["kind"] in {"python", "javascript"} and item["symbol"] == symbol
                for item in case["sources"]
            )
        ):
            raise ValueError("Scored keywords must be exact, tested implementation symbols.")
    return cases


def mapped_input(cases: list[dict]) -> str:
    """Keep every label; add exact source symbols only where validation permits."""
    return (
        "\n".join(
            row["name"] + (" | " + row["oodm_symbol"] if row["oodm_symbol"] else "")
            for row in cases
        )
        + "\n"
    )


def references(cases: list[dict]) -> str:
    """Produce a reviewable matrix without claiming source checks prove runtime behavior."""
    lines = [
        "# Use-case implementation references",
        "",
        ("The 44 labels are unchanged. Exact declarations and regression " "test names are"),
        ("checked by scripts/check_quality_traceability.py. Tests must " "still be executed;"),
        (
            "symbol existence alone does not prove behavior. The professor "
            "workspace remains excluded."
        ),
        "",
        ("Both OODM inputs are retained: usecases-name-only.txt reproduces " "the original"),
        (
            "name heuristic; usecases-mapped.txt uses documented, validated "
            "implementation symbols."
        ),
        ("Framework authentication/language/password routes and the " "excluded workspace remain"),
        (
            "unmapped. A higher mapped score reflects corrected traceability "
            "as well as code changes."
        ),
        "",
        "| Use case | Implementation | Regression evidence | Scope |",
        "| --- | --- | --- | --- |",
    ]
    for case in cases:
        sources = "; ".join(f"`{ref['path']}#{ref['symbol']}`" for ref in case["sources"])
        tests = "; ".join(f"`{ref['path']}#{ref['symbol']}`" for ref in case["tests"])
        scope = "Excluded by user" if case["status"] == "excluded" else "Regression referenced"
        lines.append(f"| {case['name']} | {sources} | {tests or 'Not run'} | {scope} |")
    return "\n".join(lines) + "\n"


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
