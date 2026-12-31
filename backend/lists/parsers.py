import csv
import io
import re
from pathlib import Path

from openpyxl import load_workbook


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


def parse_xlsx(file_obj):
    workbook = load_workbook(file_obj, read_only=True, data_only=True)
    try:
        raw_emails = []
        for sheet in workbook.worksheets:
            for row in sheet.iter_rows(values_only=True):
                for cell in row:
                    if isinstance(cell, str) and "@" in cell:
                        raw_emails.append(cell)
        return _clean_and_dedupe(raw_emails)
    finally:
        workbook.close()


def parse_uploaded_file(file_obj):
    ext = Path(getattr(file_obj, "name", "")).suffix.lower()

    if ext == ".csv":
        return parse_csv(file_obj)
    if ext == ".xlsx":
        return parse_xlsx(file_obj)
    if ext == ".txt":
        content = file_obj.read()
        if isinstance(content, bytes):
            content = content.decode("utf-8-sig")
        return parse_text(content)

    raise ValueError("Unsupported file type. Please upload a .csv, .xlsx, or .txt file.")
