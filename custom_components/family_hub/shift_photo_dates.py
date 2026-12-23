"""Reading a shift table: dates, codes and images, with no Home Assistant in it.

What the AI gives back is a list of rows ``{date, weekday, code, rest, certainty}``. The date is
as printed in the table: a whole date, a day and a month, or only a day. This module turns the
rows into real dates (the month and the year are found when the table does not say them), and
matches a printed code to one of the person's shift types. Nothing here keeps or logs a name.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

# The most rows read from one photo (a month has 31 days; this leaves room for a few weeks more).
MAX_ROWS = 100
MAX_CODE = 30
# Days kept from a table: before today and after today. Anything else is not a shift table of
# these days and is left alone.
PAST_DAYS = 62
FUTURE_DAYS = 400
# How many months ahead (and one back) a table without a month is looked for.
MONTHS_AHEAD = 14

CERTAIN = "high"

_ISO = re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$")
_FULL = re.compile(r"^(\d{1,2})[./-](\d{1,2})[./-](\d{4}|\d{2})\.?$")
_DAY_MONTH = re.compile(r"^(\d{1,2})[./-](\d{1,2})[./-]?$")
_DAY = re.compile(r"^(\d{1,2})\.?$")

# What a reader of a small print loses or adds: dots, dashes (of any length) and slashes.
_CODE_SIGNS = re.compile(r"[.\u00b7\u2022\u2024\-\u2010-\u2015\u2212/\\|\u2044]+")
_LOOKALIKES = str.maketrans({"1": "i", "l": "i", "0": "o"})

# The bytes a picture starts with. The type the sender declares is never trusted.
_HEIC_BRANDS = (b"heic", b"heix", b"hevc", b"hevx", b"mif1", b"msf1", b"heim", b"heis")


def sniff_image(data: bytes) -> str | None:
    """The type of a picture, from its first bytes; None for anything that is not one."""
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[4:8] == b"ftyp" and data[8:12] in _HEIC_BRANDS:
        return "image/heic"
    return None


def norm_code(code: Any) -> str:
    """A printed code compared without case, spaces, dots, dashes or slashes: "M.P", "MP", "M P"
    and "m-p" match. A code made only of those signs ("-", "/") stays as it is."""
    text = re.sub(r"\s+", "", str(code or "")).casefold()
    return _CODE_SIGNS.sub("", text) or text


def lookalike_code(code: Any) -> str:
    """The code with the characters a reader mixes up made equal: 1, I and l; 0 and O."""
    return norm_code(code).translate(_LOOKALIKES)


def norm_name(name: Any) -> str:
    return re.sub(r"\s+", " ", str(name or "").strip()).casefold()


@dataclass
class Row:
    """One row of the table, as the AI read it."""

    raw_date: str
    weekday: int | None
    code: str
    rest: bool
    certain: bool


@dataclass
class Reading:
    """What was read from a photo: the rows, and the month and year the table states."""

    rows: list[Row]
    month: int | None
    year: int | None


def _int(value: Any, low: int, high: int) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        return None
    return number if low <= number <= high else None


def read_rows(data: Any) -> Reading | None:
    """The AI's answer as rows, or None when it is not a shift table or does not name the person.
    Anything that is not the expected shape is dropped: the answer is data, never instructions."""
    if not isinstance(data, dict):
        return None
    if data.get("is_shift_roster") is not True or data.get("person_found") is not True:
        return None
    raw_rows = data.get("days")
    if not isinstance(raw_rows, list):
        return None
    rows: list[Row] = []
    for item in raw_rows[:MAX_ROWS]:
        if not isinstance(item, dict):
            continue
        rest = item.get("rest") is True
        code = str(item.get("code") if item.get("code") is not None else "").strip()[:MAX_CODE]
        certainty = str(item.get("certainty") or "").strip().casefold()
        rows.append(
            Row(
                raw_date=str(item.get("date") or "").strip()[:20],
                weekday=_int(item.get("weekday"), 1, 7),
                code=code,
                rest=rest,
                certain=certainty == CERTAIN,
            )
        )
    return Reading(rows, _int(data.get("month"), 1, 12), _int(data.get("year"), 2000, 2100))


def _parse(text: str) -> tuple[int | None, int | None, int] | None:
    """(year, month, day) as far as the printed date says; None if it is not a date."""
    if match := _ISO.match(text):
        return int(match[1]), int(match[2]), int(match[3])
    if match := _FULL.match(text):
        year = int(match[3])
        return (year + 2000 if year < 100 else year), int(match[2]), int(match[1])
    if match := _DAY_MONTH.match(text):
        return None, int(match[2]), int(match[1])
    if match := _DAY.match(text):
        return None, None, int(match[1])
    return None


def _month_add(year: int, month: int, step: int) -> tuple[int, int]:
    index = year * 12 + (month - 1) + step
    return index // 12, index % 12 + 1


def _try_assign(
    parsed: list[tuple[int | None, int | None, int] | None], year: int, month: int
) -> list[date | None]:
    """Dates for the rows, starting from (year, month) for the rows that do not say their own.
    A day that goes back after the end of a month (30, 31, 1, 2...) is the next month."""
    cur_year, cur_month = year, month
    previous = 0
    result: list[date | None] = []
    for item in parsed:
        if item is None:
            result.append(None)
            continue
        item_year, item_month, day = item
        try:
            if item_month is not None:
                result.append(
                    date(item_year if item_year is not None else cur_year, item_month, day)
                )
                continue
            if previous >= 25 and day <= 7 and day < previous:
                cur_year, cur_month = _month_add(cur_year, cur_month, 1)
            previous = day
            result.append(date(cur_year, cur_month, day))
        except ValueError:
            result.append(None)
    return result


def _fits(dates: list[date | None], weekdays: list[int | None]) -> bool:
    pairs = zip(dates, weekdays, strict=False)
    return all(d is None or w is None or d.isoweekday() == w for d, w in pairs)


@dataclass
class Resolved:
    """The dates of the rows (None for a row whose date cannot be read), or the months a table
    might be about when it cannot be told (``ambiguous``)."""

    dates: list[date | None]
    ambiguous: list[tuple[int, int]]


def resolve_dates(
    reading: Reading,
    today: date,
    forced: tuple[int, int] | None = None,
) -> Resolved:
    """Dates for every row. ``forced`` is a (year, month) the person chose; the table's own month
    and year come next; otherwise the nearest month from now on whose days fall on the weekdays
    printed in the table. When that cannot be decided, the likely months are returned instead."""
    parsed = [_parse(row.raw_date) for row in reading.rows]
    weekdays = [row.weekday for row in reading.rows]
    needs_month = any(item is not None and item[1] is None for item in parsed)
    needs_year = any(item is not None and item[0] is None for item in parsed)
    if not needs_month and not needs_year:
        return Resolved(_try_assign(parsed, today.year, today.month), [])
    first_day = next((item[2] for item in parsed if item is not None and item[1] is None), 1)
    if forced is not None:
        return Resolved(_try_assign(parsed, forced[0], forced[1]), [])
    if reading.month is not None:
        months = [
            (year, reading.month)
            for year in (
                [reading.year] if reading.year else [today.year - 1, today.year, today.year + 1]
            )
        ]
        months.sort(key=lambda ym: abs((ym[0] * 12 + ym[1]) - (today.year * 12 + today.month)))
        for year, month in months:
            dates = _try_assign(parsed, year, month)
            if _fits(dates, weekdays):
                return Resolved(dates, [])
        # The weekdays never fit: trust the table's own month, the nearest year.
        return Resolved(_try_assign(parsed, *months[0]), [])
    # No month in the table: the nearest month from now on whose days fit the weekdays.
    weekday_count = sum(1 for w in weekdays if w is not None)
    candidates: list[tuple[int, int]] = []
    for step in range(-1, MONTHS_AHEAD):
        year, month = _month_add(today.year, today.month, step)
        try:
            date(year, month, first_day)
        except ValueError:
            continue
        dates = _try_assign(parsed, year, month)
        if weekday_count >= 2 and _fits(dates, weekdays) and any(d is not None for d in dates):
            candidates.append((year, month))
    if weekday_count >= 2 and candidates:
        # The nearest one in the future; the past month only when nothing else fits.
        future = [c for c in candidates if c >= (today.year, today.month)]
        year, month = (future or candidates)[0]
        return Resolved(_try_assign(parsed, year, month), [])
    likely = [_month_add(today.year, today.month, step) for step in (0, 1, -1)]
    return Resolved([], likely)


def in_range(day: date, today: date) -> bool:
    return today - timedelta(days=PAST_DAYS) <= day <= today + timedelta(days=FUTURE_DAYS)
