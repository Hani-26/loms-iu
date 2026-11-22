"""Bounded CSV/XLSX decoding for atomic roster import (NFR10)."""

import csv
from collections.abc import Iterator, Sequence
from io import BytesIO, StringIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile
from lxml.etree import XMLSyntaxError
from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException


def _worksheet_rows(content: bytes) -> Iterator[Sequence[object]]:
    """Read actual worksheet cells even when a spreadsheet editor saved stale dimensions."""
    with ZipFile(BytesIO(content)) as archive:
        if sum(entry.file_size for entry in archive.infolist()) > 40 * 1024 * 1024:
            raise ValueError("ملف Excel كبير جداً بعد فك الضغط")
    book = load_workbook(BytesIO(content), read_only=True, data_only=False)
    try:
        sheet = book.worksheets[0]
        # Some faculty workbooks report A1 as the used range despite containing later rows.
        sheet.reset_dimensions()
        yield from sheet.iter_rows(values_only=True)
    finally:
        # Parsing can fail midway through iteration; always release the workbook's ZIP handle.
        book.close()


def _file_rows(filename: str, content: bytes) -> Iterator[Sequence[object]]:
    """Decode the supported file types and translate file-reader errors for the import form."""
    suffix = Path(filename).suffix.lower()
    try:
        if suffix == ".csv":
            yield from csv.reader(StringIO(content.decode("utf-8-sig")), strict=True)
        elif suffix == ".xlsx":
            yield from _worksheet_rows(content)
        elif suffix in {".xls", ".tsv", ".txt"}:
            from .tabular_reader import read_export

            yield from read_export(filename, content)
        else:
            raise ValueError("اختر ملف CSV أو XLSX")
    except (
        UnicodeError,
        csv.Error,
        BadZipFile,
        KeyError,
        IndexError,
        XMLSyntaxError,
        InvalidFileException,
        OSError,
    ) as exc:
        raise ValueError("تعذر قراءة ملف الطلاب") from exc
