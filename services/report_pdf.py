"""Render a readable Arabic PDF when an Office renderer is unavailable."""

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from lxml import etree
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, SimpleDocTemplate, Spacer

from .word_xml import W
from .pdf_layout import text_of, paragraph, pdf_table, table_widths, cell_foreground, table_row

FONT = Path(__file__).resolve().parents[1] / "presentation/static/fonts/Amiri-Regular.ttf"


def render_pdf_fallback(word):
    """Render the faculty cover and body artwork behind the populated report."""
    if "LOMSAmiri" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("LOMSAmiri", str(FONT)))
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        leftMargin=57,
        rightMargin=57,
        topMargin=112,
        bottomMargin=57,
        title="LOMS Course Report",
    )
    with ZipFile(BytesIO(word)) as archive:
        body = etree.fromstring(archive.read("word/document.xml")).find(W + "body")
        cover = ImageReader(BytesIO(archive.read("word/media/image3.jpg")))
        artwork = ImageReader(BytesIO(archive.read("word/media/image2.jpeg")))
    # The title is already part of the cover artwork. Place the cover fields below it.
    flow = [Spacer(1, 229)]
    append_body(body, document, flow)

    def footer(canvas, doc):
        canvas.drawImage(cover if doc.page == 1 else artwork, 0, 0, *A4)
        if doc.page > 1:
            canvas.setFillColor(colors.HexColor("#51478B"))
            canvas.setFont("LOMSAmiri", 11)
            canvas.drawCentredString(A4[0] / 2, 31, str(doc.page))

    document.build(flow, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()


def append_table(node, document, flow: list) -> None:
    """Append a Word table and its trailing spacing."""
    table = pdf_table(node, document.width - 12)
    if table is not None:
        flow.extend([table, Spacer(1, 9)])


def append_contents(node, document, flow: list) -> None:
    """Render the cached contents labels without stale source page numbers."""
    flow.append(paragraph("جدول المحتويات", 18))
    for entry in node.iter(W + "hyperlink"):
        label = contents_label(entry)
        if label.strip():
            flow.extend([Spacer(1, 9), paragraph(label, 13, width=document.width - 12)])


def append_paragraph(node, document, flow: list) -> None:
    """Keep headings with following content and preserve explicit page breaks."""
    text = text_of(node)
    if text and text != "T32022T32022":
        append_text(text, document, flow)
    elif any(br.get(W + "type") == "page" for br in node.iter(W + "br")):
        if not isinstance(flow[-1], PageBreak):
            flow.append(PageBreak())


BODY_RENDERERS = {W + "tbl": append_table, W + "sdt": append_contents, W + "p": append_paragraph}


def append_body(body, document, flow: list) -> None:
    """Dispatch supported Word body elements, ignoring section-property metadata."""
    for node in body:
        render = BODY_RENDERERS.get(node.tag)
        if render is not None:
            render(node, document, flow)


def contents_label(entry) -> str:
    """Strip only a final cached page-number run from a native contents entry."""
    label = "".join(run.text or "" for run in entry.iter(W + "t"))
    # Word's cached page numbers belong to the source pagination.
    runs = list(entry.iter(W + "t"))
    if runs and (runs[-1].text or "").isdigit():
        label = label[: -len(runs[-1].text)]
    return label


def append_text(text: str, document, flow: list) -> None:
    """Apply the original heading size, following-content affinity and paragraph spacing."""
    heading = text.startswith(("أ.", "ب.", "ج.", "د.", "1.", "2."))
    entry = paragraph(text, 14 if heading else 11, width=document.width - 12)
    entry.keepWithNext = heading
    spacer = Spacer(1, 5)
    spacer.keepWithNext = heading
    flow.extend([entry, spacer])
