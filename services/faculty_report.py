"""Fill the faculty Word report without rebuilding its layout."""

from copy import deepcopy
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from lxml import etree

from domain.calculation import GRADES
from domain.objects import GradeRow, Snapshot

TEMPLATE = Path(__file__).with_name("templates") / "faculty-report.docx"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
GRADE_COLUMNS = (*GRADES, "denied", "continuing", "incomplete", "pass", "fail", "withdrawn")
METHODS = {
    "midterm": "الاختبار الفصلي",
    "final": "الاختبار النهائي",
    "quiz": "اختبار قصير",
    "assignment": "واجب",
    "oral": "اختبار شفهي",
}
COVER_SLOTS = {
    "title": (0, 0, 3),
    "code": (0, 1, 2),
    "department": (1, 0, 2),
    "program": (1, 1, 2),
    "year": (4, 0, 2),
    "semester": (4, 1, 2),
    "instructors": (5, 0, 2),
    "coordinator": (5, 1, 2),
    "sections": (6, 1, 1),
    "started": (7, 0, 3),
    "finished": (8, 0, 3),
    "date": (9, 0, 2),
}


def set_text(cell: etree._Element, value: str, index: int = 0) -> None:
    """Replace cell text while retaining the source paragraph and run properties."""
    texts = list(cell.iter(W + "t"))
    if index >= len(texts):
        paragraph = next(cell.iter(W + "p"))
        run = etree.SubElement(paragraph, W + "r")
        while index >= len(texts):
            texts.append(etree.SubElement(run, W + "t"))
    target = texts[index]
    for item in texts[index:]:
        item.text = ""
    for item in cell.iter(W + "sdtPr"):
        for flag in item.findall(W + "showingPlcHdr"):
            item.remove(flag)
    target.set(XML_SPACE, "preserve")
    lines = str(value).split("\n")
    target.text = lines[0]
    for line in lines[1:]:
        separator = etree.Element(W + "br")
        target.addnext(separator)
        target = etree.Element(W + "t", {XML_SPACE: "preserve"})
        target.text = line
        separator.addnext(target)


def cells(row: etree._Element) -> list:
    """Return physical cells, including merged cells only once."""
    return row.findall(W + "tc")


def cover_values(data: dict) -> dict:
    """Use course data for known fields and leave unsupported fields blank."""
    snapshot = data["snapshot"]
    names = data["report_names"]
    date = snapshot.hijri_date
    if date:
        year, month, day = date.split("-")
        date = f"{int(day)}-{int(month)}-{year}ه"
    return {
        "title": snapshot.narratives.get("course_title", ""),
        "department": snapshot.narratives.get("academic_department", ""),
        "program": snapshot.narratives.get("academic_program", ""),
        "code": snapshot.course_code,
        "year": f"{snapshot.hijri_year}ه",
        "semester": {1: "الأول", 2: "الثاني", 3: "الثالث"}.get(
            snapshot.semester, str(snapshot.semester)
        ),
        "instructors": "، ".join(dict.fromkeys(names[g.instructor_id] for g in snapshot.groups)),
        "coordinator": names[snapshot.coordinator_id],
        "sections": len(snapshot.groups),
        "started": data["started"],
        "finished": data["finished"],
        "date": date,
    }


def assessment_methods(snapshot: Snapshot) -> dict[int, str]:
    """List only assessment types that have questions linked to each outcome."""
    kinds = {}
    for group in snapshot.groups:
        exams = {a["id"]: a["kind"] for a in group.assessments}
        for item in group.items:
            for objective_id in item.outcome_ids:
                kinds.setdefault(objective_id, set()).add(exams[item.assessment_id])
    return {
        key: "\n".join(label for kind, label in METHODS.items() if kind in linked)
        for key, linked in kinds.items()
    }


def populate_outcomes(table: etree._Element, data: dict) -> None:
    """Clone the faculty's domain and outcome rows for actual course outcomes."""
    rows = table.findall(W + "tr")
    headers = [deepcopy(rows[index]) for index in (2, 7, 11)]
    examples = [deepcopy(rows[index]) for index in (3, 8, 12)]
    for row in rows[2:]:
        table.remove(row)
    methods = assessment_methods(data["snapshot"])
    for number, (domain, name) in enumerate(data["domain_names_ar"].items(), 1):
        entries = [
            entry["result"]
            for entry in data["outcome_rows"]
            if entry["result"].objective.domain == domain
        ]
        if not entries:
            continue
        sample = min(number - 1, 2)
        header = deepcopy(headers[sample])
        for cell, value in zip(cells(header), (str(number), name)):
            set_text(cell, value)
        table.append(header)
        for result in entries:
            outcome = result.objective
            row = deepcopy(examples[sample])
            values = (
                outcome.code,
                outcome.statement,
                outcome.program_code,
                methods.get(outcome.id, ""),
                f"{outcome.target.normalize():f}%",
                "" if result.actual is None else f"{result.actual:f}%",
                outcome.measurement_comment,
            )
            for cell, value in zip(cells(row), values):
                set_text(cell, value)
            table.append(row)


def populate_cover(table: etree._Element, data: dict) -> None:
    """Fill labeled cover slots, preserving the template's default delivery location."""
    rows = table.findall(W + "tr")
    for key, value in cover_values(data).items():
        row, column, index = COVER_SLOTS[key]
        set_text(cells(rows[row])[column], str(value), index)
    location = data["snapshot"].narratives.get("delivery_location", "")
    if location:
        set_text(cells(rows[6])[0], location, 2)


def populate_grades(table: etree._Element, grades: tuple[GradeRow, ...]) -> None:
    """Fill count and percentage rows in the faculty's column order."""
    rows = table.findall(W + "tr")
    counts, percentages = cells(rows[2]), cells(rows[3])
    by_label = {row.label: row for row in grades}
    for index, label in enumerate(GRADE_COLUMNS, 1):
        row = by_label[label]
        set_text(counts[index], str(row.count))
        percentage = "" if row.percentage is None else f"{row.percentage:f}%"
        set_text(percentages[index], percentage)


def has_text(element: etree._Element) -> bool:
    """Check visible text across Word runs without counting blank formatting."""
    return any((node.text or "").strip() for node in element.iter(W + "t"))


def populate_optional_table(
    table: etree._Element, narratives: dict[str, str], keys: tuple[str, ...]
) -> None:
    """Fill the first data row and remove empty rows from topics or the development plan."""
    rows = table.findall(W + "tr")[1:]
    for cell, key in zip(cells(rows[0]), keys):
        set_text(cell, narratives.get(key, ""))
    for row in rows:
        if not has_text(row):
            table.remove(row)


def remove_evidence_page(body: etree._Element) -> None:
    """Omit the empty former evidence page, retaining the final section properties."""
    placeholder = body.find(W + "sectPr").getprevious()
    if has_text(placeholder):
        return
    page_break = placeholder.getprevious()
    if any(node.get(W + "type") == "page" for node in page_break.iter(W + "br")):
        body.remove(placeholder)
        body.remove(page_break)


def populate_document(document: etree._Element, data: dict) -> None:
    """Fill the template's seven tables and request field updates when opened in Word."""
    body = document.find(W + "body")
    cover, grades, results, outcomes, recommendations, topics, plan = body.findall(W + "tbl")
    populate_cover(cover, data)
    populate_grades(grades, data["grades"])
    populate_outcomes(outcomes, data)
    narratives = data["snapshot"].narratives
    for table, key in ((results, "results"), (recommendations, "recommendations")):
        set_text(cells(table.find(W + "tr"))[0], narratives.get(key, ""))
    populate_optional_table(
        topics, narratives, ("topics", "topics_reason", "topics_impact", "topics_action")
    )
    populate_optional_table(plan, narratives, ("plan", "plan_actions", "plan_support"))
    remove_evidence_page(body)
    for field in document.iter(W + "fldChar"):
        if field.get(W + "fldCharType") == "begin":
            field.set(W + "dirty", "true")


def render_faculty_word(data: dict) -> bytes:
    """Return the native Word package with its populated report body."""
    output = BytesIO()
    with ZipFile(TEMPLATE) as source, ZipFile(output, "w") as target:
        part_name = "word/document.xml"
        document = etree.fromstring(source.read(part_name))
        populate_document(document, data)
        populated = etree.tostring(document, encoding="UTF-8")
        for part in source.infolist():
            target.writestr(part, populated if part.filename == part_name else source.read(part))
    return output.getvalue()
