"""Real storage dependencies can be substituted without touching a database."""

from unittest.mock import Mock
import ast
from pathlib import Path

from django.db.models import Manager

from repository.reports import ReportRepository
from repository.roster import RosterRepository
from scripts.reference_source import signature


def test_report_store_reads_and_dates_use_the_injected_manager():
    reports = Mock(spec=Manager)
    reports.values_list.return_value.get.return_value = 42
    repository = ReportRepository(reports=reports)
    assert repository.report_id(7) == 42
    reports.values_list.assert_called_once_with("id", flat=True)
    reports.values_list.return_value.get.assert_called_once_with(offering_id=7)
    repository.set_report_date(7, "1448-01-02")
    reports.filter.assert_called_once_with(offering_id=7)
    reports.filter.return_value.update.assert_called_once_with(hijri_date="1448-01-02")


def test_report_reopen_resets_signoff_before_setting_the_report_state():
    operations = Mock()
    reports, sections = Mock(spec=Manager), Mock(spec=Manager)
    operations.attach_mock(reports, "reports")
    operations.attach_mock(sections, "sections")
    ReportRepository(reports=reports, sections=sections).set_state(7, "draft")
    assert [call[0] for call in operations.mock_calls] == [
        "sections.filter",
        "sections.filter().update",
        "reports.filter",
        "reports.filter().update",
    ]
    sections.filter.return_value.update.assert_called_once_with(submitted=False)
    reports.filter.return_value.update.assert_called_once_with(state="draft")


def test_roster_identity_conflicts_keep_text_ids_and_do_not_expose_names():
    students = Mock(spec=Manager)
    students.filter.return_value.values_list.return_value = [("0007", "اسم محفوظ")]
    repository = RosterRepository(students=students)
    assert repository.roster_name_conflicts(
        [
            {"number": "0007", "name": "اسم مختلف", "status": "active"},
            {"number": "0008", "name": "طالب جديد", "status": "active"},
        ]
    ) == ["0007"]
    students.filter.assert_called_once_with(number__in=["0007", "0008"])


def test_roster_status_updates_only_status_on_the_injected_enrollment():
    enrollments = Mock(spec=Manager)
    enrollment = enrollments.get.return_value
    enrollment.letter_grade = "A"
    RosterRepository(enrollments=enrollments).set_enrollment_status(5, "withdrawn")
    enrollments.get.assert_called_once_with(pk=5)
    assert enrollment.status == "withdrawn"
    assert enrollment.letter_grade == "A"
    enrollment.full_clean.assert_called_once_with()
    enrollment.save.assert_called_once_with(update_fields=["status"])


def test_false_valued_store_is_not_replaced_with_default_database_access():
    class EmptyReportStore:
        def __bool__(self):
            return False

        def values_list(self, *fields, **options):
            return self

        def get(self, **identity):
            return 91

    assert ReportRepository(reports=EmptyReportStore()).report_id(7) == 91


def test_generated_constructor_reference_includes_keyword_only_storage_parameters():
    for module, expected in (
        ("reports", ("reports", "sections")),
        ("roster", ("students", "sections", "enrollments")),
    ):
        tree = ast.parse(Path(f"repository/{module}.py").read_text(encoding="utf-8"))
        constructor = next(
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef) and node.name == "__init__"
        )
        rendered = signature(constructor)
        for name in expected:
            assert f"{name}: Manager[" in rendered
