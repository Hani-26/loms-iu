"""Join reviewed use-case references to actual pytest JUnit results.

This evidence report supplements OODM. It does not replace OODM metrics or claim
that passing referenced tests prove every path in a composite user workflow.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from html import escape
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.check_quality_traceability import validated_cases


def junit_results(path: Path) -> dict[tuple[str, str], list[str]]:
    """Retain every parameterized result; failures or skips cannot hide behind a pass."""
    results = defaultdict(list)
    for test in ElementTree.parse(path).iter("testcase"):
        name = test.get("name", "").split("[", 1)[0]
        state = "passed"
        if test.find("failure") is not None or test.find("error") is not None:
            state = "failed"
        elif test.find("skipped") is not None:
            state = "skipped"
        results[(test.get("classname", ""), name)].append(state)
    return dict(results)


def test_evidence(reference: dict, results: dict) -> dict:
    """Match exact pytest module/class/method names rather than loose name substrings."""
    module = ".".join(Path(reference["path"]).with_suffix("").parts)
    *classes, name = reference["symbol"].split(".")
    owner = ".".join([module, *classes])
    states = results.get((owner, name), [])
    status = "not run"
    if states:
        status = "failed" if "failed" in states else "skipped" if "skipped" in states else "passed"
    return {**reference, "status": status, "parameterized_results": len(states)}


def use_case_results(cases: list[dict], results: dict) -> dict:
    """Require all referenced tests to pass; keep excluded use cases in the denominator."""
    rows = []
    rows = [case_evidence(case, results) for case in cases]
    counts = Counter(row["status"] for row in rows)
    return {
        "measure": "Use cases whose referenced regression tests all passed",
        "limitation": "A passed reference does not prove every branch or browser interaction.",
        "total": len(rows),
        "passed_references": counts["passed"],
        "excluded": counts["excluded"],
        "incomplete": counts["incomplete"],
        "cases": rows,
    }


def html_report(report: dict) -> str:
    """Render a standalone evidence matrix clearly distinguished from the OODM report."""
    rows = []
    for case in report["cases"]:
        tests = (
            "<br>".join(
                escape(f"{item['path']}#{item['symbol']} — {item['status']}")
                for item in case["tests"]
            )
            or "Excluded by user request"
        )
        sources = "<br>".join(
            escape(f"{item['path']}#{item['symbol']}") for item in case["sources"]
        )
        rows.append(
            f"<tr><td>{escape(case['name'])}</td><td>{escape(case['status'])}</td>"
            f"<td>{sources}</td><td>{tests}</td></tr>"
        )
    return """<!doctype html><html lang="en"><meta charset="utf-8">
<title>LOMS use case regression evidence</title>
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:1450px;margin:36px auto;padding:0 24px;
color:#18352f}h1{font-size:30px}table{border-collapse:collapse;width:100%;font-size:13px}
th,td{border:1px solid #d9e3df;padding:12px;text-align:left;vertical-align:top;
overflow-wrap:anywhere}th{background:#183f36;color:white}tr:nth-child(even){background:#f3f7f5}
.summary{font-size:23px;font-weight:650}.note{max-width:900px}</style>
<h1>LOMS use case regression evidence</h1>""" + (
        f"<p class=summary>{report['passed_references']} of {report['total']} use cases have "
        f"passing referenced tests. {report['excluded']} excluded; "
        f"{report['incomplete']} incomplete.</p>"
        "<p class=note>This supplements the native OODM report. Its name-only and mapped "
        "use-case metrics are unchanged. Three framework-owned handlers are verified through "
        "their actual routes and HTTP behavior. The professor workspace remains excluded.</p>"
        f"<p class=note>{escape(report['limitation'])}</p>"
        "<table><thead><tr><th>Use case</th><th>Evidence status</th>"
        "<th>Implementation references</th><th>Executed regression references</th></tr></thead>"
        "<tbody>" + "".join(rows) + "</tbody></table></html>"
    )


def main() -> None:
    """Write HTML/JSON evidence and fail the gate for any non-excluded missing result."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--junit", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="Output basename")
    args = parser.parse_args()
    report = use_case_results(validated_cases(), junit_results(args.junit))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.with_suffix(".json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    args.output.with_suffix(".html").write_text(html_report(report), encoding="utf-8")
    print(
        f"{report['passed_references']}/{report['total']} have passing references; "
        f"{report['excluded']} excluded; {report['incomplete']} incomplete."
    )
    if report["incomplete"]:
        raise SystemExit(1)


def case_evidence(case: dict, results: dict) -> dict:
    """Keep excluded scope explicit and require all referenced parametrizations to pass."""
    tests = [test_evidence(reference, results) for reference in case["tests"]]
    if case["status"] == "excluded":
        status = "excluded"
    else:
        status = "passed" if tests and all(t["status"] == "passed" for t in tests) else "incomplete"
    return {"name": case["name"], "status": status, "sources": case["sources"], "tests": tests}


if __name__ == "__main__":
    main()
