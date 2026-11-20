"""Populate the faculty template's native styling, artwork and formula blocks."""

from copy import copy, deepcopy
from collections.abc import Iterable
from openpyxl.worksheet.worksheet import Worksheet
from openpyxl.chart._chart import ChartBase
from openpyxl.chart import Reference
from openpyxl.chart.series import DataPoint

COLORS = [
    "5B9BD5",
    "ED7D31",
    "A5A5A5",
    "FFC000",
    "4472C4",
    "70AD47",
    "255E91",
    "9E480E",
    "636363",
    "997300",
    "264478",
]
KINDS = {
    "midterm": (10, "الاختبار الفصلي الأول"),
    "final": (22, "النهائي"),
    "quiz": (16, "اختبار قصير"),
    "assignment": (31, "التكاليف"),
    "oral": (16, "اختبار شفهي"),
}


def clone_row(
    source: Worksheet,
    sheet: Worksheet,
    origin: int,
    target: int,
    width: int,
    values: Iterable[object] = (),
) -> None:
    """Copy the customer's cell styles and row geometry without sample data."""
    sheet.row_dimensions[target].height = source.row_dimensions[origin].height
    sheet.row_dimensions[target].hidden = source.row_dimensions[origin].hidden
    for column in range(1, width + 1):
        original = source.cell(origin, min(column, 34))
        cell = sheet.cell(target, column)
        cell.font = copy(original.font)
        cell.fill = copy(original.fill)
        cell.border = copy(original.border)
        cell.number_format = original.number_format
        cell.protection = copy(original.protection)
        cell.alignment = copy(original.alignment)
    for column, value in enumerate(values, 1):
        cell = sheet.cell(target, column, value)
        if isinstance(value, str):
            cell.data_type = "s"


def formula(sheet: Worksheet, row: int, column: int, expression: str) -> None:
    """Set only application-generated formulas, keeping user text literal."""
    sheet.cell(row, column, expression)


def chart_copy(
    source: Worksheet,
    sheet: Worksheet,
    index: int,
    header: int,
    values: int,
    first: int,
    last: int,
    anchor: int,
) -> ChartBase | None:
    """Retain the template's chart appearance with exact, current ranges."""
    if last < first:
        return
    chart = deepcopy(source._charts[index])
    chart.series = []
    chart.visible_cells_only = False
    chart.add_data(
        Reference(sheet, min_col=first, max_col=last, min_row=values, max_row=values),
        from_rows=True,
    )
    chart.set_categories(
        Reference(sheet, min_col=first, max_col=last, min_row=header, max_row=header)
    )
    chart.series[0].data_points = [DataPoint(idx=i, spPr=None) for i in range(last - first + 1)]
    if chart.dLbls is not None:
        chart.dLbls.showVal = True
    for i, point in enumerate(chart.series[0].data_points):
        point.graphicalProperties.solidFill = COLORS[i % len(COLORS)]
    chart.anchor._from.row = anchor - 1
    chart.anchor.to.row = anchor + 14
    chart.anchor._from.col = 3
    chart.anchor.to.col = 14
    chart.anchor._from.colOff = 0
    chart.anchor.to.colOff = 0
    sheet.add_chart(chart)
    return chart
