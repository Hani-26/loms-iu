"""Native faculty worksheet outcomes blocks."""

from openpyxl.utils import get_column_letter as letter
from .faculty_section_context import SectionLayout
from .faculty_template_layout import KINDS, chart_copy, clone_row, formula


def write_links(layout: SectionLayout) -> None:
    """Write the complete question/outcome link matrix."""
    clone_row(
        layout.source,
        layout.sheet,
        34,
        layout.rows.mapping_header - 1,
        len(layout.outcomes) + 3,
        ["نواتج التعلم"],
    )
    layout.sheet.merge_cells(
        start_row=layout.rows.mapping_header - 1,
        end_row=layout.rows.mapping_header - 1,
        start_column=1,
        end_column=max(3, len(layout.outcomes) + 3),
    )
    clone_row(
        layout.source,
        layout.sheet,
        35,
        layout.rows.mapping_header,
        len(layout.outcomes) + 3,
        ["الاختبار", "السؤال", None, *(o.code for o in layout.outcomes)],
    )
    for offset, item in enumerate(layout.items):
        style, label = KINDS[layout.kinds[item.assessment_id]]
        clone_row(
            layout.source,
            layout.sheet,
            style + 26,
            layout.rows.mapping_header + offset + 1,
            len(layout.outcomes) + 3,
            [label, item.number, None, *(int(o.id in item.outcome_ids) for o in layout.outcomes)],
        )


def write_balance(layout: SectionLayout) -> None:
    """Write the native faculty question-balance formulas."""
    clone_row(
        layout.source,
        layout.sheet,
        60,
        layout.rows.balance_header - 1,
        max(3, len(layout.students) + 3),
        ["ميزان الأسئلة"],
    )
    layout.sheet.merge_cells(
        start_row=layout.rows.balance_header - 1,
        end_row=layout.rows.balance_header - 1,
        start_column=1,
        end_column=max(3, len(layout.students) + 3),
    )
    clone_row(
        layout.source,
        layout.sheet,
        61,
        layout.rows.balance_header,
        len(layout.students) + 3,
        ["Exam", "Questions", None, *(s.number for s in layout.students)],
    )
    for offset, item in enumerate(layout.items):
        row, mark_row = layout.rows.balance_header + offset + 1, layout.rows.start + offset
        style, label = KINDS[layout.kinds[item.assessment_id]]
        clone_row(
            layout.source, layout.sheet, 62, row, len(layout.students) + 3, [label, item.number]
        )
        for column, student in enumerate(layout.students, 4):
            col = letter(column)
            expression = balance_expression(col, mark_row)
            formula(layout.sheet, row, column, f'=IF({col}{mark_row}="","",{expression})')


def write_attainment(layout: SectionLayout) -> None:
    """Write template attainment formulas and their chart."""
    clone_row(
        layout.source,
        layout.sheet,
        82,
        layout.rows.attainment_header - 1,
        len(layout.outcomes) + 3,
        ["نسبة تحقق نواتج التعلم"],
    )
    layout.sheet.merge_cells(
        start_row=layout.rows.attainment_header - 1,
        end_row=layout.rows.attainment_header - 1,
        start_column=1,
        end_column=max(3, len(layout.outcomes) + 3),
    )
    clone_row(
        layout.source,
        layout.sheet,
        83,
        layout.rows.attainment_header,
        len(layout.outcomes) + 3,
        ["Exam", "Questions", None, *(o.code for o in layout.outcomes)],
    )
    attainment_rows(layout)
    attainment_average(layout)
    chart_copy(
        layout.source,
        layout.sheet,
        0,
        layout.rows.attainment_header,
        layout.rows.actual_row,
        4,
        len(layout.outcomes) + 3,
        layout.rows.actual_row + 2,
    )


def attainment_rows(layout: SectionLayout) -> None:
    """Populate each question's linked outcome contribution using included-student columns."""
    included = included_columns(layout.students)
    for offset, item in enumerate(layout.items):
        attainment_row(layout, offset, included)


def attainment_average(layout: SectionLayout) -> None:
    """Write the faculty template's final outcome average row without changing its formula."""
    clone_row(
        layout.source,
        layout.sheet,
        103,
        layout.rows.actual_row,
        len(layout.outcomes) + 3,
        [None, None, "Average"],
    )
    for column in range(4, len(layout.outcomes) + 4):
        col = letter(column)
        if layout.items:
            formula(
                layout.sheet,
                layout.rows.actual_row,
                column,
                f'=IFERROR(AVERAGEIF({col}{layout.rows.attainment_header+1}:{col}{layout.rows.actual_row-1},">0"),"")',
            )


def balance_expression(col: str, mark_row: int) -> str:
    """Build the supplied faculty five-point nested formula in its original boundary order."""
    expression = "0"
    for boundary, score in (("0.2", 1), ("0.6", 2), ("0.7", 3), ("0.8", 4), ("0.9", 5)):
        expression = f"IF({col}{mark_row}/$C{mark_row}>={boundary},{score},{expression})"
    return expression


def included_columns(students: tuple) -> list[str]:
    """Select native worksheet columns for included students while retaining roster order."""
    included = [
        letter(c) for c, s in enumerate(students, 4) if s.status not in {"withdrawn", "denied"}
    ]

    return included


def attainment_row(layout: SectionLayout, offset: int, included: list[str]) -> None:
    """Write one question contribution and its outcome-link formulas without unused cells."""
    item = layout.items[offset]
    row, balance = (
        layout.rows.attainment_header + offset + 1,
        layout.rows.balance_header + offset + 1,
    )
    clone_row(
        layout.source,
        layout.sheet,
        84,
        row,
        len(layout.outcomes) + 3,
        [KINDS[layout.kinds[item.assessment_id]][1], item.number],
    )
    if included:
        refs = ",".join(f"{col}{balance}" for col in included)
        formula(layout.sheet, row, 3, f'=IF(COUNT({refs})={len(included)},SUM({refs})/(5*$J$2),"")')
    for column in range(4, len(layout.outcomes) + 4):
        col = letter(column)
        formula(
            layout.sheet,
            row,
            column,
            f"=IF({col}{layout.rows.mapping_header+offset+1},$C{row},0)",
        )
