"""Course overview tables referencing the rendered faculty section sheets."""

from copy import copy
from dataclasses import dataclass, field

from openpyxl.utils import get_column_letter as letter
from openpyxl.worksheet.worksheet import Worksheet

from domain.objects import Snapshot
from .faculty_template_layout import chart_copy, clone_row, formula


@dataclass(frozen=True)
class OverviewLayout:
    """Cross-sheet references and summary geometry derived from current sections."""

    overview: Worksheet
    summary_source: Worksheet
    snapshot: Snapshot
    sections: list[tuple[Worksheet, int, int]]

    average_row: int = field(init=False)
    count_row: int = field(init=False)
    means_header: int = field(init=False)
    header: int = field(init=False)
    outcome_mean: int = field(init=False)

    def __post_init__(self) -> None:
        """Resolve cross-sheet block coordinates once for the actual sections."""
        average = len(self.sections) + 3
        count = average + 2
        means = count + 3
        header = max(count + 21, means + len(self.sections) + 4)
        positions = {
            "average_row": average,
            "count_row": count,
            "means_header": means,
            "header": header,
            "outcome_mean": header + len(self.sections) + 1,
        }
        for name, value in positions.items():
            object.__setattr__(self, name, value)


def write_overview(layout: OverviewLayout) -> None:
    """Compose course summaries, then apply the faculty print geometry."""
    write_grade_rows(layout)
    write_grade_averages(layout)
    write_section_means(layout)
    write_outcome_rows(layout)
    write_outcome_averages(layout)
    configure_overview(layout)


def write_grade_rows(layout: OverviewLayout) -> None:
    """Copy native styles and reference each section grade distribution."""
    for column in range(1, 21):
        layout.overview.column_dimensions[letter(column)].width = (
            layout.summary_source.column_dimensions[letter(column)].width
        )
    clone_row(
        layout.summary_source,
        layout.overview,
        2,
        2,
        17,
        [
            None,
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
            "الشُعب",
        ],
    )
    for offset, ((sheet, actual, grades), group) in enumerate(
        zip(layout.sections, layout.snapshot.groups), 3
    ):
        clone_row(layout.summary_source, layout.overview, 3, offset, 17)
        layout.overview.cell(offset, 17, f"الشعبة {group.number}")
        for column in range(2, 17):
            formula(
                layout.overview, offset, column, f"='{sheet.title}'!{letter(column+3)}{grades+4}"
            )


def write_grade_averages(layout: OverviewLayout) -> None:
    """Summarize section grade percentages and student counts."""
    clone_row(layout.summary_source, layout.overview, 13, layout.average_row, 17)
    clone_row(layout.summary_source, layout.overview, 15, layout.count_row, 17)
    layout.overview.cell(layout.average_row, 17, "المتوسط")
    layout.overview.cell(layout.count_row, 17, "عدد الطلاب")
    for column in range(2, 17):
        col = letter(column)
        if layout.sections:
            formula(
                layout.overview,
                layout.average_row,
                column,
                f'=IFERROR(AVERAGE({col}3:{col}{layout.average_row-1}),"")',
            )
            formula(
                layout.overview,
                layout.count_row,
                column,
                "="
                + "+".join(f"'{s.title}'!{letter(column+3)}{g+2}" for s, a, g in layout.sections),
            )
    summary_chart = chart_copy(
        layout.summary_source,
        layout.overview,
        1,
        2,
        layout.average_row,
        2,
        10,
        layout.count_row + 3,
    )
    summary_chart.anchor._from.col = 1
    summary_chart.anchor.to.col = 12


def write_section_means(layout: OverviewLayout) -> None:
    """Reference each section overall mark average."""
    clone_row(layout.summary_source, layout.overview, 20, layout.means_header, 17)
    for col, label in ((15, "متوسط الدرجات"), (16, "رقم الشعبة"), (17, "الشُعب")):
        layout.overview.cell(layout.means_header, col, label)
    for offset, ((sheet, actual, grades), group) in enumerate(
        zip(layout.sections, layout.snapshot.groups), layout.means_header + 1
    ):
        clone_row(layout.summary_source, layout.overview, 21, offset, 17)
        formula(layout.overview, offset, 15, f"='{sheet.title}'!Q{grades+8}")
        layout.overview.cell(offset, 16, group.number)
        layout.overview.cell(offset, 17, f"الشعبة {group.number}")


def write_outcome_rows(layout: OverviewLayout) -> None:
    """Reference each section template outcome result."""
    clone_row(
        layout.summary_source,
        layout.overview,
        35,
        layout.header,
        max(2, len(layout.snapshot.objectives) + 1),
        ["الشُعب", *(o.code for o in layout.snapshot.objectives)],
    )
    for offset, ((sheet, actual, grades), group) in enumerate(
        zip(layout.sections, layout.snapshot.groups), layout.header + 1
    ):
        clone_row(
            layout.summary_source,
            layout.overview,
            36,
            offset,
            len(layout.snapshot.objectives) + 1,
            [f"الشعبة {group.number}"],
        )
        for column in range(2, len(layout.snapshot.objectives) + 2):
            formula(layout.overview, offset, column, f"='{sheet.title}'!{letter(column+2)}{actual}")


def write_outcome_averages(layout: OverviewLayout) -> None:
    """Render the template outcome average and chart."""
    clone_row(
        layout.summary_source,
        layout.overview,
        46,
        layout.outcome_mean,
        len(layout.snapshot.objectives) + 1,
        ["المتوسط"],
    )
    for column in range(2, len(layout.snapshot.objectives) + 2):
        col = letter(column)
        if layout.sections:
            formula(
                layout.overview,
                layout.outcome_mean,
                column,
                f'=IFERROR(AVERAGE({col}{layout.header+1}:{col}{layout.outcome_mean-1}),"")',
            )
    chart_copy(
        layout.summary_source,
        layout.overview,
        0,
        layout.header,
        layout.outcome_mean,
        2,
        len(layout.snapshot.objectives) + 1,
        layout.outcome_mean + 2,
    )


def configure_overview(layout: OverviewLayout) -> None:
    """Apply native alignment and actual print area."""
    for row in layout.overview:
        for cell in row:
            alignment = copy(cell.alignment)
            alignment.shrinkToFit = True
            cell.alignment = alignment
    layout.overview.print_area = (
        f"A1:{letter(max(17,len(layout.snapshot.objectives)+1))}{layout.outcome_mean+18}"
    )
