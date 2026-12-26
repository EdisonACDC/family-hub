"""The payments as a CSV file, and a CSV file (a bank statement, a spreadsheet) as payments."""

from __future__ import annotations

import csv
import io
import re
from datetime import date
from typing import Any

from .guard import mask

MAX_CSV_CHARS = 1_500_000
MAX_ROWS = 5000
PREVIEW_ROWS = 8
COLUMNS = ("date", "name", "category", "provider", "amount", "currency", "note")
HEADERS = {
    "it": ("Data", "Voce", "Categoria", "Fornitore", "Importo", "Valuta", "Note"),
    "de": ("Datum", "Eintrag", "Kategorie", "Anbieter", "Betrag", "Währung", "Notiz"),
    "en": ("Date", "Item", "Category", "Provider", "Amount", "Currency", "Note"),
}
# The words a column's name begins with, in the languages of Family Hub: only a first guess, the
# person chooses the columns.
_GUESSES = {
    "date": ("data", "datum", "date", "buchungstag", "booking", "valuta", "wert"),
    "amount": ("importo", "betrag", "amount", "umsatz", "addebit", "uscite", "soll", "debit"),
    "name": (
        "voce",
        "eintrag",
        "item",
        "beneficiario",
        "empfänger",
        "begünstigter",
        "payee",
        "name",
        "descrizione",
        "beschreibung",
        "description",
        "causale",
        "verwendungszweck",
        "buchungstext",
        "merchant",
        "details",
    ),
    "category": ("categoria", "kategorie", "category"),
    "note": ("note", "notiz", "memo", "commento", "bemerkung"),
}


class CsvError(ValueError):
    """``code`` says why a file cannot be used."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _safe(text: str) -> str:
    """A cell that a spreadsheet would run as a formula is written as text."""
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def _number(value: float, language: str) -> str:
    text = f"{value:.2f}"
    return text if language == "en" else text.replace(".", ",")


def export(rows: list[dict[str, Any]], language: str, currency: str) -> str:
    """The payments, oldest first. With a semicolon and a decimal comma for Italian and German, as
    their spreadsheets read them; the mark at the start says the file is UTF-8."""
    out = io.StringIO()
    writer = csv.writer(out, delimiter="," if language == "en" else ";", lineterminator="\r\n")
    writer.writerow(HEADERS.get(language, HEADERS["en"]))
    for row in rows:
        writer.writerow(
            [
                row["date"],
                *(_safe(str(row.get(key) or "")) for key in ("name", "category", "provider")),
                _number(row["amount"], language),
                currency,
                _safe(str(row.get("note") or "")),
            ]
        )
    return "\ufeff" + out.getvalue()


def _table(text: str) -> list[list[str]]:
    if not isinstance(text, str) or len(text) > MAX_CSV_CHARS:
        raise CsvError("too_large")
    text = text.lstrip("\ufeff")
    lines = [line for line in text.splitlines() if line.strip()][:20]
    if not lines:
        raise CsvError("csv_empty")

    def spread(delimiter: str) -> tuple[int, int]:
        widths = [len(row) for row in csv.reader(lines, delimiter=delimiter)]
        best = max(widths)
        return (widths.count(best) if best > 1 else 0, best)

    delimiter = max(";,\t|", key=spread)
    try:
        rows = [
            [cell.strip() for cell in row]
            for row in csv.reader(io.StringIO(text), delimiter=delimiter)
            if any(cell.strip() for cell in row)
        ]
    except csv.Error as err:
        raise CsvError("csv_unreadable") from err
    width = max(len(row) for row in rows[:50])
    if width < 2:
        raise CsvError("csv_unreadable")
    # A bank writes a few lines about the account before the table: the table starts at the first
    # line that is as wide as the rest.
    first = next(i for i, row in enumerate(rows) if len(row) == width)
    rows = rows[first:]
    if len(rows) > MAX_ROWS + 1:
        raise CsvError("too_large")
    return [row + [""] * (width - len(row)) for row in rows]


def parse_amount(text: str) -> float | None:
    """1.234,56 and 1,234.56, with a sign, a currency or brackets around it."""
    clean = re.sub(r"[^\d,.\-+()−]", "", text).replace("−", "-")
    negative = clean.startswith(("-", "(")) or clean.endswith("-")
    digits = clean.strip("()+-")
    if not re.search(r"\d", digits):
        return None
    last = max(digits.rfind(","), digits.rfind("."))
    if last != -1:
        after = len(digits) - last - 1
        marks = re.findall(r"[,.]", digits)
        # "1.234" is a thousand and "1.234.567" millions; "1,5" and "12,50" are decimals.
        one = len(marks) == 1
        thousand = one and after == 3 and last <= 3 and digits[0] != "0"
        if thousand or (not one and len(set(marks)) == 1):
            digits = re.sub(r"[,.]", "", digits)
        else:
            digits = re.sub(r"[,.]", "", digits[:last]) + "." + digits[last + 1 :]
    try:
        value = float(digits)
    except ValueError:
        return None
    return -value if negative else value


def parse_date(text: str, month_first: bool = False) -> date | None:
    text = text.strip()
    try:
        if match := re.match(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", text):
            return date(*(int(part) for part in match.groups()))
        if match := re.match(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4}|\d{2})(?!\d)", text):
            first, second, year = (int(part) for part in match.groups())
            year += 2000 if year < 100 else 0
            return date(year, first, second) if month_first else date(year, second, first)
    except ValueError:
        return None
    return None


def preview(text: str) -> dict[str, Any]:
    """The columns, the first rows and a first guess of what each column is."""
    rows = _table(text)
    header = rows[0]
    guess: dict[str, int] = {}
    for key, words in _GUESSES.items():
        for word in words:
            found = [i for i, cell in enumerate(header) if cell.casefold().startswith(word)]
            found = [i for i in found if i not in guess.values()]
            if found:
                guess[key] = found[0]
                break
    return {
        "columns": [mask(cell)[:60] for cell in header],
        "rows": [[mask(cell)[:120] for cell in row] for row in rows[1 : PREVIEW_ROWS + 1]],
        "count": len(rows) - 1,
        "guess": guess,
    }


def read(text: str, mapping: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    """The payments of a file with the columns chosen, and how many rows had no usable date or
    amount. ``only_out``: in a bank statement only what was paid (the negative amounts)."""
    rows = _table(text)
    width = len(rows[0])
    columns: dict[str, int] = {}
    for key in ("date", "amount", "name", "category", "note"):
        index = mapping.get(key)
        if index is None or index == -1:
            continue
        if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < width:
            raise CsvError("csv_columns")
        columns[key] = index
    if not {"date", "amount", "name"} <= set(columns):
        raise CsvError("csv_columns")
    found, skipped = [], 0
    for row in rows[1:]:
        day = parse_date(row[columns["date"]], bool(mapping.get("month_first")))
        amount = parse_amount(row[columns["amount"]])
        if day is None or amount is None or amount == 0 or not 1990 <= day.year <= 2100:
            skipped += 1
            continue
        if mapping.get("only_out") and amount > 0:
            skipped += 1
            continue
        found.append(
            {
                "date": day.isoformat(),
                "amount": round(abs(amount), 2),
                "name": mask(re.sub(r"\s+", " ", row[columns["name"]]))[:100],
                "category": row[columns["category"]][:60] if "category" in columns else "",
                "note": mask(row[columns["note"]])[:200] if "note" in columns else "",
            }
        )
    return found, skipped
