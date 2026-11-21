"""Preserve accepted formats, textual IDs and rejected-file boundaries during refactoring."""

from io import BytesIO

from openpyxl import Workbook
import pytest

from services.blackboard import read_export


@pytest.mark.parametrize("delimiter", [",", "\t", ";"])
def test_delimited_values_keep_textual_ids_and_drop_blank_rows(delimiter):
    text = f" ID {delimiter} Grade \n 00123 {delimiter} A+ \n{delimiter}\n"
    assert read_export("marks.csv", text.encode("utf-8-sig")) == [["ID", "Grade"], ["00123", "A+"]]


def workbook_bytes(rows):
    book = Workbook()
    for row in rows:
        book.active.append(row)
    output = BytesIO()
    book.save(output)
    book.close()
    return output.getvalue()


def test_excel_preserves_literal_ids_and_zero_marks():
    content = workbook_bytes([["ID", "Mark"], ["0007", 0]])
    assert read_export("marks.xlsx", content) == [["ID", "Mark"], ["0007", "0"]]


@pytest.mark.parametrize("value", ["=1+1", "#DIV/0!"])
def test_excel_formula_and_error_cells_are_rejected(value):
    with pytest.raises(ValueError, match="Excel"):
        read_export("marks.xlsx", workbook_bytes([["ID", "Mark"], ["0007", value]]))


def test_exact_text_row_limit_includes_header_and_counts_blank_source_rows():
    accepted = b"ID,Mark\n" + b"001,8\n" * 5000
    assert len(read_export("marks.csv", accepted)) == 5001
    for extra in (b"002,9\n", b",\n"):
        with pytest.raises(ValueError):
            read_export("marks.csv", accepted + extra)


def test_text_column_limit_and_unequal_row_widths_are_rejected():
    for content in (
        b"ID,Mark\n001,8,9\n",
        (",".join(str(i) for i in range(201)) + "\n" + ",".join("8" for _ in range(201))).encode(),
    ):
        with pytest.raises(ValueError):
            read_export("marks.csv", content)


@pytest.mark.parametrize(
    "filename,content",
    [
        ("marks.ods", b"ID,Mark\n001,8"),
        ("marks.xlsx", b"not an Excel archive"),
        ("marks.csv", b"\xffID,Mark\n001,8"),
    ],
)
def test_unreadable_files_are_rejected_with_a_user_correctable_error(filename, content):
    with pytest.raises(ValueError):
        read_export(filename, content)
