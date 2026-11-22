"""Read university BIFF workbooks and Blackboard text exports bearing .xls names."""

from decimal import Decimal
import xlrd

OLE_HEADER = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def legacy_rows(content: bytes) -> list[list[str]]:
    """Read bounded first-sheet literal/cached values without running macros or formulas."""
    book = xlrd.open_workbook(file_contents=content, on_demand=True)
    try:
        sheet = book.sheet_by_index(0)
        if sheet.nrows > 5001 or sheet.ncols > 200:
            raise ValueError("الملف يتجاوز ٥٠٠٠ طالب أو ٢٠٠ عمود.")
        return [[legacy_cell(cell) for cell in sheet.row(i)] for i in range(sheet.nrows)]
    finally:
        book.release_resources()


def legacy_cell(cell) -> str:
    """Preserve textual IDs and remove the spurious .0 from integer numeric cells."""
    if cell.ctype == xlrd.XL_CELL_ERROR:
        raise ValueError("أزل أخطاء Excel قبل الاستيراد.")
    if cell.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
        return ""
    if cell.ctype == xlrd.XL_CELL_NUMBER:
        return format(Decimal(str(cell.value)).normalize(), "f")
    return str(cell.value)


def xls_rows(content: bytes) -> list[list[str]]:
    """Dispatch by content, since Blackboard's XLS export is actually a text table."""
    from .tabular_reader import text_rows

    return legacy_rows(content) if content.startswith(OLE_HEADER) else text_rows(content)
