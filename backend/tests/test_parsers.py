import io

import pytest
from openpyxl import Workbook

from lists.parsers import parse_csv, parse_text, parse_uploaded_file, parse_xlsx


def test_parse_text_lowercases_and_deduplicates():
    text = """
    Alice@Example.com, bob@example.com;
    alice@example.com
      CHARLIE@example.com   BOB@EXAMPLE.COM
    """
    assert parse_text(text) == [
        "alice@example.com",
        "bob@example.com",
        "charlie@example.com",
    ]


def test_parse_text_empty():
    assert parse_text("   , ; \n ") == []


def test_parse_csv_with_email_header():
    content = "name,Email,note\nAlice,Alice@Example.com,hi\nBob,bob@example.com,\nDup,alice@example.com,\n"
    assert parse_csv(io.StringIO(content)) == [
        "alice@example.com",
        "bob@example.com",
    ]


def test_parse_csv_without_header_uses_first_column():
    content = "Alice@Example.com\n\nbob@example.com\nALICE@example.com\n"
    assert parse_csv(io.StringIO(content)) == [
        "alice@example.com",
        "bob@example.com",
    ]


def test_parse_csv_handles_bytes_and_bom():
    content = "\ufeffemail\nUser@Example.com\nuser@example.com\n".encode("utf-8")
    assert parse_csv(io.BytesIO(content)) == ["user@example.com"]


def test_parse_csv_empty():
    assert parse_csv(io.StringIO("")) == []


def _make_xlsx_bytes(sheets):
    wb = Workbook()
    first = True
    for title, rows in sheets.items():
        ws = wb.active if first else wb.create_sheet()
        ws.title = title
        first = False
        for row in rows:
            ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def test_parse_xlsx_reads_all_sheets_and_ignores_non_emails():
    xlsx_file = _make_xlsx_bytes(
        {
            "Sheet1": [
                ["Name", "Phone", "Email"],
                ["Alice", "555-1234", "Alice@Example.com"],
                ["Bob", 9876543210, "bob@example.com"],
            ],
            "Sheet2": [
                ["Contact", "Notes"],
                ["alice@example.com", "Duplicate"],
                ["CHARLIE@example.com", "VIP"],
            ],
        }
    )
    assert parse_xlsx(xlsx_file) == [
        "alice@example.com",
        "bob@example.com",
        "charlie@example.com",
    ]


def test_parse_uploaded_file_dispatches_and_rejects_unsupported():
    txt_file = io.BytesIO(b"Alice@Example.com\nbob@example.com\nALICE@example.com\n")
    txt_file.name = "leads.txt"
    assert parse_uploaded_file(txt_file) == ["alice@example.com", "bob@example.com"]

    csv_file = io.BytesIO(b"email\nUser@Example.com\n")
    csv_file.name = "leads.csv"
    assert parse_uploaded_file(csv_file) == ["user@example.com"]

    xlsx_file = _make_xlsx_bytes({"Only": [["user@example.com"], ["Not an email"]]})
    xlsx_file.name = "leads.xlsx"
    assert parse_uploaded_file(xlsx_file) == ["user@example.com"]

    bad_file = io.BytesIO(b"%PDF-1.4")
    bad_file.name = "leads.pdf"
    with pytest.raises(ValueError, match="Unsupported file type"):
        parse_uploaded_file(bad_file)
