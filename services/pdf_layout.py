"""Shape Arabic paragraphs and preserve native Word table widths and cell shading."""

import re
from xml.sax.saxutils import escape

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT, TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import Paragraph, Table, TableStyle

from .word_xml import W


def text_of(node):
    """Read text runs and explicit line breaks in source order."""
    return "".join(
        (child.text or "") if child.tag == W + "t" else "\n"
        for child in node.iter()
        if child.tag in {W + "t", W + "br"}
    ).strip()


def paragraph(text, size=11, alignment=TA_RIGHT, width=460, foreground=colors.black):
    """Wrap logical words before shaping each Arabic line."""
    lines = wrapped_lines(text, size, width)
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
        span = cell_span(cell)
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


def wrapped_lines(text: str, size: int, width) -> list[str]:
    """Wrap logical source lines before Arabic shaping so explicit blank lines survive."""
    lines = []
    for source_line in text.split("\n"):
        lines.extend(wrapped_line(source_line, size, width))
    return lines


def wrapped_line(source_line: str, size: int, width) -> list[str]:
    """Measure shaped candidate words while retaining logical text for final rendering."""
    lines = []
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
    return lines


def cell_span(cell) -> int:
    """Read the physical Word grid span, defaulting an unmerged cell to one column."""
    span = cell.find(f"{W}tcPr/{W}gridSpan")
    return int(span.get(W + "val")) if span is not None else 1
