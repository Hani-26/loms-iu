"""Compose the native faculty worksheet from focused rendering blocks."""

from openpyxl.utils import get_column_letter as letter
from openpyxl.worksheet.worksheet import Worksheet
from .faculty_section_context import SectionLayout
from .faculty_section_marks import write_cover, write_marks, merge_assessment_labels
from .faculty_section_outcomes import write_links, write_balance, write_attainment
from .faculty_section_grades import write_grades, write_mean


def build_section(layout: SectionLayout) -> tuple[Worksheet, int, int]:
    """Compose the faculty blocks without changing their native cell positions."""
    write_cover(layout)
    write_marks(layout)
    write_links(layout)
    merge_assessment_labels(layout)
    write_balance(layout)
    write_attainment(layout)
    write_grades(layout)
    write_mean(layout)
    configure_print(layout)
    return layout.sheet, layout.rows.actual_row, layout.rows.grades_start


def configure_print(layout: SectionLayout) -> None:
    """Fit the actual worksheet width for printing."""
    layout.sheet.freeze_panes = None
    layout.sheet.print_area = f"A1:{letter(layout.width)}{layout.rows.grades_start + 23}"
    layout.sheet.page_setup.orientation = "landscape"
    layout.sheet.page_setup.fitToWidth = 1
    layout.sheet.page_setup.fitToHeight = 0
