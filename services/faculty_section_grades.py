"""Native faculty worksheet grades blocks."""

from decimal import Decimal
from domain.calculation import grade_table
from domain.outcome_levels import included_learners
from openpyxl.utils import get_column_letter as letter
from .faculty_section_context import SectionLayout
from .faculty_template_layout import KINDS, chart_copy, clone_row, formula


def write_grades(layout: SectionLayout) -> None:
    """Write grade/status counts, percentages, and chart."""
    for offset in range(5):
        clone_row(layout.source, layout.sheet, 125 + offset, layout.rows.grades_start + offset, 19)
    for coordinate, value in (("D", "عدد الطلاب"),):
        layout.sheet[f"{coordinate}{layout.rows.grades_start+2}"] = value
    layout.sheet.cell(layout.rows.grades_start + 4, 4, "النسبة المئوية")
    layout.sheet.cell(layout.rows.grades_start, 5, "الدرجات")
    layout.sheet.cell(layout.rows.grades_start, 14, "توزيع الحالات")
    layout.sheet.merge_cells(
        start_row=layout.rows.grades_start,
        end_row=layout.rows.grades_start,
        start_column=5,
        end_column=13,
    )
    layout.sheet.merge_cells(
        start_row=layout.rows.grades_start,
        end_row=layout.rows.grades_start,
        start_column=14,
        end_column=19,
    )
    labels = [
        "أ+",
        "أ",
        "ب+",
        "ب",
        "ج+",
        "ج",
        "د+",
        "د",
        "هـ",
        "محروم",
        "الحاضرون",
        "غير مكتمل",
        "ناجح",
        "راسب",
        "منسحب",
    ]
    rows = {r.label: r for r in grade_table(layout.students)}
    keys = [
        "A+",
        "A",
        "B+",
        "B",
        "C+",
        "C",
        "D+",
        "D",
        "F",
        "denied",
        "active",
        "incomplete",
        "pass",
        "fail",
        "withdrawn",
    ]
    grade_rows(layout, (labels, keys), rows)
    chart_copy(
        layout.source,
        layout.sheet,
        1,
        layout.rows.grades_start + 1,
        layout.rows.grades_start + 4,
        5,
        13,
        layout.rows.grades_start + 7,
    )


def write_mean(layout: SectionLayout) -> None:
    """Write the template overall mark average and letter grade."""
    mean_row = layout.rows.grades_start + 8
    clone_row(layout.source, layout.sheet, 133, mean_row, 19)
    layout.sheet.cell(mean_row - 1, 16, "المعدل الكلي للمقرر من الدرجات")
    if layout.students and layout.items:
        formula(
            layout.sheet,
            mean_row,
            17,
            f'=IFERROR(AVERAGE(D{layout.rows.total}:{letter(len(layout.students)+3)}{layout.rows.total})/SUM(C{layout.rows.start}:C{layout.rows.total-1})*100,"")',
        )
        expression = '"F"'
        for cutoff, grade in (
            (60, "D"),
            (65, "D+"),
            (70, "C"),
            (75, "C+"),
            (80, "B"),
            (85, "B+"),
            (90, "A"),
            (95, "A+"),
        ):
            expression = f'IF(Q{mean_row}>={cutoff},"{grade}",{expression})'
        formula(layout.sheet, mean_row, 16, f'=IF(Q{mean_row}="","",{expression})')


def grade_rows(layout: SectionLayout, columns: tuple, rows: dict) -> None:
    """Populate original grade/status columns and their vertically merged count cells."""
    labels, keys = columns
    for column, (label, key) in enumerate(zip(labels, keys), 5):
        layout.sheet.cell(layout.rows.grades_start + 1, column, label)
        grade = rows.get(key)
        count, percentage = grade_values(layout, grade, key)
        layout.sheet.cell(layout.rows.grades_start + 2, column, count)
        layout.sheet.cell(layout.rows.grades_start + 4, column, percentage)
        layout.sheet.merge_cells(
            start_row=layout.rows.grades_start + 2,
            end_row=layout.rows.grades_start + 3,
            start_column=column,
            end_column=column,
        )


def grade_values(layout: SectionLayout, grade, key: str) -> tuple:
    """Preserve the native attendance column's population and percentage denominator."""
    count = grade.count if grade else len(included_learners(layout.group))
    percentage = grade.percentage / 100 if grade and grade.percentage is not None else None
    if key == "active" and layout.students:
        percentage = Decimal(count) / Decimal(len(layout.students))
    return count, percentage
