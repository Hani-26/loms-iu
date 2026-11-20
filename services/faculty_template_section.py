"""Render one faculty worksheet in independent, ordered table blocks."""

from copy import copy, deepcopy
from dataclasses import dataclass
from decimal import Decimal
from io import BytesIO
from itertools import groupby
from functools import cached_property

from openpyxl.drawing.image import Image
from openpyxl.utils import get_column_letter as letter
from openpyxl.worksheet.worksheet import Worksheet

from domain.calculation import grade_table
from domain.objects import Group, Snapshot, Item, Learner, Objective
from .faculty_template_layout import KINDS, chart_copy, clone_row, formula


@dataclass(frozen=True)
class SectionLayout:
    """One worksheet's input graph and derived row positions; no mutable counters."""

    sheet: Worksheet
    source: Worksheet
    snapshot: Snapshot
    group: Group
    names: dict[int, str]
    images: list[tuple[bytes, object]]

    @property
    def students(self) -> tuple[Learner, ...]:
        """Actual enrollments, in repository order."""
        return self.group.learners

    @property
    def outcomes(self) -> tuple[Objective, ...]:
        """Current offering outcomes, without template spare columns."""
        return self.snapshot.objectives

    @cached_property
    def items(self) -> tuple[Item, ...]:
        """Questions ordered by their assessment."""
        return tuple(
            q
            for a in self.group.assessments
            for q in self.group.items
            if q.assessment_id == a["id"]
        )

    @cached_property
    def kinds(self) -> dict[int, str]:
        """Assessment kinds used for native row colors."""
        return {a["id"]: a["kind"] for a in self.group.assessments}

    @property
    def width(self) -> int:
        """Cover width or the actual widest table."""
        return max(19, len(self.students) + 3, len(self.outcomes) + 3)

    @property
    def start(self) -> int:
        """First mark row after the fixed faculty cover."""
        return 10

    @property
    def total(self) -> int:
        """Mark total row."""
        return self.start + len(self.items)

    @property
    def mapping_header(self) -> int:
        """Question-to-outcome table header."""
        return self.total + 3

    @property
    def balance_header(self) -> int:
        """Question balance table header."""
        return self.mapping_header + len(self.items) + 3

    @property
    def attainment_header(self) -> int:
        """Template attainment table header."""
        return self.balance_header + len(self.items) + 3

    @property
    def actual_row(self) -> int:
        """Template attainment average row."""
        return self.attainment_header + len(self.items) + 1

    @property
    def grades_start(self) -> int:
        """Grade distribution after the outcome chart."""
        return self.actual_row + 22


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
    return layout.sheet, layout.actual_row, layout.grades_start


def write_cover(layout: SectionLayout) -> None:
    """Copy the fixed faculty cover, metadata, and artwork."""
    layout.sheet.sheet_view.rightToLeft = True
    layout.sheet.sheet_view.showGridLines = False
    layout.sheet.sheet_view.zoomScale = layout.source.sheet_view.zoomScale
    layout.sheet.sheet_view.topLeftCell = "A1"
    for column in range(1, layout.width + 1):
        layout.sheet.column_dimensions[letter(column)].width = layout.source.column_dimensions[
            letter(min(column, 34))
        ].width
    for row in range(1, 9):
        clone_row(layout.source, layout.sheet, row, row, 19)
    for merged in layout.source.merged_cells.ranges:
        if merged.max_row <= 8:
            layout.sheet.merge_cells(str(merged))
    for coordinate in (
        "C1",
        "H1",
        "C2",
        "C3",
        "C4",
        "C5",
        "C6",
        "H2",
        "H3",
        "H4",
        "H5",
        "H6",
        "B3",
        "A8",
    ):
        layout.sheet[coordinate] = layout.source[coordinate].value
    values = {
        "B4": layout.group.number,
        "E2": layout.snapshot.narratives.get("academic_department", ""),
        "E3": layout.snapshot.narratives.get("course_title", ""),
        "E4": layout.snapshot.course_code,
        "E5": layout.snapshot.semester,
        "E6": layout.names.get(layout.group.instructor_id, ""),
        "J2": sum(s.status not in {"withdrawn", "denied"} for s in layout.students),
        "J3": sum(s.status == "incomplete" for s in layout.students),
        "J4": sum(s.status == "denied" for s in layout.students),
        "J5": sum(s.status == "withdrawn" for s in layout.students),
        "J6": len(layout.students),
    }
    for coordinate, value in values.items():
        layout.sheet[coordinate] = value
        if isinstance(value, str):
            layout.sheet[coordinate].data_type = "s"
    for content, anchor in layout.images:
        image = Image(BytesIO(content))
        image.anchor = deepcopy(anchor)
        layout.sheet.add_image(image)


def write_marks(layout: SectionLayout) -> None:
    """Write exactly the enrolled students and assessed questions."""
    clone_row(
        layout.source,
        layout.sheet,
        9,
        9,
        len(layout.students) + 3,
        ["الاختبار", "رقم السؤال", "درجة السؤال", *(s.number for s in layout.students)],
    )
    for cell in layout.sheet[9][3 : len(layout.students) + 3]:
        alignment = copy(cell.alignment)
        alignment.shrinkToFit = True
        cell.alignment = alignment
    for offset, item in enumerate(layout.items):
        style, label = KINDS[layout.kinds[item.assessment_id]]
        clone_row(
            layout.source,
            layout.sheet,
            style,
            layout.start + offset,
            len(layout.students) + 3,
            [label, item.number, item.max_mark, *(s.marks.get(item.id) for s in layout.students)],
        )
    clone_row(layout.source, layout.sheet, 32, layout.total, len(layout.students) + 3, ["المجموع"])
    clone_row(
        layout.source, layout.sheet, 33, layout.total + 1, len(layout.students) + 3, ["المعدل"]
    )
    layout.sheet.merge_cells(
        start_row=layout.total, end_row=layout.total, start_column=1, end_column=3
    )
    layout.sheet.merge_cells(
        start_row=layout.total + 1, end_row=layout.total + 1, start_column=1, end_column=3
    )
    for column, student in enumerate(layout.students, 4):
        col = letter(column)
        if layout.items:
            formula(
                layout.sheet,
                layout.total,
                column,
                f'=IF(COUNT({col}{layout.start}:{col}{layout.total-1})={len(layout.items)},SUM({col}{layout.start}:{col}{layout.total-1}),"")',
            )
        layout.sheet.cell(layout.total + 1, column, student.letter_grade)


def write_links(layout: SectionLayout) -> None:
    """Write the complete question/outcome link matrix."""
    clone_row(
        layout.source,
        layout.sheet,
        34,
        layout.mapping_header - 1,
        len(layout.outcomes) + 3,
        ["نواتج التعلم"],
    )
    layout.sheet.merge_cells(
        start_row=layout.mapping_header - 1,
        end_row=layout.mapping_header - 1,
        start_column=1,
        end_column=max(3, len(layout.outcomes) + 3),
    )
    clone_row(
        layout.source,
        layout.sheet,
        35,
        layout.mapping_header,
        len(layout.outcomes) + 3,
        ["الاختبار", "السؤال", None, *(o.code for o in layout.outcomes)],
    )
    for offset, item in enumerate(layout.items):
        style, label = KINDS[layout.kinds[item.assessment_id]]
        clone_row(
            layout.source,
            layout.sheet,
            style + 26,
            layout.mapping_header + offset + 1,
            len(layout.outcomes) + 3,
            [label, item.number, None, *(int(o.id in item.outcome_ids) for o in layout.outcomes)],
        )


def write_balance(layout: SectionLayout) -> None:
    """Write the native faculty question-balance formulas."""
    clone_row(
        layout.source,
        layout.sheet,
        60,
        layout.balance_header - 1,
        max(3, len(layout.students) + 3),
        ["ميزان الأسئلة"],
    )
    layout.sheet.merge_cells(
        start_row=layout.balance_header - 1,
        end_row=layout.balance_header - 1,
        start_column=1,
        end_column=max(3, len(layout.students) + 3),
    )
    clone_row(
        layout.source,
        layout.sheet,
        61,
        layout.balance_header,
        len(layout.students) + 3,
        ["Exam", "Questions", None, *(s.number for s in layout.students)],
    )
    for offset, item in enumerate(layout.items):
        row, mark_row = layout.balance_header + offset + 1, layout.start + offset
        style, label = KINDS[layout.kinds[item.assessment_id]]
        clone_row(
            layout.source, layout.sheet, 62, row, len(layout.students) + 3, [label, item.number]
        )
        for column, student in enumerate(layout.students, 4):
            col = letter(column)
            expression = "0"
            for boundary, score in (("0.2", 1), ("0.6", 2), ("0.7", 3), ("0.8", 4), ("0.9", 5)):
                expression = f"IF({col}{mark_row}/$C{mark_row}>={boundary},{score},{expression})"
            formula(layout.sheet, row, column, f'=IF({col}{mark_row}="","",{expression})')


def write_attainment(layout: SectionLayout) -> None:
    """Write template attainment formulas and their chart."""
    clone_row(
        layout.source,
        layout.sheet,
        82,
        layout.attainment_header - 1,
        len(layout.outcomes) + 3,
        ["نسبة تحقق نواتج التعلم"],
    )
    layout.sheet.merge_cells(
        start_row=layout.attainment_header - 1,
        end_row=layout.attainment_header - 1,
        start_column=1,
        end_column=max(3, len(layout.outcomes) + 3),
    )
    clone_row(
        layout.source,
        layout.sheet,
        83,
        layout.attainment_header,
        len(layout.outcomes) + 3,
        ["Exam", "Questions", None, *(o.code for o in layout.outcomes)],
    )
    included = [
        letter(c)
        for c, s in enumerate(layout.students, 4)
        if s.status not in {"withdrawn", "denied"}
    ]
    for offset, item in enumerate(layout.items):
        row, balance = layout.attainment_header + offset + 1, layout.balance_header + offset + 1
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
            formula(
                layout.sheet, row, 3, f'=IF(COUNT({refs})={len(included)},SUM({refs})/(5*$J$2),"")'
            )
        for column in range(4, len(layout.outcomes) + 4):
            col = letter(column)
            formula(
                layout.sheet, row, column, f"=IF({col}{layout.mapping_header+offset+1},$C{row},0)"
            )
    clone_row(
        layout.source,
        layout.sheet,
        103,
        layout.actual_row,
        len(layout.outcomes) + 3,
        [None, None, "Average"],
    )
    for column in range(4, len(layout.outcomes) + 4):
        col = letter(column)
        if layout.items:
            formula(
                layout.sheet,
                layout.actual_row,
                column,
                f'=IFERROR(AVERAGEIF({col}{layout.attainment_header+1}:{col}{layout.actual_row-1},">0"),"")',
            )
    chart_copy(
        layout.source,
        layout.sheet,
        0,
        layout.attainment_header,
        layout.actual_row,
        4,
        len(layout.outcomes) + 3,
        layout.actual_row + 2,
    )


def write_grades(layout: SectionLayout) -> None:
    """Write grade/status counts, percentages, and chart."""
    for offset in range(5):
        clone_row(layout.source, layout.sheet, 125 + offset, layout.grades_start + offset, 19)
    for coordinate, value in (("D", "عدد الطلاب"),):
        layout.sheet[f"{coordinate}{layout.grades_start+2}"] = value
    layout.sheet.cell(layout.grades_start + 4, 4, "النسبة المئوية")
    layout.sheet.cell(layout.grades_start, 5, "الدرجات")
    layout.sheet.cell(layout.grades_start, 14, "توزيع الحالات")
    layout.sheet.merge_cells(
        start_row=layout.grades_start, end_row=layout.grades_start, start_column=5, end_column=13
    )
    layout.sheet.merge_cells(
        start_row=layout.grades_start, end_row=layout.grades_start, start_column=14, end_column=19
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
    for column, (label, key) in enumerate(zip(labels, keys), 5):
        layout.sheet.cell(layout.grades_start + 1, column, label)
        grade = rows.get(key)
        count = (
            grade.count
            if grade
            else sum(s.status not in {"withdrawn", "denied"} for s in layout.students)
        )
        percentage = grade.percentage / 100 if grade and grade.percentage is not None else None
        if key == "active" and layout.students:
            percentage = Decimal(count) / Decimal(len(layout.students))
        layout.sheet.cell(layout.grades_start + 2, column, count)
        layout.sheet.cell(layout.grades_start + 4, column, percentage)
        layout.sheet.merge_cells(
            start_row=layout.grades_start + 2,
            end_row=layout.grades_start + 3,
            start_column=column,
            end_column=column,
        )
    chart_copy(
        layout.source,
        layout.sheet,
        1,
        layout.grades_start + 1,
        layout.grades_start + 4,
        5,
        13,
        layout.grades_start + 7,
    )


def write_mean(layout: SectionLayout) -> None:
    """Write the template overall mark average and letter grade."""
    mean_row = layout.grades_start + 8
    clone_row(layout.source, layout.sheet, 133, mean_row, 19)
    layout.sheet.cell(mean_row - 1, 16, "المعدل الكلي للمقرر من الدرجات")
    if layout.students and layout.items:
        formula(
            layout.sheet,
            mean_row,
            17,
            f'=IFERROR(AVERAGE(D{layout.total}:{letter(len(layout.students)+3)}{layout.total})/SUM(C{layout.start}:C{layout.total-1})*100,"")',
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


def configure_print(layout: SectionLayout) -> None:
    """Fit the actual worksheet width for printing."""
    layout.sheet.freeze_panes = None
    layout.sheet.print_area = f"A1:{letter(layout.width)}{layout.grades_start + 23}"
    layout.sheet.page_setup.orientation = "landscape"
    layout.sheet.page_setup.fitToWidth = 1
    layout.sheet.page_setup.fitToHeight = 0


def merge_assessment_labels(layout: SectionLayout) -> None:
    """Show each assessment name once beside its contiguous question block."""
    offset = 0
    for _, questions in groupby(layout.items, key=lambda item: item.assessment_id):
        length = sum(1 for _ in questions)
        if length > 1:
            for base in (layout.start, layout.mapping_header + 1):
                layout.sheet.merge_cells(
                    start_row=base + offset,
                    end_row=base + offset + length - 1,
                    start_column=1,
                    end_column=1,
                )
        offset += length
