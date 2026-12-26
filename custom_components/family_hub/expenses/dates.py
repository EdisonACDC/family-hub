"""The dates of a contract and of its payments.

A term is counted with its *exclusive* end (the first day after it): "12 months from 1 April 2026"
is over on 1 April 2027 and its last day is 31 March 2027. Months are always added to the first
date and never one after the other, so 31 January + 1 month + 1 month is 31 March, not 28 March.
"""

from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

UNITS = ("days", "weeks", "months", "years")
# Payments a year and the step between two of them.
FREQUENCIES: dict[str, tuple[float, int, str]] = {
    "weekly": (52, 1, "weeks"),
    "monthly": (12, 1, "months"),
    "bimonthly": (6, 2, "months"),
    "quarterly": (4, 3, "months"),
    "halfyearly": (2, 6, "months"),
    "yearly": (1, 1, "years"),
}
ONCE = "once"
VARIABLE = "variable"
ALL_FREQUENCIES = (*FREQUENCIES, ONCE, VARIABLE)
# A contract that renews for less than this can be left at any time: its last day to cancel
# comes back every month, and a notice every month would only be noise.
SHORT_RENEWAL_DAYS = 60
_MAX_STEPS = 6000


def add(day: date, count: int, unit: str) -> date:
    """``day`` moved by a number of days, weeks, months or years (negative: before). A day that the
    month does not have becomes its last one (31 January + 1 month: 28 or 29 February)."""
    if unit == "days":
        return day + timedelta(days=count)
    if unit == "weeks":
        return day + timedelta(weeks=count)
    months = day.year * 12 + day.month - 1 + count * (12 if unit == "years" else 1)
    year, month = divmod(months, 12)
    return date(year, month + 1, min(day.day, monthrange(year, month + 1)[1]))


def parse(value: Any) -> date | None:
    if isinstance(value, str) and len(value) == 10:
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
    return None


def _length(value: Any) -> tuple[int, str] | None:
    if isinstance(value, dict) and value.get("n"):
        return int(value["n"]), str(value["unit"])
    return None


@dataclass(frozen=True)
class Term:
    """One term of a contract: its last day, and the last day to give notice for it."""

    index: int
    end: date
    cancel_by: date


def _base_end(contract: dict[str, Any]) -> date | None:
    """The first day after the first term, or None for a contract without an end."""
    end = parse(contract.get("end"))
    if end is not None:
        return end + timedelta(days=1)
    start = parse(contract.get("start"))
    minimum = _length(contract.get("minimum"))
    if start is not None and minimum is not None:
        return add(start, *minimum)
    return None


def term(contract: dict[str, Any], index: int) -> Term | None:
    """The term number ``index`` (0 is the first one, 1 after one renewal...)."""
    base = _base_end(contract)
    if base is None:
        return None
    after = base
    if index:
        renew = _length(contract.get("renew_every"))
        if not contract.get("renews") or renew is None:
            return None
        after = add(base, renew[0] * index, renew[1])
    notice = _length(contract.get("notice"))
    start_of_notice = add(after, -notice[0], notice[1]) if notice else after
    return Term(index, after - timedelta(days=1), start_of_notice - timedelta(days=1))


def _first(contract: dict[str, Any], wanted: Any) -> Term | None:
    for index in range(_MAX_STEPS):
        found = term(contract, index)
        if found is None:
            return None
        if wanted(found):
            return found
    return None


def current_term(contract: dict[str, Any], today: date) -> Term | None:
    """The term that runs today; None without an end, or when it is over and does not renew."""
    return _first(contract, lambda t: t.end >= today)


def next_cancel(contract: dict[str, Any], today: date) -> Term | None:
    """The first term that can still be cancelled in time: its ``cancel_by`` is the last day to
    cancel. When the notice for this term is over, that is the term after the renewal."""
    return _first(contract, lambda t: t.cancel_by >= today)


def cancel_worth_a_notice(contract: dict[str, Any], found: Term) -> bool:
    """False for the renewals of a contract that can be left every month."""
    if found.index == 0:
        return True
    renew = _length(contract.get("renew_every"))
    assert renew is not None
    return (add(date(2001, 1, 1), *renew) - date(2001, 1, 1)).days >= SHORT_RENEWAL_DAYS


def end_if_cancelled(contract: dict[str, Any], sent: date) -> date | None:
    """The day the contract ends when the notice is given on ``sent``. A contract without an end
    is over after its notice; None when nothing is known."""
    if _base_end(contract) is not None:
        found = next_cancel(contract, sent) or current_term(contract, sent)
        return found.end if found else None
    notice = _length(contract.get("notice"))
    return add(sent, *notice) if notice else None


def charges(frequency: str, first: date | None, start: date, end: date) -> list[date]:
    """The payment days from ``start`` to ``end``, both included."""
    if first is None or end < start:
        return []
    if frequency == ONCE:
        return [first] if start <= first <= end else []
    if frequency not in FREQUENCIES:
        return []
    _, count, unit = FREQUENCIES[frequency]
    # Straight to a little before the first one wanted.
    step_days = {"weeks": 7, "months": 31, "years": 366}[unit] * count
    index = max(0, (start - first).days // step_days - 1)
    found: list[date] = []
    while True:
        day = add(first, count * index, unit)
        if day > end:
            return found
        if day >= start:
            found.append(day)
        index += 1


def next_charge(frequency: str, first: date | None, today: date) -> date | None:
    """The next payment day, today included."""
    found = charges(frequency, first, today, add(today, 14, "months"))
    if found:
        return found[0]
    # A single payment, the due date of a bill, or a first payment far ahead.
    return first if first is not None and first >= today else None


def yearly_cost(amount: float, frequency: str) -> float:
    """What a fixed amount costs in a year (0 for a single payment)."""
    return round(amount * FREQUENCIES[frequency][0], 2) if frequency in FREQUENCIES else 0.0
