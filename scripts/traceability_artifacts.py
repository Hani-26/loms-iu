"""Render the checked use-case scoring input and its human-readable matrix."""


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
