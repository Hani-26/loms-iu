"""Fill the faculty Word report without rebuilding its layout."""

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from lxml import etree
from .word_xml import W, XML_SPACE, cells, set_text, has_text
from .faculty_cover import COVER_SLOTS, cover_values, populate_cover
from .faculty_results import (
    GRADE_COLUMNS,
    METHODS,
    assessment_methods,
    populate_outcomes,
    populate_grades,
)
from .faculty_narratives import populate_optional_table, remove_evidence_page

TEMPLATE = Path(__file__).with_name("templates") / "faculty-report.docx"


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
            # Copy untouched package parts verbatim: logos, styles, headers and native page setup.
            target.writestr(part, populated if part.filename == part_name else source.read(part))
    return output.getvalue()
