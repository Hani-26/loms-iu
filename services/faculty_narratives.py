"""Populate optional narrative tables and remove the obsolete blank evidence page."""

from lxml import etree
from .word_xml import W, cells, set_text, has_text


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
