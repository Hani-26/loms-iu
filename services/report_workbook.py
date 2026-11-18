"""Editable Excel evidence exported directly from LOMS."""
from io import BytesIO
from decimal import Decimal

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from domain.calculation import GRADES
from .faculty_report import METHODS
from .report_evidence import GRADE_LABELS, course_mean


def write_row(sheet, values, fill=None, bold=False):
    """Write a compact styled row and keep user-entered strings literal."""
    sheet.append(values)
    for cell in sheet[sheet.max_row][:len(values)]:
        if isinstance(cell.value, str):
            cell.data_type = "s"
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.font = Font(name="Arial", size=11, bold=bold, color="17334A")
        if fill:
            cell.fill = PatternFill("solid", fgColor=fill)
    sheet.row_dimensions[sheet.max_row].height = 23


def add_chart(sheet, title, header, last, anchor, columns):
    """Add a native percentage column chart with readable value labels."""
    if last <= header:
        return
    chart = BarChart()
    chart.title = title
    chart.y_axis.numFmt = "0%"
    chart.y_axis.scaling.min = 0
    chart.y_axis.scaling.max = 1.15
    chart.add_data(Reference(sheet, min_col=2, max_col=columns, min_row=header, max_row=last),
                   titles_from_data=True)
    chart.set_categories(Reference(sheet, min_col=1, min_row=header + 1, max_row=last))
    chart.display_blanks = "gap"
    chart.width = 24
    chart.height = 11
    chart.dLbls = DataLabelList(showVal=True, numFmt="0%", dLblPos="outEnd")
    for series, color in zip(chart.series, ("4472C4", "ED7D31")):
        series.graphicalProperties.solidFill = color
        series.graphicalProperties.line.noFill = True
    sheet.add_chart(chart, anchor)


def summary(workbook, data):
    """Show the faculty's section comparison and course outcome overview."""
    sheet = workbook.active
    sheet.title = "Average for All"
    sheet.sheet_view.rightToLeft = True
    sheet.sheet_view.showGridLines = False
    groups = data["snapshot"].groups
    outcomes = data["outcome_rows"]
    write_row(sheet, ["الشُعب", "عدد الطلاب", "متوسط الدرجات", *(row["result"].objective.code for row in outcomes)], "D9E5C3", True)
    for group in groups:
        mean = course_mean((group,))
        write_row(sheet, [f"الشعبة {group.number}", len(group.learners),
                          None if mean is None else mean / 100,
                          *(row["result"].sections[group.id].actual / 100
                            if row["result"].sections[group.id].actual is not None else None
                            for row in outcomes)], "EAF2F8")
        for cell in sheet[sheet.max_row][2:]:
            cell.number_format = "0%"
    write_row(sheet, ["المتوسط", sum(len(g.learners) for g in groups),
                      None if course_mean(groups) is None else course_mean(groups) / 100,
                      *(row["result"].actual / 100 if row["result"].actual is not None else None
                        for row in outcomes)], "A9D18E", True)
    for cell in sheet[sheet.max_row][2:]:
        cell.number_format = "0%"
    if groups:
        add_chart(sheet, "متوسط درجات الشُعب", 1, 1 + len(groups), "A8", 3)
    labels = {"denied": "محروم", "continuing": "مستمر", "incomplete": "غير مكتمل",
              "pass": "ناجح", "fail": "راسب", "withdrawn": "منسحب"}
    grade_start = max(sheet.max_row + 23, 32)
    sheet.cell(grade_start, 1, "توزيع التقديرات")
    for column, grade in enumerate(data["grades"], 2):
        sheet.cell(grade_start, column, GRADE_LABELS.get(grade.label, labels.get(grade.label)))
        sheet.cell(grade_start + 1, column, grade.count)
        sheet.cell(grade_start + 2, column, None if grade.percentage is None else grade.percentage / 100)
        sheet.cell(grade_start + 2, column).number_format = "0.##%"
    for column in range(1, sheet.max_column + 1):
        sheet.column_dimensions[get_column_letter(column)].width = 19
    sheet.print_area = f"A1:{get_column_letter(sheet.max_column)}{grade_start + 2}"


def detail_sheet(workbook, title, headers, rows, fixed):
    """Use exactly the columns supplied by the section and freeze identifiers."""
    sheet = workbook.create_sheet(title)
    sheet.sheet_view.rightToLeft = True
    sheet.sheet_view.showGridLines = False
    sheet.freeze_panes = f"{get_column_letter(fixed + 1)}2"
    write_row(sheet, headers, "9DC3E6", True)
    for values, fill in rows:
        write_row(sheet, values, fill)
    for index, label in enumerate(headers, 1):
        sheet.column_dimensions[get_column_letter(index)].width = (
            29 if index == 1 else max(12, min(23, len(label) + 3))
        )
    sheet.print_title_rows = "1:1"
    sheet.print_title_cols = f"A:{get_column_letter(fixed)}"
    sheet.page_setup.orientation = "landscape"


def section_details(workbook, snapshot, group, index):
    """Follow the faculty sheet's vertical table/chart sequence with actual data only."""
    from domain.calculation import section_level, grade_table
    sheet = workbook.create_sheet(f"Sec {index}")
    sheet.sheet_view.rightToLeft = True
    sheet.sheet_view.showGridLines = False
    write_row(sheet, ["بيانات المقرر", snapshot.course_code], "F4B183", True)
    write_row(sheet, ["رقم الشعبة", group.number])
    write_row(sheet, ["عدد الطلاب", len(group.learners)])
    write_row(sheet, ["الاختبار", "رقم السؤال", "درجة السؤال",
                      *(student.number for student in group.learners)], "9DC3E6", True)
    sheet.freeze_panes = "D5"
    kinds = {assessment["id"]: assessment["kind"] for assessment in group.assessments}
    colors = {"midterm": "FCE4D6", "final": "FFF2CC", "assignment": "E2EFDA"}
    mark_rows = {}
    for item in group.items:
        kind = kinds[item.assessment_id]
        write_row(sheet, [METHODS[kind], item.number, item.max_mark,
                          *(student.marks.get(item.id) for student in group.learners)],
                  colors.get(kind, "D6DCE5"))
        mark_rows[item.id] = sheet.max_row
    totals = [sum(student.marks[item.id] for item in group.items)
              if group.items and all(item.id in student.marks for item in group.items)
              else None for student in group.learners]
    write_row(sheet, ["المجموع", None, None, *totals], "A9D18E", True)
    write_row(sheet, ["التقدير", None, None,
                      *(GRADE_LABELS.get(student.letter_grade, student.letter_grade)
                        for student in group.learners)], "A9D18E")
    write_row(sheet, ["نواتج التعلم"], "F4B183", True)
    write_row(sheet, ["الاختبار", "السؤال", *(o.code for o in snapshot.objectives)], "FFD966", True)
    for item in group.items:
        kind = kinds[item.assessment_id]
        write_row(sheet, [METHODS[kind], item.number,
                          *(int(o.id in item.outcome_ids) for o in snapshot.objectives)],
                  colors.get(kind, "D6DCE5"))
    write_row(sheet, ["ميزان الأسئلة"], "F4B183", True)
    write_row(sheet, ["الاختبار", "السؤال", "الدرجة القصوى",
                      *(student.number for student in group.learners)], "9DC3E6", True)
    for item in group.items:
        kind = kinds[item.assessment_id]
        write_row(sheet, [METHODS[kind], item.number, item.max_mark,
                          *(None for _ in group.learners)], colors.get(kind, "D6DCE5"))
        mark_row = mark_rows[item.id]
        for column, student in enumerate(group.learners, 4):
            if item.id not in student.marks:
                continue
            letter = get_column_letter(column)
            value = f"{letter}{mark_row}/$C{mark_row}"
            formula = "0"
            for boundary, score in (("0.2", 1), ("0.6", 2), ("0.7", 3),
                                    ("0.8", 4), ("0.9", 5)):
                formula = f"IF({value}>={boundary},{score},{formula})"
            sheet.cell(sheet.max_row, column, f'=IF({letter}{mark_row}="","",{formula})')
    write_row(sheet, ["المخرج", "نسبة تحقق نواتج التعلم"], "9DC3E6", True)
    header = sheet.max_row
    for outcome in snapshot.objectives:
        level = section_level(group, outcome.id)
        write_row(sheet, [outcome.code, None if level.actual is None else level.actual / 100])
        sheet.cell(sheet.max_row, 2).number_format = "0%"
    add_chart(sheet, "نواتج التعلم", header, sheet.max_row, f"A{sheet.max_row + 2}", 2)
    # Reserve only the space occupied by the chart, without creating styled empty cells.
    table_start = sheet.max_row + 23 if snapshot.objectives else sheet.max_row + 1
    sheet.cell(table_start, 1, "توزيع التقديرات")
    labels = {"denied": "محروم", "continuing": "مستمر", "incomplete": "غير مكتمل",
              "pass": "ناجح", "fail": "راسب", "withdrawn": "منسحب"}
    grade_rows = grade_table(group.learners)
    if len(group.learners) + 3 >= len(grade_rows) + 1:
        for column, grade in enumerate(grade_rows, 2):
            sheet.cell(table_start, column, GRADE_LABELS.get(grade.label, labels.get(grade.label)))
            sheet.cell(table_start + 1, column, grade.count)
            sheet.cell(table_start + 2, column, None if grade.percentage is None else grade.percentage / 100)
            sheet.cell(table_start + 2, column).number_format = "0.##%"
            for row in range(table_start, table_start + 3):
                sheet.cell(row, column).fill = PatternFill("solid", fgColor="D9E5C3")
    else:
        sheet.cell(table_start, 2, "العدد")
        sheet.cell(table_start, 3, "النسبة")
        for row, grade in enumerate(grade_rows, table_start + 1):
            sheet.cell(row, 1, GRADE_LABELS.get(grade.label, labels.get(grade.label)))
            sheet.cell(row, 2, grade.count)
            sheet.cell(row, 3, None if grade.percentage is None else grade.percentage / 100)
            sheet.cell(row, 3).number_format = "0.##%"
    mean = course_mean((group,))
    write_row(sheet, ["المعدل الكلي للمقرر من الدرجات",
                      None if mean is None else mean / 100], "F4B183", True)
    sheet.cell(sheet.max_row, 2).number_format = "0.00%"
    grade_chart_header = sheet.max_row + 2
    write_row(sheet, ["التقدير", "النسبة"], "9DC3E6", True)
    for grade in grade_rows[:len(GRADES)]:
        write_row(sheet, [GRADE_LABELS.get(grade.label, grade.label),
                          None if grade.percentage is None else grade.percentage / 100])
        sheet.cell(sheet.max_row, 2).number_format = "0%"
    add_chart(sheet, "معدلات الطلاب", grade_chart_header, sheet.max_row,
              f"A{sheet.max_row + 2}", 2)
    for column in range(1, sheet.max_column + 1):
        sheet.column_dimensions[get_column_letter(column)].width = 25 if column == 1 else 14
    sheet.page_setup.orientation = "landscape"
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
    sheet.print_area = f"A1:{get_column_letter(sheet.max_column)}{sheet.max_row + 23}"


def render_evidence_workbook(data):
    """Build one workbook for the already authorized course snapshot."""
    workbook = Workbook()
    summary(workbook, data)
    snapshot = data["snapshot"]
    for index, group in enumerate(snapshot.groups, 1):
        section_details(workbook, snapshot, group, index)
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


