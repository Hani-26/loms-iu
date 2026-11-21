"""Native faculty worksheet marks blocks."""

from copy import copy, deepcopy
from collections import Counter
from io import BytesIO
from itertools import groupby
from openpyxl.drawing.image import Image
from openpyxl.utils import get_column_letter as letter
from .faculty_section_context import SectionLayout
from .faculty_template_layout import KINDS, chart_copy, clone_row, formula


def write_cover(layout: SectionLayout) -> None:
    """Copy the fixed faculty cover, metadata, and artwork."""
    layout.sheet.sheet_view.rightToLeft = True
    layout.sheet.sheet_view.showGridLines = False
    layout.sheet.sheet_view.zoomScale = layout.source.sheet_view.zoomScale
    layout.sheet.sheet_view.topLeftCell = "A1"
    cover_geometry(layout)
    cover_values(layout)
    cover_images(layout)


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
    mark_rows(layout)
    mark_totals(layout)


def merge_assessment_labels(layout: SectionLayout) -> None:
    """Show each assessment name once beside its contiguous question block."""
    offset = 0
    for _, questions in groupby(layout.items, key=lambda item: item.assessment_id):
        length = sum(1 for _ in questions)
        if length > 1:
            for base in (layout.rows.start, layout.rows.mapping_header + 1):
                layout.sheet.merge_cells(
                    start_row=base + offset,
                    end_row=base + offset + length - 1,
                    start_column=1,
                    end_column=1,
                )
        offset += length


def cover_geometry(layout: SectionLayout) -> None:
    """Retain native cover widths, row styles, merged ranges and fixed labels."""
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


def cover_values(layout: SectionLayout) -> None:
    """Populate only the original faculty metadata and student-status slots."""
    statuses = Counter(s.status for s in layout.students)
    values = {
        "B4": layout.group.number,
        "E2": layout.snapshot.narratives.get("academic_department", ""),
        "E3": layout.snapshot.narratives.get("course_title", ""),
        "E4": layout.snapshot.course_code,
        "E5": layout.snapshot.semester,
        "E6": layout.names.get(layout.group.instructor_id, ""),
        "J2": len(layout.students) - statuses["withdrawn"] - statuses["denied"],
        "J3": statuses["incomplete"],
        "J4": statuses["denied"],
        "J5": statuses["withdrawn"],
        "J6": len(layout.students),
    }
    for coordinate, value in values.items():
        layout.sheet[coordinate] = value
        if isinstance(value, str):
            layout.sheet[coordinate].data_type = "s"


def cover_images(layout: SectionLayout) -> None:
    """Copy each source image and its native drawing anchor."""
    for content, anchor in layout.images:
        image = Image(BytesIO(content))
        image.anchor = deepcopy(anchor)
        layout.sheet.add_image(image)


def mark_rows(layout: SectionLayout) -> None:
    """Copy question-row styles and actual marks for the enrolled population."""
    for offset, item in enumerate(layout.items):
        style, label = KINDS[layout.kinds[item.assessment_id]]
        clone_row(
            layout.source,
            layout.sheet,
            style,
            layout.rows.start + offset,
            len(layout.students) + 3,
            [label, item.number, item.max_mark, *(s.marks.get(item.id) for s in layout.students)],
        )


def mark_totals(layout: SectionLayout) -> None:
    """Write totals and final letter grades after all question rows."""
    clone_row(
        layout.source, layout.sheet, 32, layout.rows.total, len(layout.students) + 3, ["المجموع"]
    )
    clone_row(
        layout.source, layout.sheet, 33, layout.rows.total + 1, len(layout.students) + 3, ["المعدل"]
    )
    layout.sheet.merge_cells(
        start_row=layout.rows.total, end_row=layout.rows.total, start_column=1, end_column=3
    )
    layout.sheet.merge_cells(
        start_row=layout.rows.total + 1, end_row=layout.rows.total + 1, start_column=1, end_column=3
    )
    for column, student in enumerate(layout.students, 4):
        col = letter(column)
        if layout.items:
            formula(
                layout.sheet,
                layout.rows.total,
                column,
                f'=IF(COUNT({col}{layout.rows.start}:{col}{layout.rows.total-1})={len(layout.items)},SUM({col}{layout.rows.start}:{col}{layout.rows.total-1}),"")',
            )
        layout.sheet.cell(layout.rows.total + 1, column, student.letter_grade)
