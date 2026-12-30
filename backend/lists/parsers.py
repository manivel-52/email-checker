import csv
import io
import re


def _clean_and_dedupe(values):
    seen = set()
    result = []
    for value in values:
        email = value.strip().lower()
        if email and email not in seen:
            seen.add(email)
            result.append(email)
    return result


def parse_text(text):
    parts = re.split(r"[\s,;]+", text)
    return _clean_and_dedupe(parts)


def parse_csv(file_obj):
    content = file_obj.read()
    if isinstance(content, bytes):
        content = content.decode("utf-8-sig")

    reader = list(csv.reader(io.StringIO(content)))
    if not reader:
        return []

    header = [col.strip().lower() for col in reader[0]]
    if "email" in header:
        col_index = header.index("email")
        rows = reader[1:]
    else:
        col_index = 0
        rows = reader

    raw_emails = [row[col_index] for row in rows if len(row) > col_index]
    return _clean_and_dedupe(raw_emails)
