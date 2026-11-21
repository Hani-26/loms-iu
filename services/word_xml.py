"""Format-preserving operations on native Word XML cells."""

from lxml import etree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def set_text(cell: etree._Element, value: str, index: int = 0) -> None:
    """Replace cell text while retaining the source paragraph and run properties."""
    texts = list(cell.iter(W + "t"))
    if index >= len(texts):
        paragraph = next(cell.iter(W + "p"))
        run = etree.SubElement(paragraph, W + "r")
        while index >= len(texts):
            texts.append(etree.SubElement(run, W + "t"))
    target = texts[index]
    # Preserve prefix runs in labeled cover cells while clearing the previous value's runs.
    for item in texts[index:]:
        item.text = ""
    # Word otherwise displays a content control's placeholder instead of its populated text.
    clear_placeholder(cell)
    target.set(XML_SPACE, "preserve")
    write_lines(target, value)


def cells(row: etree._Element) -> list:
    """Return physical cells, including merged cells only once."""
    return row.findall(W + "tc")


def has_text(element: etree._Element) -> bool:
    """Check visible text across Word runs without counting blank formatting."""
    return any((node.text or "").strip() for node in element.iter(W + "t"))


def clear_placeholder(cell: etree._Element) -> None:
    """Make populated content-control text visible in Word."""
    for item in cell.iter(W + "sdtPr"):
        for flag in item.findall(W + "showingPlcHdr"):
            item.remove(flag)


def write_lines(target: etree._Element, value: str) -> None:
    """Encode multiline cell text with explicit Word breaks and preserved spaces."""
    lines = str(value).split("\n")
    target.text = lines[0]
    # XML text newlines do not render as Word line breaks; emit explicit break elements.
    for line in lines[1:]:
        separator = etree.Element(W + "br")
        target.addnext(separator)
        target = etree.Element(W + "t", {XML_SPACE: "preserve"})
        target.text = line
        separator.addnext(target)
