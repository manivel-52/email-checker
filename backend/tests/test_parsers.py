import io

from lists.parsers import parse_csv, parse_text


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
