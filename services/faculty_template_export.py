"""Populate the faculty template's native styling, artwork and formula blocks."""
from copy import copy, deepcopy
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from openpyxl import Workbook, load_workbook
from openpyxl.chart import Reference
from openpyxl.chart.series import DataPoint
from openpyxl.drawing.image import Image
from openpyxl.utils import get_column_letter as letter
from openpyxl.workbook.properties import CalcProperties
from domain.calculation import grade_table
from .report_evidence import GRADE_LABELS

COLORS = ["5B9BD5", "ED7D31", "A5A5A5", "FFC000", "4472C4", "70AD47",
          "255E91", "9E480E", "636363", "997300", "264478"]
KINDS = {"midterm": (10, "الاختبار الفصلي الأول"), "final": (22, "النهائي"),
         "quiz": (16, "اختبار قصير"), "assignment": (31, "التكاليف"),
         "oral": (16, "اختبار شفهي")}


def clone_row(source, sheet, origin, target, width, values=()):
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


def formula(sheet, row, column, expression):
    """Set only application-generated formulas, keeping user text literal."""
    sheet.cell(row, column, expression)


def chart_copy(source, sheet, index, header, values, first, last, anchor):
    """Retain the template's chart appearance with exact, current ranges."""
    if last < first:
        return
    chart = deepcopy(source._charts[index])
    chart.series = []
    chart.visible_cells_only = False
    chart.add_data(Reference(sheet, min_col=first, max_col=last,
                             min_row=values, max_row=values), from_rows=True)
    chart.set_categories(Reference(sheet, min_col=first, max_col=last,
                                   min_row=header, max_row=header))
    chart.series[0].data_points = [
        DataPoint(idx=i, spPr=None) for i in range(last - first + 1)
    ]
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


def build_section(workbook, source, snapshot, group, index, names, images):
    """Resize each original table to actual questions, outcomes and students."""
    sheet = workbook.create_sheet(f"Sec {index}")
    sheet.sheet_view.rightToLeft = True
    sheet.sheet_view.showGridLines = False
    sheet.sheet_view.zoomScale = source.sheet_view.zoomScale
    sheet.sheet_view.topLeftCell = "A1"
    students, outcomes = group.learners, snapshot.objectives
    items = tuple(q for a in group.assessments for q in group.items if q.assessment_id == a["id"])
    kinds = {a["id"]: a["kind"] for a in group.assessments}
    width = max(19, len(students) + 3, len(outcomes) + 3)
    for column in range(1, width + 1):
        sheet.column_dimensions[letter(column)].width = source.column_dimensions[letter(min(column, 34))].width
    for row in range(1, 9):
        clone_row(source, sheet, row, row, 19)
    for merged in source.merged_cells.ranges:
        if merged.max_row <= 8:
            sheet.merge_cells(str(merged))
    for coordinate in ("C1", "H1", "C2", "C3", "C4", "C5", "C6",
                       "H2", "H3", "H4", "H5", "H6", "B3", "A8"):
        sheet[coordinate] = source[coordinate].value
    values = {"B4": group.number, "E2": snapshot.narratives.get("academic_department", ""),
              "E3": snapshot.narratives.get("course_title", ""), "E4": snapshot.course_code,
              "E5": snapshot.semester, "E6": names.get(group.instructor_id, ""),
              "J2": sum(s.status not in {"withdrawn", "denied"} for s in students),
              "J3": sum(s.status == "incomplete" for s in students),
              "J4": sum(s.status == "denied" for s in students),
              "J5": sum(s.status == "withdrawn" for s in students), "J6": len(students)}
    for coordinate, value in values.items():
        sheet[coordinate] = value
        if isinstance(value, str):
            sheet[coordinate].data_type = "s"
    for content, anchor in images:
        image = Image(BytesIO(content))
        image.anchor = deepcopy(anchor)
        sheet.add_image(image)
    clone_row(source, sheet, 9, 9, len(students) + 3,
              ["الاختبار", "رقم السؤال", "درجة السؤال", *(s.number for s in students)])
    for cell in sheet[9][3:len(students)+3]:
        alignment = copy(cell.alignment)
        alignment.shrinkToFit = True
        cell.alignment = alignment
    start = 10
    for offset, item in enumerate(items):
        style, label = KINDS[kinds[item.assessment_id]]
        clone_row(source, sheet, style, start + offset, len(students) + 3,
                  [label, item.number, item.max_mark, *(s.marks.get(item.id) for s in students)])
    total = start + len(items)
    clone_row(source, sheet, 32, total, len(students) + 3, ["المجموع"])
    clone_row(source, sheet, 33, total + 1, len(students) + 3, ["المعدل"])
    sheet.merge_cells(start_row=total, end_row=total, start_column=1, end_column=3)
    sheet.merge_cells(start_row=total + 1, end_row=total + 1, start_column=1, end_column=3)
    for column, student in enumerate(students, 4):
        col = letter(column)
        if items:
            formula(sheet, total, column, f'=IF(COUNT({col}{start}:{col}{total-1})={len(items)},SUM({col}{start}:{col}{total-1}),"")')
        sheet.cell(total + 1, column, student.letter_grade)
    mapping_header = total + 3
    clone_row(source, sheet, 34, mapping_header - 1, len(outcomes) + 3, ["نواتج التعلم"])
    sheet.merge_cells(start_row=mapping_header-1,end_row=mapping_header-1,
                      start_column=1,end_column=max(3,len(outcomes)+3))
    clone_row(source, sheet, 35, mapping_header, len(outcomes) + 3,
              ["الاختبار", "السؤال", None, *(o.code for o in outcomes)])
    for offset, item in enumerate(items):
        style, label = KINDS[kinds[item.assessment_id]]
        clone_row(source, sheet, style + 26, mapping_header + offset + 1, len(outcomes) + 3,
                  [label, item.number, None, *(int(o.id in item.outcome_ids) for o in outcomes)])
    # The original shows each assessment name once, vertically beside its questions.
    block_start = 0
    while block_start < len(items):
        block_end = block_start
        while block_end + 1 < len(items) and items[block_end + 1].assessment_id == items[block_start].assessment_id:
            block_end += 1
        if block_end > block_start:
            for base in (start, mapping_header + 1):
                sheet.merge_cells(start_row=base + block_start, end_row=base + block_end,
                                  start_column=1, end_column=1)
        block_start = block_end + 1
    balance_header = mapping_header + len(items) + 3
    clone_row(source, sheet, 60, balance_header - 1, max(3, len(students) + 3), ["ميزان الأسئلة"])
    sheet.merge_cells(start_row=balance_header-1,end_row=balance_header-1,
                      start_column=1,end_column=max(3,len(students)+3))
    clone_row(source, sheet, 61, balance_header, len(students) + 3,
              ["Exam", "Questions", None, *(s.number for s in students)])
    for offset, item in enumerate(items):
        row, mark_row = balance_header + offset + 1, start + offset
        style, label = KINDS[kinds[item.assessment_id]]
        clone_row(source, sheet, 62, row, len(students) + 3, [label, item.number])
        for column, student in enumerate(students, 4):
            col = letter(column)
            expression = "0"
            for boundary, score in (("0.2", 1), ("0.6", 2), ("0.7", 3), ("0.8", 4), ("0.9", 5)):
                expression = f"IF({col}{mark_row}/$C{mark_row}>={boundary},{score},{expression})"
            formula(sheet, row, column, f'=IF({col}{mark_row}="","",{expression})')
    attainment_header = balance_header + len(items) + 3
    clone_row(source, sheet, 82, attainment_header - 1, len(outcomes) + 3, ["نسبة تحقق نواتج التعلم"])
    sheet.merge_cells(start_row=attainment_header-1,end_row=attainment_header-1,
                      start_column=1,end_column=max(3,len(outcomes)+3))
    clone_row(source, sheet, 83, attainment_header, len(outcomes) + 3,
              ["Exam", "Questions", None, *(o.code for o in outcomes)])
    included = [letter(c) for c, s in enumerate(students, 4) if s.status not in {"withdrawn", "denied"}]
    for offset, item in enumerate(items):
        row, balance = attainment_header + offset + 1, balance_header + offset + 1
        clone_row(source, sheet, 84, row, len(outcomes) + 3,
                  [KINDS[kinds[item.assessment_id]][1], item.number])
        if included:
            refs = ",".join(f"{col}{balance}" for col in included)
            formula(sheet, row, 3, f'=IF(COUNT({refs})={len(included)},SUM({refs})/(5*$J$2),"")')
        for column in range(4, len(outcomes) + 4):
            col = letter(column)
            formula(sheet, row, column, f'=IF({col}{mapping_header+offset+1},$C{row},0)')
    actual_row = attainment_header + len(items) + 1
    clone_row(source, sheet, 103, actual_row, len(outcomes) + 3, [None, None, "Average"])
    for column in range(4, len(outcomes) + 4):
        col = letter(column)
        if items:
            formula(sheet, actual_row, column, f'=IFERROR(AVERAGEIF({col}{attainment_header+1}:{col}{actual_row-1},">0"),"")')
    chart_copy(source, sheet, 0, attainment_header, actual_row, 4, len(outcomes) + 3, actual_row + 2)
    grades_start = actual_row + 22
    for offset in range(5):
        clone_row(source, sheet, 125 + offset, grades_start + offset, 19)
    for coordinate, value in (("D", "عدد الطلاب"),):
        sheet[f"{coordinate}{grades_start+2}"] = value
    sheet.cell(grades_start + 4, 4, "النسبة المئوية")
    sheet.cell(grades_start, 5, "الدرجات")
    sheet.cell(grades_start, 14, "توزيع الحالات")
    sheet.merge_cells(start_row=grades_start, end_row=grades_start, start_column=5, end_column=13)
    sheet.merge_cells(start_row=grades_start, end_row=grades_start, start_column=14, end_column=19)
    labels = ["أ+", "أ", "ب+", "ب", "ج+", "ج", "د+", "د", "هـ", "محروم", "الحاضرون", "غير مكتمل", "ناجح", "راسب", "منسحب"]
    rows = {r.label: r for r in grade_table(students)}
    keys = ["A+", "A", "B+", "B", "C+", "C", "D+", "D", "F", "denied", "active", "incomplete", "pass", "fail", "withdrawn"]
    for column, (label, key) in enumerate(zip(labels, keys), 5):
        sheet.cell(grades_start + 1, column, label)
        grade = rows.get(key)
        count = grade.count if grade else values["J2"]
        percentage = grade.percentage / 100 if grade and grade.percentage is not None else None
        if key == "active" and students:
            percentage = Decimal(count) / Decimal(len(students))
        sheet.cell(grades_start + 2, column, count)
        sheet.cell(grades_start + 4, column, percentage)
        sheet.merge_cells(start_row=grades_start+2, end_row=grades_start+3, start_column=column, end_column=column)
    chart_copy(source, sheet, 1, grades_start + 1, grades_start + 4, 5, 13, grades_start + 7)
    mean_row = grades_start + 8
    clone_row(source, sheet, 133, mean_row, 19)
    sheet.cell(mean_row - 1, 16, "المعدل الكلي للمقرر من الدرجات")
    if students and items:
        formula(sheet, mean_row, 17, f'=IFERROR(AVERAGE(D{total}:{letter(len(students)+3)}{total})/SUM(C{start}:C{total-1})*100,"")')
        expression = '"F"'
        for cutoff, grade in ((60,"D"),(65,"D+"),(70,"C"),(75,"C+"),(80,"B"),(85,"B+"),(90,"A"),(95,"A+")):
            expression = f'IF(Q{mean_row}>={cutoff},"{grade}",{expression})'
        formula(sheet, mean_row, 16, f'=IF(Q{mean_row}="","",{expression})')
    sheet.freeze_panes = None
    sheet.print_area = f"A1:{letter(width)}{grades_start + 23}"
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
    return sheet, actual_row, grades_start


def render_template(data: dict) -> bytes:
    """Export the native faculty design with dynamic question/student ranges."""
    template = load_workbook(Path(__file__).parent / "templates" / "faculty.xlsx")
    source = template["Sec 1"]
    images = [(image._data(), deepcopy(image.anchor)) for image in source._images]
    workbook = Workbook()
    workbook.loaded_theme = template.loaded_theme
    overview = workbook.active
    overview.title = "Average for All"
    overview.sheet_view.rightToLeft = True
    overview.sheet_view.showGridLines = False
    overview.sheet_view.topLeftCell = "A1"
    overview.sheet_view.zoomScale = 62
    snapshot = data["snapshot"]
    sections = [build_section(workbook, source, snapshot, group, index,
                              data.get("report_names", {}), images)
                for index, group in enumerate(snapshot.groups, 1)]
    summary_source = template["Average for All"]
    for column in range(1, 21):
        overview.column_dimensions[letter(column)].width = summary_source.column_dimensions[letter(column)].width
    clone_row(summary_source, overview, 2, 2, 17,
              [None, "أ+", "أ", "ب+", "ب", "ج+", "ج", "د+", "د", "هـ",
               "محروم", "الحاضرون", "غير مكتمل", "ناجح", "راسب", "منسحب", "الشُعب"])
    for offset, ((sheet, actual, grades), group) in enumerate(zip(sections, snapshot.groups), 3):
        clone_row(summary_source, overview, 3, offset, 17)
        overview.cell(offset, 17, f"الشعبة {group.number}")
        for column in range(2, 17):
            formula(overview, offset, column, f"='{sheet.title}'!{letter(column+3)}{grades+4}")
    average_row = len(sections) + 3
    count_row = average_row + 2
    clone_row(summary_source, overview, 13, average_row, 17)
    clone_row(summary_source, overview, 15, count_row, 17)
    overview.cell(average_row, 17, "المتوسط")
    overview.cell(count_row, 17, "عدد الطلاب")
    for column in range(2,17):
        col = letter(column)
        if sections:
            formula(overview, average_row, column, f'=IFERROR(AVERAGE({col}3:{col}{average_row-1}),"")')
            formula(overview, count_row, column, '=' + '+'.join(f"'{s.title}'!{letter(column+3)}{g+2}" for s,a,g in sections))
    summary_chart = chart_copy(summary_source, overview, 1, 2, average_row, 2, 10, count_row + 3)
    summary_chart.anchor._from.col = 1
    summary_chart.anchor.to.col = 12
    means_header = count_row + 3
    clone_row(summary_source, overview, 20, means_header, 17)
    for col,label in ((15,"متوسط الدرجات"),(16,"رقم الشعبة"),(17,"الشُعب")):
        overview.cell(means_header,col,label)
    for offset, ((sheet, actual, grades), group) in enumerate(zip(sections,snapshot.groups),means_header+1):
        clone_row(summary_source,overview,21,offset,17)
        formula(overview,offset,15,f"='{sheet.title}'!Q{grades+8}")
        overview.cell(offset,16,group.number)
        overview.cell(offset,17,f"الشعبة {group.number}")
    header = max(count_row + 21, means_header + len(sections) + 4)
    clone_row(summary_source, overview, 35, header, max(2, len(snapshot.objectives) + 1),
              ["الشُعب", *(o.code for o in snapshot.objectives)])
    for offset, ((sheet, actual, grades), group) in enumerate(zip(sections, snapshot.groups), header+1):
        clone_row(summary_source, overview, 36, offset, len(snapshot.objectives) + 1,
                  [f"الشعبة {group.number}"])
        for column in range(2, len(snapshot.objectives) + 2):
            formula(overview, offset, column, f"='{sheet.title}'!{letter(column+2)}{actual}")
    outcome_mean = header + len(sections) + 1
    clone_row(summary_source, overview, 46, outcome_mean, len(snapshot.objectives)+1,["المتوسط"])
    for column in range(2,len(snapshot.objectives)+2):
        col = letter(column)
        if sections:
            formula(overview,outcome_mean,column,f'=IFERROR(AVERAGE({col}{header+1}:{col}{outcome_mean-1}),"")')
    chart_copy(summary_source, overview, 0, header, outcome_mean, 2, len(snapshot.objectives)+1, outcome_mean+2)
    for row in overview:
        for cell in row:
            alignment = copy(cell.alignment)
            alignment.shrinkToFit = True
            cell.alignment = alignment
    workbook.active = 1 if sections else 0
    overview.print_area = f"A1:{letter(max(17,len(snapshot.objectives)+1))}{outcome_mean+18}"
    workbook.calculation = CalcProperties(calcId=0, fullCalcOnLoad=True, forceFullCalc=True)
    output = BytesIO()
    workbook.save(output)
    return output.getvalue()
