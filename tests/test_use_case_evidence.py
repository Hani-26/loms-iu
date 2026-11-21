"""Evidence gates reject unused bindings, skipped tests and missing execution results."""

import ast

import pytest

from scripts.check_quality_traceability import validate_framework_route
from scripts import use_case_evidence as evidence


def test_framework_reference_must_be_the_actual_route_handler():
    reference = {
        "route_name": "login",
        "symbol": "auth.LoginView",
        "provider": "django.contrib.auth.views.LoginView",
    }
    wrong_route = ast.parse(
        """
from django.contrib.auth import views as auth
unused = auth.LoginView
urlpatterns = [path("accounts/login/", auth.PasswordChangeView.as_view(), name="login")]
"""
    )
    with pytest.raises(ValueError, match="handler changed"):
        validate_framework_route(wrong_route, reference)
    correct = ast.parse(
        """
from django.contrib.auth import views as auth
urlpatterns = [path("accounts/login/", auth.LoginView.as_view(), name="login")]
"""
    )
    validate_framework_route(correct, reference)
    with pytest.raises(ValueError, match="import changed"):
        validate_framework_route(correct, {**reference, "provider": "unrelated.LoginView"})


def test_junit_evidence_requires_every_parameterized_result_to_pass(tmp_path):
    junit = tmp_path / "results.xml"
    junit.write_text(
        """<testsuites><testsuite>
<testcase classname="tests.sample" name="test_route[en]"/>
<testcase classname="tests.sample" name="test_route[ar]"><failure/></testcase>
<testcase classname="tests.sample" name="test_skip"><skipped/></testcase>
<testcase classname="tests.sample.Example" name="test_good"/>
</testsuite></testsuites>"""
    )
    results = evidence.junit_results(junit)
    reference = {"path": "tests/sample.py", "symbol": "test_route"}
    row = evidence.test_evidence(reference, results)
    assert row["status"] == "failed" and row["parameterized_results"] == 2
    assert (
        evidence.test_evidence({**reference, "symbol": "test_skip"}, results)["status"] == "skipped"
    )
    assert (
        evidence.test_evidence({**reference, "symbol": "Example.test_good"}, results)["status"]
        == "passed"
    )
    assert (
        evidence.test_evidence({**reference, "symbol": "test_missing"}, results)["status"]
        == "not run"
    )


def test_excluded_cases_stay_visible_and_missing_tests_do_not_count_as_passed():
    reference = {"path": "tests/example.py", "symbol": "test_example"}
    base = {"name": "Example", "sources": [], "tests": [reference], "status": "tested"}
    cases = [base, {**base, "name": "Private workspace", "tests": [], "status": "excluded"}]
    absent = evidence.use_case_results(cases, {})
    assert (absent["passed_references"], absent["incomplete"], absent["excluded"]) == (0, 1, 1)
    passed = evidence.use_case_results(cases, {("tests.example", "test_example"): ["passed"]})
    assert (passed["passed_references"], passed["total"], passed["excluded"]) == (1, 2, 1)
    assert "does not prove every branch" in evidence.html_report(passed)
