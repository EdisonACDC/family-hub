"""A contract or a bill that was loaded: what is certain in it, what must be asked, and which
entry it belongs to. Nothing is ever worked out from a value that was not read: it is asked.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from . import dates, reading
from .book import CLOSED, ExpenseBook, ExpenseError

CONTRACT, BILL = "contract", "bill"
# In the order they are asked.
ASKED = ("amount", "frequency", "start", "minimum", "renews", "notice")
# The AI's fields behind each one (see ``reading``).
_AI_FIELDS = {
    "amount": ("amount",),
    "frequency": ("frequency",),
    "start": ("start",),
    "end": ("end",),
    "minimum": ("minimum_months",),
    "renews": ("renews", "renew_months"),
    "notice": ("notice_count", "notice_unit"),
    "first_payment": ("first_payment",),
    "bill_date": ("bill_date",),
    "contract_number": ("contract_number",),
    "customer_number": ("customer_number",),
    "provider": ("provider",),
}
_LENGTH = re.compile(r"(\d{1,4})(days|weeks|months|years)")


@dataclass
class Document:
    kind: str
    # What was read for certain, as the fields of the form.
    sure: dict[str, Any]
    # The same with the values the AI is not sure of: only to be looked at, or proposed.
    all: dict[str, Any]
    unsure: list[str] = field(default_factory=list)
    renews_known: bool = False

    def value(self, key: str, everything: bool = False) -> Any:
        found = self.all if everything else self.sure
        contract = found.get("contract", {})
        if key == "renews":
            return contract.get("renew_every") if contract.get("renews") else None
        return contract.get(key) if key in ("start", "end", "minimum", "notice") else found.get(key)


def document(answer: Any, categories: set[str]) -> Document:
    """The AI's answer, with what it is not sure of kept apart."""
    everything = reading.propose(answer, categories)
    marked = answer.get("unsure")
    unsure = [k for k in reading.UNSURE if isinstance(marked, list) and k in marked]
    contract = everything.get("contract", {})
    if contract.get("start") and contract.get("end") and contract["end"] < contract["start"]:
        # One of the two was read wrong, and nobody can say which.
        unsure = [*unsure, *(k for k in ("start", "end") if k not in unsure)]
    hidden = {name for key in unsure for name in _AI_FIELDS[key]}
    try:
        sure = reading.propose({k: v for k, v in answer.items() if k not in hidden}, categories)
    except ExpenseError:
        sure = {}
    kind = answer.get("kind")
    if kind not in (CONTRACT, BILL):
        kind = BILL if everything.get("bill_date") and not contract else CONTRACT
    known = isinstance(answer.get("renews"), bool) and "renews" not in unsure
    return Document(kind, sure, everything, unsure, known)


def missing(doc: Document) -> list[str]:
    """What must be asked about a new contract."""
    contract = doc.sure.get("contract", {})
    found = []
    frequency = doc.sure.get("frequency")
    if doc.sure.get("amount") is None and frequency != dates.VARIABLE:
        found.append("amount")
    if not frequency:
        found.append("frequency")
    ended = contract.get("end")
    if not contract.get("start") and not (ended and doc.sure.get("charge_from")):
        found.append("start")
    if not ended and not contract.get("minimum"):
        found.append("minimum")
    if not doc.renews_known:
        found.append("renews")
    over = doc.renews_known and not contract.get("renews") and ended
    if not contract.get("notice") and not over:
        found.append("notice")
    return found


def still_missing(item: dict[str, Any], by_hand: bool) -> list[str]:
    """What an entry lacks after a change. In the form ``by_hand`` the frequency and the renewal
    always have a value: the person saw them."""
    contract = item["contract"]
    filled = {
        "amount": item["amount"] is not None or item["frequency"] == dates.VARIABLE,
        "frequency": by_hand,
        "start": bool(contract["start"]),
        "minimum": bool(contract["minimum"] or contract["end"]),
        "renews": by_hand,
        "notice": bool(contract["notice"]),
    }
    return [key for key in item.get("missing", []) if not filled[key]]


# ----- the answers ------------------------------------------------------------------------------


def _code(value: dict[str, Any]) -> str:
    return f"{value['n']}{value['unit']}"


def options(item: dict[str, Any], key: str) -> list[str]:
    """The most likely answers, first the one the document seemed to say. An amount or a date
    that was not read has none: it is written in the entry."""
    maybe = item.get("maybe", {}).get(key)
    likely = {
        "frequency": ["monthly", "yearly", "quarterly"],
        "minimum": ["12months", "24months", "none"],
        "renews": ["12months", "1months", "no"],
        "notice": ["1months", "3months", "none"],
    }.get(key, [])
    if maybe not in (None, ""):
        first = _code(maybe) if isinstance(maybe, dict) else str(maybe)
        likely = [first, *(x for x in likely if x != first)]
    return likely[:3]


def answer(book: ExpenseBook, item: dict[str, Any], key: Any, value: Any, today: date) -> None:
    """The answer to a question about an entry."""
    if key not in item.get("missing", []):
        raise ExpenseError("not_found", 404)
    text = str(value if value is not None else "").strip()
    contract = dict(item["contract"])
    raw: dict[str, Any] = {**item, "contract": contract}
    also = {key}
    length = _LENGTH.fullmatch(text)
    if key in ("minimum", "notice", "renews"):
        if length:
            found = {"n": int(length[1]), "unit": length[2]}
            contract["renew_every" if key == "renews" else key] = found
            if key == "renews":
                contract["renews"] = True
        elif text != ("no" if key == "renews" else "none"):
            raise ExpenseError("invalid")
        elif key == "minimum":
            # Without an end there is nothing that could renew.
            also.add("renews")
    elif key == "start":
        contract["start"] = text
        if not dates.parse(text):
            raise ExpenseError("date_invalid")
        raw["charge_from"] = raw["charge_from"] or text
    elif key == "frequency":
        if text not in dates.ALL_FREQUENCIES:
            raise ExpenseError("invalid")
        raw["frequency"] = text
        raw["amount"] = item.get("held", raw["amount"])
        if text == dates.VARIABLE:
            also.add("amount")
    else:
        try:
            amount = float(text.replace(",", "."))
        except ValueError:
            raise ExpenseError("invalid") from None
        if "frequency" in item["missing"]:
            item["held"] = book.clean_amount(amount)
        else:
            raw["amount"] = amount
    left = [k for k in item["missing"] if k not in also]
    everyone = {*item["notify"], *item["payers"], *item["beneficiaries"], item["holder"]}
    book.save_item(raw, today, everyone, everyone, by_hand=False)
    item["missing"] = left
    item["maybe"] = {k: v for k, v in item.get("maybe", {}).items() if k in left}
    if "frequency" not in left:
        item.pop("held", None)
    book.restart_history(item, today)


# ----- which entry ------------------------------------------------------------------------------


def _plain(text: Any) -> str:
    return re.sub(r"[\W_]+", "", str(text or "").casefold())


_FORMS = re.compile(
    r"\b(?:gmbh|ag|se|kg|co|mbh|ug|ev|spa|srl|sas|snc|ltd|plc|inc|llc|sa|bv|deutschland|italia)\b"
)


def _company(text: Any) -> str:
    """A provider without its legal form: "Esempio GmbH & Co. KG" is "Esempio"."""
    whole = str(text or "").casefold()
    return _plain(_FORMS.sub(" ", whole.replace(".", ""))) or _plain(whole)


def same_provider(one: Any, two: Any) -> bool:
    a, b = sorted((_company(one), _company(two)), key=len)
    return bool(a) and (a == b or (len(a) >= 4 and b.startswith(a)))


def _open(book: ExpenseBook) -> list[dict[str, Any]]:
    return [i for i in book.items.values() if i["status"] != CLOSED]


def same_contract(book: ExpenseBook, sure: dict[str, Any]) -> dict[str, Any] | None:
    """The entry of the same contract: same provider and same contract number."""
    number = _plain(sure.get("contract_number"))
    if not number:
        return None
    return next(
        (
            i
            for i in _open(book)
            if _plain(i["contract_number"]) == number
            and same_provider(i["provider"], sure.get("provider"))
        ),
        None,
    )


def _numbers(found: dict[str, Any]) -> set[str]:
    return {_plain(found.get(k)) for k in ("contract_number", "customer_number")} - {""}


def entry_of_bill(
    book: ExpenseBook, sure: dict[str, Any], everything: dict[str, Any]
) -> tuple[dict[str, Any] | None, list[str]]:
    """The entry a bill is of (same provider, and same customer or contract number); else the ones
    it could be of, the most likely first."""
    numbers = _numbers(sure)
    ranked: list[tuple[int, str]] = []
    for item in _open(book):
        provider = same_provider(item["provider"], sure.get("provider"))
        shared = bool(numbers & _numbers(item))
        if provider and shared:
            return item, []
        score = (
            4 * shared
            + 2 * same_provider(item["provider"], everything.get("provider"))
            + (item["category"] == everything.get("category", "") != "other")
        )
        if score:
            ranked.append((-score, item["id"]))
    return None, [key for _, key in sorted(ranked, key=lambda r: r[0])[:3]]


def label(item: dict[str, Any]) -> str:
    """ "Internet Telekom": the name, with the provider when the name does not say it."""
    name, provider = str(item.get("name") or ""), str(item.get("provider") or "")
    if not provider or _company(provider) in _plain(name):
        return name or provider
    return f"{name} {provider}".strip()
