"""Secondary narrative columns in the faculty report remain visible independently."""
from dataclasses import replace
from io import BytesIO
from zipfile import ZipFile

from lxml import etree

from services.exporting import ExportService
from services.faculty_report import W, cells, render_faculty_word


def test_word_retains_secondary_narratives_without_primary_text(course):
    """A reason or support entry alone must keep the corresponding data row."""
    data = ExportService().report(course["users"]["coordinator"].pk, course["offering"].pk)
    data["report_names"] = {u.pk: u.username for u in course["users"].values()}
    data["snapshot"] = replace(
        data["snapshot"],
        narratives={"topics_reason": "تعارض المواعيد", "plan_support": "جلسة أولى\nجلسة ثانية"},
    )
    with ZipFile(BytesIO(render_faculty_word(data))) as document:
        body = etree.fromstring(document.read("word/document.xml")).find(W + "body")
    topics, plan = body.findall(W + "tbl")[-2:]
    for table, column, expected in ((topics, 1, ["تعارض المواعيد"]), (plan, 2, ["جلسة أولى", "جلسة ثانية"])):
        header, row = table.findall(W + "tr")
        assert header is not None
        assert not any(node.text for node in cells(row)[0].iter(W + "t"))
        filled = cells(row)[column]
        assert [node.text for node in filled.iter(W + "t") if node.text] == expected
        assert len(list(filled.iter(W + "br"))) == len(expected) - 1


