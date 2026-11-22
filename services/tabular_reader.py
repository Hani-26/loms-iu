"""Bounded plain-table readers for existing CSV, TSV and Excel grade imports."""

import csv
from collections.abc import Callable, Iterable, Sequence
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import ZipFile

from openpyxl import load_workbook

FILE_LIMIT = 2 * 1024 * 1024


def collect_rows(rows: Iterable[Sequence], convert: Callable) -> list[list[str]]:
    """Apply the source-row limits before conversion or blank-row removal."""
    collected = []
    for row in rows:
        if len(collected) >= 5001 or len(row) > 200:
            raise ValueError("الملف يتجاوز ٥٠٠٠ طالب أو ٢٠٠ عمود.")
        collected.append(convert(row))
    return collected


def text_rows(content: bytes) -> list[list[str]]:
    """Detect the existing supported delimiters and preserve textual identifiers."""
    encoding = "utf-16" if content.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    text = content.decode(encoding)
    dialect = csv.Sniffer().sniff(text[:8192], delimiters=",\t;")
    return collect_rows(csv.reader(StringIO(text), dialect), list)


def cell_values(row: Sequence) -> list[str]:
    """Reject executable formulas and error cells before converting literal values."""
    if any(cell.data_type in {"f", "e"} for cell in row):
        raise ValueError("احفظ القيم فقط وأزل الصيغ وأخطاء Excel قبل الاستيراد.")
    return [str(cell.value) if cell.value is not None else "" for cell in row]


def excel_rows(content: bytes) -> list[list[str]]:
    """Read the first worksheet and close its stream even on validation failure."""
    with ZipFile(BytesIO(content)) as archive:
        if sum(item.file_size for item in archive.infolist()) > 20 * 1024 * 1024:
            raise ValueError("ملف Excel كبير جداً.")
    workbook = load_workbook(BytesIO(content), read_only=True, data_only=False)
    try:
        return collect_rows(workbook.worksheets[0].iter_rows(), cell_values)
    finally:
        workbook.close()


def trimmed_rows(rows: list[list[str]]) -> list[list[str]]:
    """Normalize cell whitespace without retaining completely blank source rows."""
    cleaned = []
    for row in rows:
        values = [str(value).strip() for value in row]
        if any(values):
            cleaned.append(values)
    return cleaned


def normalized_table(rows: list[list[str]]) -> list[list[str]]:
    """Trim cells, remove blank rows and require a rectangular populated table."""
    cleaned = trimmed_rows(rows)
    if len(cleaned) < 2 or len(cleaned[0]) < 2:
        raise ValueError("يلزم صف عناوين وصف طالب واحد على الأقل.")
    width = len(cleaned[0])
    if any(len(row) != width for row in cleaned):
        raise ValueError("يجب أن يحتوي كل صف على عدد أعمدة العناوين نفسه.")
    return cleaned


from .legacy_tables import xls_rows

READERS = {
    ".csv": text_rows,
    ".tsv": text_rows,
    ".txt": text_rows,
    ".xlsx": excel_rows,
    ".xls": xls_rows,
}


def read_export(filename: str, content: bytes) -> list[list[str]]:
    """Read a supported grade export with the original limits and diagnostics."""
    if not content or len(content) > FILE_LIMIT:
        raise ValueError("اختر ملفاً لا يتجاوز ٢ ميغابايت.")
    reader = READERS.get(Path(filename).suffix.lower())
    if reader is None:
        raise ValueError("اختر CSV أو TSV أو XLSX.")
    try:
        rows = reader(content)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("تعذر قراءة الملف. صدّره مجدداً من Blackboard.") from exc
    return normalized_table(rows)
