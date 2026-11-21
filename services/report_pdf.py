"""Render a readable Arabic PDF when an Office renderer is unavailable."""

import re
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from xml.sax.saxutils import escape

import arabic_reshaper
from bidi.algorithm import get_display
from lxml import etree
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .faculty_report import W

FONT = Path(__file__).resolve().parents[1] / "presentation/static/fonts/Amiri-Regular.ttf"


def text_of(node):
    """Read text runs and explicit line breaks in source order."""
    return "".join(
        (child.text or "") if child.tag == W + "t" else "\n"
        for child in node.iter()
        if child.tag in {W + "t", W + "br"}
    ).strip()


def paragraph(text, size=11, alignment=TA_RIGHT, width=460, foreground=colors.black):
    """Wrap logical words before shaping each Arabic line."""
    lines = []
    for source_line in text.split("\n"):
        line = ""
        for word in source_line.split():
            candidate = f"{line} {word}".strip()
            shaped = get_display(arabic_reshaper.reshape(candidate))
            if line and pdfmetrics.stringWidth(shaped, "LOMSAmiri", size) > width:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    markup = "<br/>".join(escape(get_display(arabic_reshaper.reshape(line))) for line in lines)
    style = ParagraphStyle(
        "Arabic",
        fontName="LOMSAmiri",
        fontSize=size,
        leading=size * 1.55,
        alignment=alignment,
        textColor=foreground,
    )
    return Paragraph(markup or "&#160;", style)


def table_widths(node, available):
    """Scale the source grid into the available width in right-to-left order."""
    grid = node.find(W + "tblGrid")
    raw = [int(col.get(W + "w", "0")) for col in grid] if grid is not None else []
    if not raw or not sum(raw):
        return []
    return [available * width / sum(raw) for width in reversed(raw)]


def cell_foreground(cell, region: tuple, style: list):
    """Preserve valid source shading and choose the original contrast threshold."""
    shading = cell.find(f"{W}tcPr/{W}shd")
    fill = shading.get(W + "fill", "") if shading is not None else ""
    if not re.fullmatch(r"[0-9a-fA-F]{6}", fill):
        return colors.black
    background = colors.HexColor("#" + fill)
    style.append(("BACKGROUND", *region, background))
    brightness = 0.2126 * background.red + 0.7152 * background.green + 0.0722 * background.blue
    return colors.white if brightness < 0.45 else colors.black


def table_row(row, row_number: int, widths: list, style: list):
    """Render one RTL row with its physical column spans and source cell colors."""
    entries = [""] * len(widths)
    position = len(widths)
    for cell in row.findall(W + "tc"):
        span = cell.find(f"{W}tcPr/{W}gridSpan")
        span = int(span.get(W + "val")) if span is not None else 1
        end = position - 1
        position -= span
        if position < 0:
            break
        region = ((position, row_number), (end, row_number))
        if span > 1:
            style.append(("SPAN", *region))
        foreground = cell_foreground(cell, region, style)
        entries[position] = paragraph(
            text_of(cell),
            8 if len(widths) > 10 else 10,
            TA_CENTER,
            max(10, sum(widths[position : end + 1]) - 7),
            foreground,
        )
    return entries


def pdf_table(node, available):
    """Compose a source-styled table while keeping leading header rows repeatable."""
    widths = table_widths(node, available)
    if not widths:
        return None
    content = []
    style = [
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#8399AA")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]
    header_count = 0
    for row_number, row in enumerate(node.findall(W + "tr")):
        if row.find(f"{W}trPr/{W}tblHeader") is not None and row_number == header_count:
            header_count += 1
        content.append(table_row(row, row_number, widths, style))
    if not content:
        return None
    result = Table(content, colWidths=widths, repeatRows=header_count, splitInRow=1)
    result.setStyle(TableStyle(style))
    return result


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
    for node in body:
        if node.tag == W + "tbl":
            table = pdf_table(node, document.width - 12)
            if table is not None:
                flow.extend([table, Spacer(1, 9)])
        elif node.tag == W + "sdt":
            flow.append(paragraph("جدول المحتويات", 18))
            for entry in node.iter(W + "hyperlink"):
                label = "".join(run.text or "" for run in entry.iter(W + "t"))
                # Word's cached page numbers belong to the source pagination.
                runs = list(entry.iter(W + "t"))
                if runs and (runs[-1].text or "").isdigit():
                    label = label[: -len(runs[-1].text)]
                if label.strip():
                    flow.extend([Spacer(1, 9), paragraph(label, 13, width=document.width - 12)])
        elif node.tag == W + "p":
            text = text_of(node)
            if text and text != "T32022T32022":
                heading = text.startswith(("أ.", "ب.", "ج.", "د.", "1.", "2."))
                entry = paragraph(text, 14 if heading else 11, width=document.width - 12)
                entry.keepWithNext = heading
                spacer = Spacer(1, 5)
                spacer.keepWithNext = heading
                flow.extend([entry, spacer])
            elif any(br.get(W + "type") == "page" for br in node.iter(W + "br")):
                if not isinstance(flow[-1], PageBreak):
                    flow.append(PageBreak())

    def footer(canvas, doc):
        canvas.drawImage(cover if doc.page == 1 else artwork, 0, 0, *A4)
        if doc.page > 1:
            canvas.setFillColor(colors.HexColor("#51478B"))
            canvas.setFont("LOMSAmiri", 11)
            canvas.drawCentredString(A4[0] / 2, 31, str(doc.page))

    document.build(flow, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
