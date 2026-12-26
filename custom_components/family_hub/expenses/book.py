"""The family's expenses: the entries, the payments, the summaries and which notices are due.

``ExpenseBook`` works on one plain dictionary (what is stored) and is told what day it is. Every
value that comes from a page is checked here, whoever sends it.
"""

from __future__ import annotations

import math
import re
import uuid
from datetime import date, datetime, timedelta
from typing import Any

from . import csvio, dates
from .guard import has_iban, has_payment_number

MAX_ITEMS = 500
MAX_PAYMENTS = 20000
MAX_AMOUNT = 10_000_000
CHASE_DAYS = 14
FILE_KINDS = ("contract", "bill", "letter", "confirmation", "other")
SEND_METHODS = ("registered", "pec", "email", "online", "hand", "")
CHANNELS = ("phone", "tablet", "alexa")
ACTIVE, CANCELLING, CLOSED = "active", "cancelling", "closed"
# While one of these is not known, the last day to cancel is not worked out.
NEEDED_TO_CANCEL = {"start", "minimum", "renews", "notice"}
MESSAGE_DAYS = 3

# id, icon, colour, and its name in Italian, German and English.
DEFAULT_CATEGORIES = (
    ("home", "🏠", "#0EA5E9", "Casa", "Wohnen", "Home"),
    ("energy", "💡", "#F59E0B", "Energia", "Energie", "Energy"),
    (
        "internet",
        "📶",
        "#6366F1",
        "Internet e telefono",
        "Internet und Telefon",
        "Internet and phone",
    ),
    ("insurance", "🛡️", "#0D9488", "Assicurazioni", "Versicherungen", "Insurance"),
    (
        "subscriptions",
        "🎬",
        "#DB2777",
        "Abbonamenti e streaming",
        "Abos und Streaming",
        "Subscriptions and streaming",
    ),
    ("car", "🚗", "#DC2626", "Auto", "Auto", "Car"),
    ("health", "❤️", "#E11D48", "Salute", "Gesundheit", "Health"),
    ("school", "🎒", "#7C3AED", "Scuola", "Schule", "School"),
    ("loans", "🏦", "#475569", "Finanziamenti", "Kredite", "Loans"),
    ("other", "📌", "#64748B", "Altro", "Sonstiges", "Other"),
)
OTHER = "other"
SUBSCRIPTIONS = "subscriptions"

DEFAULT_SETTINGS: dict[str, Any] = {
    "enabled": False,
    "currency": "EUR",
    # "Indirizzo per le lettere" (Family): who writes the letters lives here.
    "address": "",
    # Days before, and the day itself (0).
    "cancel_days": [30, 7, 0],
    "end_days": [30, 7, 0],
    "review_days": 45,
    "charge_days": 0,
    "channels": ["phone", "alexa"],
    "sensors": False,
    "show_charges": False,
    # A contract or a bill that is loaded is saved without a page to confirm.
    "auto_save": True,
}

_COLOR = re.compile(r"#[0-9A-Fa-f]{6}")
_EMAIL = re.compile(r"[^\s@<>\"',;:]+@[^\s@<>\"',;:]+\.[^\s@<>\"',;:.]{2,}")
_URL = re.compile(r"https?://[^\s<>\"']+")
_CLIENT_ID = re.compile(r"[0-9a-f]{32}")


class ExpenseError(ValueError):
    """A request that is refused; ``code`` is all that is told."""

    def __init__(self, code: str, status: int = 422) -> None:
        super().__init__(code)
        self.code = code
        self.status = status
        # Why asking the AI again would not help ("key", "model"...), or "".
        self.final = ""


def new_data() -> dict[str, Any]:
    return {
        "settings": {},
        "items": {},
        "payments": {},
        "notices": {},
        "loads": [],
        "messages": [],
    }


def _new_id() -> str:
    return uuid.uuid4().hex


def _text(value: Any, limit: int, lines: bool = False) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ExpenseError("invalid")
    text: str = re.sub(r"[^\S\n]+", " ", value.replace("\r\n", "\n"))
    if not lines:
        text = text.replace("\n", " ")
    text = "".join(c for c in text if c == "\n" or c.isprintable()).strip()
    if len(text) > limit:
        raise ExpenseError("text_too_long")
    return text


def _amount(value: Any, needed: bool = False) -> float | None:
    if value is None or value == "":
        if needed:
            raise ExpenseError("amount_missing")
        return None
    if isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value):
        raise ExpenseError("invalid")
    if not 0 <= value <= MAX_AMOUNT:
        raise ExpenseError("amount_range")
    return round(float(value), 2)


def _day(value: Any) -> str:
    if not value:
        return ""
    found = dates.parse(value)
    if found is None or not 1990 <= found.year <= 2100:
        raise ExpenseError("date_invalid")
    return found.isoformat()


def _length(value: Any) -> dict[str, Any] | None:
    if not value:
        return None
    if not isinstance(value, dict):
        raise ExpenseError("invalid")
    number, unit = value.get("n"), value.get("unit")
    if number in (None, 0, ""):
        return None
    if isinstance(number, bool) or not isinstance(number, int) or unit not in dates.UNITS:
        raise ExpenseError("invalid")
    if not 1 <= number <= {"days": 1000, "weeks": 200, "months": 240, "years": 30}[unit]:
        raise ExpenseError("invalid")
    return {"n": number, "unit": unit}


def _days_list(value: Any) -> list[int]:
    if not isinstance(value, list) or len(value) > 5:
        raise ExpenseError("invalid")
    if not all(isinstance(d, int) and not isinstance(d, bool) and 0 <= d <= 365 for d in value):
        raise ExpenseError("invalid")
    return sorted(set(value), reverse=True)


def _no_numbers(text: str, strict: bool = False) -> str:
    if has_payment_number(text, strict):
        raise ExpenseError("card_number")
    return text


class ExpenseBook:
    def __init__(self, data: dict[str, Any] | None = None) -> None:
        self.data = {**new_data(), **(data or {})}

    # ----- settings --------------------------------------------------------------------------

    @property
    def items(self) -> dict[str, dict[str, Any]]:
        return self.data["items"]  # type: ignore[no-any-return]

    @property
    def payments(self) -> dict[str, dict[str, Any]]:
        return self.data["payments"]  # type: ignore[no-any-return]

    @property
    def settings(self) -> dict[str, Any]:
        return {**DEFAULT_SETTINGS, **self.data["settings"]}

    @property
    def enabled(self) -> bool:
        return bool(self.settings["enabled"])

    def categories(self, language: str = "en") -> list[dict[str, str]]:
        """The categories with their names: the family's own name, else the language's."""
        column = {"it": 3, "de": 4}.get(language, 5)
        names = {row[0]: row[column] for row in DEFAULT_CATEGORIES}
        stored = self.data["settings"].get("categories") or [
            {"id": row[0], "name": "", "icon": row[1], "color": row[2]}
            for row in DEFAULT_CATEGORIES
        ]
        return [{**c, "name": c["name"] or names.get(c["id"], c["id"])} for c in stored]

    def save_settings(self, raw: Any, language: str = "en") -> dict[str, Any]:
        """Change what is given; anything else stays as it is."""
        if not isinstance(raw, dict):
            raise ExpenseError("invalid")
        new: dict[str, Any] = {}
        for key in ("enabled", "sensors", "show_charges", "auto_save"):
            if key in raw:
                if not isinstance(raw[key], bool):
                    raise ExpenseError("invalid")
                new[key] = raw[key]
        if "currency" in raw:
            code = str(raw["currency"] or "").strip().upper()
            if not re.fullmatch(r"[A-Z]{3}", code):
                raise ExpenseError("currency")
            new["currency"] = code
        if "address" in raw:
            new["address"] = _text(raw["address"], 300, lines=True)
        for key in ("cancel_days", "end_days"):
            if key in raw:
                new[key] = _days_list(raw[key])
        for key, most in (("review_days", 365), ("charge_days", 3)):
            if key in raw:
                value = raw[key]
                if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= most:
                    raise ExpenseError("invalid")
                new[key] = value
        if "channels" in raw:
            channels = raw["channels"]
            if not isinstance(channels, list) or not all(c in CHANNELS for c in channels):
                raise ExpenseError("invalid")
            new["channels"] = list(dict.fromkeys(channels))
        if "categories" in raw:
            new["categories"] = self._clean_categories(raw["categories"], language)
        self.data["settings"].update(new)
        if "categories" in new:
            kept = {c["id"] for c in new["categories"]}
            for entry in (*self.items.values(), *self.payments.values()):
                if entry.get("category") and entry["category"] not in kept:
                    entry["category"] = OTHER
        return self.settings

    def _clean_categories(self, raw: Any, language: str) -> list[dict[str, str]]:
        if not isinstance(raw, list) or not 1 <= len(raw) <= 40:
            raise ExpenseError("invalid")
        defaults = {c["id"]: c for c in ExpenseBook().categories(language)}
        found: list[dict[str, str]] = []
        for row in raw:
            if not isinstance(row, dict):
                raise ExpenseError("invalid")
            name = _text(row.get("name"), 40)
            key = str(row.get("id") or "") or _new_id()[:8]
            if not re.fullmatch(r"[a-z0-9_]{1,32}", key) or not name:
                raise ExpenseError("invalid")
            color = str(row.get("color") or "#64748B")
            if not _COLOR.fullmatch(color):
                raise ExpenseError("invalid")
            # A name left as it was follows the language of the page.
            own = "" if key in defaults and defaults[key]["name"] == name else name
            found.append(
                {"id": key, "name": own, "icon": _text(row.get("icon"), 8) or "📌", "color": color}
            )
        ids = [c["id"] for c in found]
        if len(set(ids)) != len(ids):
            raise ExpenseError("invalid")
        if OTHER not in ids:
            found.append({"id": OTHER, "name": "", "icon": "📌", "color": "#64748B"})
        return found

    # ----- entries ---------------------------------------------------------------------------

    def item(self, item_id: Any) -> dict[str, Any]:
        found = self.items.get(str(item_id or ""))
        if found is None:
            raise ExpenseError("not_found", 404)
        return found

    def _clean_item(self, raw: Any, adults: set[str], persons: set[str]) -> dict[str, Any]:
        if not isinstance(raw, dict):
            raise ExpenseError("invalid")
        name = _no_numbers(_text(raw.get("name"), 80))
        if not name:
            raise ExpenseError("name_missing")
        category = str(raw.get("category") or OTHER)
        if category not in {c["id"] for c in self.categories()}:
            raise ExpenseError("invalid")
        frequency = str(raw.get("frequency") or "monthly")
        if frequency not in dates.ALL_FREQUENCIES:
            raise ExpenseError("invalid")
        color = str(raw.get("color") or "")
        if color and not _COLOR.fullmatch(color):
            raise ExpenseError("invalid")
        contract_raw = raw.get("contract") or {}
        if not isinstance(contract_raw, dict):
            raise ExpenseError("invalid")
        contract: dict[str, Any] = {
            "start": _day(contract_raw.get("start")),
            "minimum": _length(contract_raw.get("minimum")),
            "end": _day(contract_raw.get("end")),
            "renews": bool(contract_raw.get("renews")),
            "renew_every": _length(contract_raw.get("renew_every")),
            "notice": _length(contract_raw.get("notice")),
        }
        if contract["start"] and contract["end"] and contract["end"] < contract["start"]:
            raise ExpenseError("end_before_start")
        if contract["renews"] and contract["renew_every"] is None:
            contract["renew_every"] = {"n": 1, "unit": "years"}
        email = _text(raw.get("cancel_email"), 200)
        if email and not _EMAIL.fullmatch(email):
            raise ExpenseError("email_invalid")
        url = _text(raw.get("cancel_url"), 500)
        if url and not _URL.fullmatch(url):
            raise ExpenseError("url_invalid")
        # Numbers of a contract may look like anything; only an account number is refused.
        numbers = {}
        for key in ("contract_number", "customer_number"):
            numbers[key] = _text(raw.get(key), 60)
            if has_iban(numbers[key]):
                raise ExpenseError("card_number")

        def people(key: str, allowed: set[str]) -> list[str]:
            value = raw.get(key) or []
            if not isinstance(value, list):
                raise ExpenseError("invalid")
            # Somebody who is no longer in the family simply goes.
            return [p for p in dict.fromkeys(str(v) for v in value) if p in allowed]

        charge_notice = raw.get("charge_notice")
        if charge_notice is not None and (
            isinstance(charge_notice, bool) or charge_notice not in (0, 1, 2, 3)
        ):
            raise ExpenseError("invalid")
        holder = str(raw.get("holder") or "")
        return {
            "name": name,
            "category": category,
            "provider": _no_numbers(_text(raw.get("provider"), 80)),
            **numbers,
            "notes": _no_numbers(_text(raw.get("notes"), 2000, lines=True)),
            "color": color,
            "icon": _text(raw.get("icon"), 8),
            "amount": _amount(raw.get("amount")),
            "frequency": frequency,
            "charge_from": _day(raw.get("charge_from")),
            "charge_notice": charge_notice,
            # Said by Alexa too (when the family has it on for the expenses).
            "alexa": raw.get("alexa") is not False,
            "contract": contract,
            "payment_method": _no_numbers(_text(raw.get("payment_method"), 60), strict=True),
            "payers": people("payers", persons),
            "beneficiaries": people("beneficiaries", persons),
            "notify": people("notify", adults),
            "cancel_address": _text(raw.get("cancel_address"), 300, lines=True),
            "cancel_email": email,
            "cancel_url": url,
            "holder": holder if holder in persons else "",
            "holder_name": _no_numbers(_text(raw.get("holder_name"), 80)),
            "holder_address": _text(raw.get("holder_address"), 300, lines=True),
        }

    def save_item(
        self,
        raw: Any,
        today: date,
        adults: set[str],
        persons: set[str],
        *,
        by_hand: bool = True,
        since: date | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any] | None]:
        """Add an entry, or change the one with ``id``. Returns it, and what a higher price costs
        in a year (or None). A ``client_id`` seen before changes nothing (an
        entry made offline and sent twice). ``since``: the automatic history begins on this day
        (a loaded contract); ``by_hand`` is False for what a document or an answer changes."""
        if not isinstance(raw, dict):
            raise ExpenseError("invalid")
        old = self.item(raw["id"]) if raw.get("id") else None
        client_id = raw.get("client_id")
        if client_id is not None:
            if not isinstance(client_id, str) or not _CLIENT_ID.fullmatch(client_id):
                raise ExpenseError("invalid")
            if old is None:
                seen = next(
                    (i for i in self.items.values() if i.get("client_id") == client_id), None
                )
                if seen is not None:
                    return seen, None
        new = self._clean_item(raw, adults, persons)
        if old is None:
            if len(self.items) >= MAX_ITEMS:
                raise ExpenseError("too_many")
            item = {
                "id": _new_id(),
                "created": today.isoformat(),
                "status": ACTIVE,
                "files": [],
                "prices": [],
                "auto_until": self._auto_start(new, today, bool(raw.get("backfill"))),
                **({"client_id": client_id} if client_id else {}),
                **new,
            }
            if since is not None and new["frequency"] != dates.ONCE:
                item["auto_from"] = since.isoformat()
                item["auto_until"] = (since - timedelta(days=1)).isoformat()
            self.items[item["id"]] = item
            rise = None
        else:
            item = old
            rise = self._rise(old, new, today)
            if new["charge_from"] != old["charge_from"] and new["frequency"] == dates.ONCE:
                item["auto_until"] = self._auto_start(new, today, False)
            item.update(new)
            if rise is not None:
                self._note_rise(item, rise, today)
            if by_hand and item.get("missing"):
                from .intake import still_missing  # noqa: PLC0415 - avoids an import cycle

                # What the form left on "Scegli…" is still to be answered.
                open_ = raw.get("unanswered")
                open_ = open_ if isinstance(open_, list) else []
                asked = [k for k in item["missing"] if k in open_ and k in ("frequency", "renews")]
                left = {*still_missing(item, by_hand), *asked}
                item["missing"] = [k for k in item["missing"] if k in left]
                if "frequency" not in item["missing"]:
                    item.pop("held", None)
                self.restart_history(item, today)
        self.tick(today)
        return item, rise

    @staticmethod
    def clean_amount(value: Any) -> float | None:
        return _amount(value)

    def restart_history(self, item: dict[str, Any], today: date) -> None:
        """A loaded contract whose amount, frequency or beginning came later: its history begins
        when it would have, if nothing was written down yet."""
        since = dates.parse(item.get("auto_from"))
        written = any(p.get("item") == item["id"] and p.get("auto") for p in self.payments.values())
        if since is not None and not written:
            item["auto_until"] = (since - timedelta(days=1)).isoformat()
            self.tick(today)

    def can_go_back(self, item: dict[str, Any]) -> bool:
        """The contract began before its automatic history."""
        since = item.get("auto_from", "")
        first = item["charge_from"]
        known = item["amount"] is not None and item["frequency"] in dates.FREQUENCIES
        return bool(since and first and first < since and known)

    def history_back(self, item: dict[str, Any], today: date) -> int:
        """The payments from the first one to where the automatic history began."""
        if not self.can_go_back(item):
            raise ExpenseError("not_found", 404)
        first, since = dates.parse(item["charge_from"]), dates.parse(item["auto_from"])
        assert first is not None and since is not None
        there = {p["date"] for p in self.payments.values() if p.get("item") == item["id"]}
        added = 0
        until = min(since - timedelta(days=1), today)
        for day in dates.charges(item["frequency"], first, first, until):
            if day.isoformat() not in there:
                self._add_payment(item["id"], day.isoformat(), item["amount"], auto=True)
                added += 1
        item.pop("auto_from")
        return added

    def cancel_unknown(self, item: dict[str, Any]) -> bool:
        return bool(NEEDED_TO_CANCEL & set(item.get("missing") or []))

    def for_letter(self, item: dict[str, Any]) -> dict[str, Any]:
        """Without a sure last day the letter asks for the first possible date only."""
        if not self.cancel_unknown(item):
            return item
        return {**item, "contract": {**item["contract"], "end": "", "minimum": None}}

    # ----- messages about what was loaded ------------------------------------------------------

    @property
    def messages(self) -> list[dict[str, Any]]:
        return self.data["messages"]  # type: ignore[no-any-return]

    def say(self, what: str, load: str, item: str, field: str, now: datetime) -> None:
        """To be told to the adults; who had it is noted (``given``)."""
        self.data["messages"] = [
            m
            for m in self.messages
            if not (what == "question" and m["what"] == what and m["item"] == item)
        ]
        self.messages.append(
            {
                "what": what,
                "load": load,
                "item": item,
                "field": field,
                "at": now.isoformat(timespec="seconds"),
                "given": [],
            }
        )

    def prune_messages(self, now: datetime) -> None:
        limit = (now - timedelta(days=MESSAGE_DAYS)).isoformat(timespec="seconds")
        self.data["messages"] = [m for m in self.messages if m["at"] >= limit]

    # ----- bills that were loaded --------------------------------------------------------------

    def _near(self, item: dict[str, Any], day: date, **wanted: Any) -> dict[str, Any] | None:
        """A payment of about the same day: for a fixed amount, the one a bill is about."""
        if item["frequency"] not in dates.FREQUENCIES:
            return None
        most = 3 if item["frequency"] == "weekly" else 10
        for payment in self.payments.values():
            if payment.get("item") != item["id"]:
                continue
            apart = abs((date.fromisoformat(payment["date"]) - day).days)
            if apart <= most and all(payment.get(k) == v for k, v in wanted.items()):
                return payment
        return None

    def save_bill(
        self, item: dict[str, Any], amount: float, day: str, today: date
    ) -> tuple[dict[str, Any], dict[str, Any] | None, dict[str, Any] | None]:
        """The payment of a bill that was loaded; what it was before when it corrects an automatic
        one (or was there already); and what a higher bill costs in a year."""
        amount = _amount(amount, needed=True) or 0.0
        for payment in self.payments.values():
            same = (payment.get("item"), payment["date"], payment["amount"])
            if same == (item["id"], day, amount):
                old = dict(payment)
                payment["bill"] = True
                return payment, old, None
        automatic = self._near(item, date.fromisoformat(day), auto=True)
        if automatic is not None:
            old = dict(automatic)
            automatic.update(amount=amount, date=day, bill=True)
            automatic.pop("auto")
            return automatic, old, None
        payment, _, rise = self.save_payment(
            {"item": item["id"], "amount": amount, "date": day}, today
        )
        payment["bill"] = True
        return payment, None, rise

    def undo_bill(self, undo: dict[str, Any]) -> None:
        key = undo.get("payment")
        if key not in self.payments:
            return
        if undo.get("old"):
            self.payments[key] = undo["old"]
        else:
            item = self.items.get(self.payments[key].get("item", ""))
            del self.payments[key]
            if item is not None:
                item.pop("rise", None)

    def drop_automatic(self, item_id: str) -> None:
        for key, payment in list(self.payments.items()):
            if payment.get("item") == item_id and (payment.get("auto") or payment.get("bill")):
                del self.payments[key]

    def _note_rise(self, item: dict[str, Any], rise: dict[str, Any], today: date) -> None:
        """The higher price is told to who gets the notices of this entry (see ``due``)."""
        item["rise"] = {**rise, "date": today.isoformat()}

    @staticmethod
    def _auto_start(new: dict[str, Any], today: date, backfill: bool) -> str:
        """The day up to which payments are taken as already written down."""
        first = dates.parse(new["charge_from"])
        if new["frequency"] == dates.ONCE and first is not None:
            return min(first - timedelta(days=1), today).isoformat()
        if backfill:
            return date(today.year - 1, 12, 31).isoformat()
        return (today - timedelta(days=1)).isoformat()

    @staticmethod
    def _rise(old: dict[str, Any], new: dict[str, Any], today: date) -> dict[str, Any] | None:
        before, after = old.get("amount"), new["amount"]
        if before is None or after is None or before == after:
            return None
        if old["frequency"] not in dates.FREQUENCIES or new["frequency"] not in dates.FREQUENCIES:
            return None
        old.setdefault("prices", []).append(
            {"date": today.isoformat(), "old": before, "new": after}
        )
        old["prices"] = old["prices"][-20:]
        more = dates.yearly_cost(after, new["frequency"]) - dates.yearly_cost(
            before, old["frequency"]
        )
        if more <= 0:
            return None
        return {"old": before, "new": after, "yearly": round(more, 2)}

    def delete_item(self, item_id: Any, keep_payments: bool = True) -> dict[str, Any]:
        """The entry goes; its payments stay in the history under its name, unless asked."""
        item = self.item(item_id)
        for key, payment in list(self.payments.items()):
            if payment.get("item") != item["id"]:
                continue
            if keep_payments:
                payment.update(item="", name=item["name"], category=item["category"])
            else:
                del self.payments[key]
        del self.items[item["id"]]
        self._forget_notices(item["id"])
        return item

    # ----- the contract's life ---------------------------------------------------------------

    @staticmethod
    def _stop(item: dict[str, Any], today: date) -> date | None:
        """The last day an entry costs something, or None while it goes on."""
        cancellation = item.get("cancellation")
        if cancellation and cancellation.get("end"):
            return dates.parse(cancellation["end"])
        if item["contract"]["renews"] or "renews" in (item.get("missing") or []):
            return None
        found = dates.term(item["contract"], 0)
        return found.end if found else None

    def mark_sent(self, item_id: Any, raw: dict[str, Any], today: date) -> dict[str, Any]:
        """The cancellation was sent: "Disdetta in corso" until its last day."""
        item = self.item(item_id)
        method = str(raw.get("method") or "")
        if method not in SEND_METHODS:
            raise ExpenseError("invalid")
        sent = dates.parse(_day(raw.get("date")) or today.isoformat())
        assert sent is not None
        if sent > today:
            raise ExpenseError("date_invalid")
        end = _day(raw.get("end"))
        if not end:
            found = dates.end_if_cancelled(self.for_letter(item)["contract"], sent)
            end = found.isoformat() if found else ""
        if end and end < sent.isoformat():
            raise ExpenseError("end_before_start")
        before = item.get("cancellation") or {}
        item["cancellation"] = {
            "sent": sent.isoformat(),
            "method": method,
            "tracking": _text(raw.get("tracking"), 60),
            "end": end,
            "confirmed": "",
            "letter": before.get("letter", ""),
        }
        item["status"] = CANCELLING
        self._forget_notices(item["id"])
        self.tick(today)
        return item

    def mark_chased(self, item_id: Any, today: date) -> dict[str, Any]:
        """The reminder letter was sent: the fourteen days start again."""
        item = self.item(item_id)
        if item["status"] != CANCELLING:
            raise ExpenseError("not_cancelling", 409)
        item["cancellation"]["chased"] = today.isoformat()
        return item

    def confirm(self, item_id: Any, raw: dict[str, Any], today: date) -> dict[str, Any]:
        """The provider confirmed, maybe with another last day."""
        item = self.item(item_id)
        if not item.get("cancellation"):
            raise ExpenseError("not_cancelling", 409)
        end = _day(raw.get("end"))
        if end:
            item["cancellation"]["end"] = end
        item["cancellation"]["confirmed"] = _day(raw.get("date")) or today.isoformat()
        self.tick(today)
        return item

    def reopen(self, item_id: Any, today: date) -> dict[str, Any]:
        """The contract goes on after all (or was cancelled by mistake)."""
        item = self.item(item_id)
        item["status"] = ACTIVE
        item.pop("cancellation", None)
        item.pop("closed", None)
        item["auto_until"] = max(
            item.get("auto_until") or "", (today - timedelta(days=1)).isoformat()
        )
        self.tick(today)
        return item

    def renew(self, item_id: Any, today: date) -> dict[str, Any]:
        """ "Rinnova": no more notices about cancelling this term."""
        item = self.item(item_id)
        found = dates.next_cancel(item["contract"], today)
        if found is None:
            raise ExpenseError("no_contract", 409)
        item["keep_until"] = found.end.isoformat()
        return item

    def tick(self, today: date) -> bool:
        """Write down the fixed payments up to today, and close what is over. True if changed."""
        changed = False
        for item in self.items.values():
            if item["status"] == CLOSED:
                continue
            stop = self._stop(item, today)
            until = min(today, stop) if stop else today
            since = dates.parse(item.get("auto_until")) or today
            if item["amount"] is not None and until > since:
                for day in dates.charges(
                    item["frequency"],
                    dates.parse(item["charge_from"]),
                    since + timedelta(days=1),
                    until,
                ):
                    if self._near(item, day, bill=True):
                        continue  # the bill of this payment is in the history already
                    self._add_payment(item["id"], day.isoformat(), item["amount"], auto=True)
                    changed = True
            if until > since:
                item["auto_until"] = until.isoformat()
                changed = True
            if item["status"] == CANCELLING and stop is not None and today > stop:
                item["status"] = CLOSED
                item["closed"] = stop.isoformat()
                changed = True
        return changed

    # ----- payments --------------------------------------------------------------------------

    def _add_payment(self, item_id: str, day: str, amount: float, **more: Any) -> dict[str, Any]:
        if len(self.payments) >= MAX_PAYMENTS:
            raise ExpenseError("too_many")
        payment = {"id": _new_id(), "item": item_id, "date": day, "amount": amount, **more}
        self.payments[payment["id"]] = payment
        return payment

    def save_payment(
        self, raw: Any, today: date
    ) -> tuple[dict[str, Any], dict[str, Any] | None, dict[str, Any] | None]:
        """A payment by hand (a bill), or a correction. Returns it, its entry, and what a higher
        bill than the one before costs in a year."""
        if not isinstance(raw, dict):
            raise ExpenseError("invalid")
        amount = _amount(raw.get("amount"), needed=True)
        assert amount is not None
        day = _day(raw.get("date")) or today.isoformat()
        note = _no_numbers(_text(raw.get("note"), 200))
        if raw.get("id"):
            payment = self.payments.get(str(raw["id"]))
            if payment is None:
                raise ExpenseError("not_found", 404)
            payment.update(date=day, amount=amount, note=note)
            payment.pop("auto", None)
            return payment, self.items.get(payment.get("item", "")), None
        client_id = raw.get("client_id")
        if client_id is not None:
            if not isinstance(client_id, str) or not _CLIENT_ID.fullmatch(client_id):
                raise ExpenseError("invalid")
            for seen in self.payments.values():
                if seen.get("client_id") == client_id:
                    return seen, self.items.get(seen["item"]), None
        item = self.item(raw.get("item"))
        earlier = sorted(
            (p for p in self.payments.values() if p["item"] == item["id"] and p["date"] < day),
            key=lambda p: str(p["date"]),
        )
        more = {"client_id": client_id} if client_id else {}
        payment = self._add_payment(item["id"], day, amount, note=note, **more)
        rise = None
        if item["frequency"] == dates.VARIABLE and earlier and amount > earlier[-1]["amount"]:
            before = earlier[-1]
            gap = (date.fromisoformat(day) - date.fromisoformat(before["date"])).days
            times = min(12, max(1, round(365 / max(gap, 1))))
            rise = {
                "old": before["amount"],
                "new": amount,
                "yearly": round((amount - before["amount"]) * times, 2),
            }
            self._note_rise(item, rise, today)
        return payment, item, rise

    def delete_payment(self, payment_id: Any) -> None:
        if self.payments.pop(str(payment_id or ""), None) is None:
            raise ExpenseError("not_found", 404)

    def _row(self, payment: dict[str, Any], names: dict[str, str]) -> dict[str, Any]:
        item = self.items.get(payment.get("item") or "")
        source = item or payment
        category = source.get("category") or OTHER
        return {
            "id": payment["id"],
            "item": payment.get("item") or "",
            "date": payment["date"],
            "amount": payment["amount"],
            "auto": bool(payment.get("auto")),
            "note": payment.get("note") or "",
            "name": source.get("name") or "",
            "provider": source.get("provider") or "",
            "category": names.get(category, category),
            "category_id": category,
        }

    def history(
        self, language: str = "en", item_id: str | None = None, year: int | None = None
    ) -> list[dict[str, Any]]:
        """The payments, newest first."""
        names = {c["id"]: c["name"] for c in self.categories(language)}
        rows = [
            self._row(p, names)
            for p in self.payments.values()
            if (item_id is None or p.get("item") == item_id)
            and (year is None or p["date"][:4] == str(year))
        ]
        return sorted(rows, key=lambda r: (r["date"], r["name"]), reverse=True)

    # ----- CSV -------------------------------------------------------------------------------

    def export_csv(self, language: str, year: int | None = None) -> str:
        rows = self.history(language, year=year)[::-1]
        return csvio.export(rows, language, self.settings["currency"])

    def import_csv(self, text: Any, mapping: Any, today: date) -> dict[str, int]:
        """The rows of a file become payments: of the entry with the same name when there is one,
        else on their own. A row already there (same day, name and amount) is left out."""
        if not isinstance(mapping, dict):
            raise ExpenseError("invalid")
        try:
            rows, skipped = csvio.read(text, mapping)
        except csvio.CsvError as err:
            raise ExpenseError(err.code) from None
        by_name = {i["name"].casefold(): i for i in self.items.values()}
        categories = {
            c["name"].casefold(): c["id"]
            for language in ("en", "de", "it")
            for c in self.categories(language)
        }
        chosen = str(mapping.get("into") or "")
        into = self.item(chosen) if chosen else None
        seen: dict[tuple[str, str, float], int] = {}
        for row in self.history():
            key = (row["date"], row["name"].casefold(), row["amount"])
            seen[key] = seen.get(key, 0) + 1
        if len(self.payments) + len(rows) > MAX_PAYMENTS:
            raise ExpenseError("too_many")
        added = double = 0
        for row in rows:
            item = into or by_name.get(row["name"].casefold())
            key = (row["date"], (item or row)["name"].casefold(), row["amount"])
            if seen.get(key):
                seen[key] -= 1
                double += 1
                continue
            own = {} if item else {"name": row["name"]}
            if not item:
                own["category"] = categories.get(row["category"].casefold(), OTHER)
            note = row["note"] or (row["name"] if into else "")
            self._add_payment(
                item["id"] if item else "", row["date"], row["amount"], note=note, **own
            )
            added += 1
        return {"added": added, "double": double, "skipped": skipped}

    # ----- what the pages show ---------------------------------------------------------------

    def _last_year(self, item_id: str, today: date) -> float:
        since = dates.add(today, -1, "years").isoformat()
        return round(
            sum(
                float(p["amount"])
                for p in self.payments.values()
                if p.get("item") == item_id and since < p["date"] <= today.isoformat()
            ),
            2,
        )

    def yearly(self, item: dict[str, Any], today: date) -> float:
        """What an entry costs in a year: its price, or the bills of the last twelve months."""
        if self.state(item, today) in ("closed", "ended"):
            return 0.0
        if item["frequency"] == dates.VARIABLE:
            return self._last_year(item["id"], today)
        return dates.yearly_cost(item["amount"] or 0.0, item["frequency"])

    def state(self, item: dict[str, Any], today: date) -> str:
        if item["status"] != ACTIVE:
            return str(item["status"])
        stop = self._stop(item, today)
        return "ended" if stop is not None and stop < today else ACTIVE

    def view(self, item: dict[str, Any], today: date) -> dict[str, Any]:
        """An entry with what Family Hub works out from it."""
        contract = item["contract"]
        state = self.state(item, today)
        result = {
            k: v
            for k, v in item.items()
            if k not in ("auto_until", "auto_from", "client_id", "rise", "maybe")
        }
        sure = state == ACTIVE and not self.cancel_unknown(item)
        cancel = dates.next_cancel(contract, today) if sure else None
        current = dates.current_term(contract, today) if state == ACTIVE else None
        stop = self._stop(item, today)
        charge = None
        if state in (ACTIVE, CANCELLING):
            charge = dates.next_charge(item["frequency"], dates.parse(item["charge_from"]), today)
            if charge and stop and charge > stop:
                charge = None
        ends = dates.parse((item.get("cancellation") or {}).get("end")) or (
            current.end if current else (stop if state == "ended" else None)
        )
        last = max(
            (p for p in self.payments.values() if p.get("item") == item["id"]),
            key=lambda p: str(p["date"]),
            default=None,
        )
        result.update(
            state=state,
            cancel_by=cancel.cancel_by.isoformat() if cancel else "",
            cancel_end=cancel.end.isoformat() if cancel else "",
            cancel_days=(cancel.cancel_by - today).days if cancel else None,
            ends=ends.isoformat() if ends else "",
            ends_days=(ends - today).days if ends else None,
            next_charge=charge.isoformat() if charge else "",
            yearly=self.yearly(item, today),
            last=({"date": last["date"], "amount": last["amount"]} if last else None),
            missing=list(item.get("missing") or []),
            can_go_back=self.can_go_back(item),
            kept=bool(cancel and item.get("keep_until", "") >= cancel.end.isoformat()),
        )
        return result

    def upcoming(self, today: date, kind: str) -> tuple[date, dict[str, Any]] | None:
        """The nearest last day to cancel ("cancel") or end of a contract ("end")."""
        key = "cancel_by" if kind == "cancel" else "ends"
        found = [
            (date.fromisoformat(view[key]), item)
            for item in self.items.values()
            if (view := self.view(item, today))[key]
            and view[key] >= today.isoformat()
            and (kind != "end" or not item["contract"]["renews"] or view["state"] == CANCELLING)
        ]
        return min(found, key=lambda f: f[0]) if found else None

    def total(self, today: date, months: bool) -> float:
        """What was spent this month, or this year."""
        prefix = today.isoformat()[: 7 if months else 4]
        found = [p["amount"] for p in self.payments.values() if p["date"].startswith(prefix)]
        return round(float(sum(found)), 2)

    def summary(self, today: date, year: int | None = None, language: str = "en") -> dict[str, Any]:
        """The numbers of the summary page for one year."""
        year = year or today.year
        current = year == today.year
        rows = self.history(language)

        def spent(which: int) -> list[float]:
            months = [0.0] * 12
            for row in rows:
                if row["date"][:4] == str(which):
                    months[int(row["date"][5:7]) - 1] += row["amount"]
            return [round(m, 2) for m in months]

        months, before = spent(year), spent(year - 1)
        total = round(sum(months), 2)
        # This year is compared with the same days of the year before, not with all of it.
        upto = today.isoformat()[4:] if current else "-12-31"
        so_far = round(
            sum(r["amount"] for r in rows if r["date"][:4] == str(year) and r["date"][4:] <= upto),
            2,
        )
        last_so_far = round(
            sum(
                r["amount"]
                for r in rows
                if r["date"][:4] == str(year - 1) and r["date"][4:] <= upto
            ),
            2,
        )
        per_category: dict[str, float] = {}
        per_item: dict[str, dict[str, Any]] = {}
        for row in rows:
            if row["date"][:4] != str(year):
                continue
            key = row["category_id"]
            per_category[key] = per_category.get(key, 0) + row["amount"]
            entry = per_item.setdefault(
                row["item"] or f"name:{row['name'].casefold()}",
                {"name": row["name"], "item": row["item"], "category": key, "amount": 0.0},
            )
            entry["amount"] += row["amount"]
        looks = {c["id"]: c for c in self.categories(language)}
        yearly = {i["id"]: self.yearly(i, today) for i in self.items.values()}
        # The months gone by (the current one included) for the average of this year.
        counted = today.month if current else 12
        return {
            "year": year,
            "years": sorted({int(r["date"][:4]) for r in rows} | {today.year}, reverse=True),
            "month": self.total(today, months=True),
            "total": total,
            "average": round(so_far / counted, 2),
            "so_far": so_far,
            "previous": last_so_far,
            "previous_total": round(sum(before), 2),
            "months": months,
            "previous_months": before,
            "categories": [
                {
                    "id": key,
                    "name": looks.get(key, {}).get("name", key),
                    "icon": looks.get(key, {}).get("icon", ""),
                    "color": looks.get(key, {}).get("color", "#64748B"),
                    "amount": round(value, 2),
                }
                for key, value in sorted(per_category.items(), key=lambda c: -c[1])
            ],
            "top": [
                {**e, "amount": round(e["amount"], 2)}
                for e in sorted(per_item.values(), key=lambda e: -e["amount"])[:5]
            ],
            "subscriptions": round(
                sum(yearly[i["id"]] for i in self.items.values() if i["category"] == SUBSCRIPTIONS),
                2,
            ),
            "all_yearly": round(sum(yearly.values()), 2),
        }

    def events(self, start: date, end: date, today: date) -> list[dict[str, Any]]:
        """The dates of the calendar: last days to cancel, ends, and the payments if chosen."""
        found: list[dict[str, Any]] = []

        def put(day: date, kind: str, item: dict[str, Any], **more: Any) -> None:
            if start <= day <= end:
                found.append(
                    {
                        "date": day.isoformat(),
                        "kind": kind,
                        "item": item["id"],
                        "name": item["name"],
                        "icon": item["icon"],
                        **more,
                    }
                )

        for item in self.items.values():
            if item["status"] == CLOSED:
                continue
            contract, stop = item["contract"], self._stop(item, today)
            # Being cancelled: its deadlines leave the calendar, as those of a closed entry do.
            if item["status"] != CANCELLING:
                index = 0
                while (term := dates.term(contract, index)) is not None:
                    if term.cancel_by > end:
                        break
                    can_go = contract["renews"] or contract["notice"]
                    can_go = can_go and not self.cancel_unknown(item)
                    if can_go and dates.cancel_worth_a_notice(contract, term):
                        put(term.cancel_by, "cancel", item)
                    if not contract["renews"]:
                        put(term.end, "end", item)
                    index += 1
            if self.settings["show_charges"] or item["frequency"] in (dates.ONCE, dates.VARIABLE):
                first = dates.parse(item["charge_from"])
                days = dates.charges(item["frequency"], first, start, min(end, stop or end))
                if item["frequency"] == dates.VARIABLE and first:
                    days = [first]
                for day in days:
                    put(day, "charge", item, amount=item["amount"])
        return sorted(found, key=lambda e: (e["date"], e["name"]))

    # ----- notices ---------------------------------------------------------------------------

    def _forget_notices(self, item_id: str) -> None:
        self.data["notices"] = {
            k: v for k, v in self.data["notices"].items() if k.split(":")[1] != item_id
        }

    def due(self, today: date) -> list[dict[str, Any]]:
        """The notices to give today. Each one has a key: once it was given (``given``) it does not
        come back, unless "Ricordamelo più tardi" was chosen. A notice that was missed (Home
        Assistant was off, the entry is new) comes the next day, as long as its date is ahead."""
        settings = self.settings
        found: list[dict[str, Any]] = []

        def offer(kind: str, item: dict[str, Any], day: date, steps: list[int]) -> None:
            left = (day - today).days
            step = min((s for s in steps if s >= left), default=None)
            if left < 0 or step is None:
                return
            key = f"{kind}:{item['id']}:{day.isoformat()}:{step}"
            past = self.data["notices"].get(key, {})
            if past.get("later", "") > today.isoformat():
                return
            found.append(
                {
                    "key": key,
                    "kind": kind,
                    "item": item["id"],
                    "date": day.isoformat(),
                    "days": left,
                    "given": list(past.get("given", [])),
                }
            )

        for item in self.items.values():
            if item["status"] == CLOSED:
                continue
            contract = item["contract"]
            rise = item.get("rise")
            if rise and rise["date"] >= (today - timedelta(days=3)).isoformat():
                key = f"rise:{item['id']}:{rise['date']}:{rise['new']}"
                given = list(self.data["notices"].get(key, {}).get("given", []))
                found.append(
                    {"key": key, "kind": "rise", "item": item["id"], "given": given, **rise}
                )
            stop = self._stop(item, today)
            charge = dates.next_charge(item["frequency"], dates.parse(item["charge_from"]), today)
            before = item.get("charge_notice")
            before = settings["charge_days"] if before is None else before
            if before and charge and charge > today and not (stop and charge > stop):
                offer("charge", item, charge, [before])
            if item["status"] == CANCELLING:
                cancellation = item["cancellation"]
                since = dates.parse(cancellation.get("chased") or cancellation["sent"])
                waited = (today - since).days if since is not None else 0
                if not cancellation["confirmed"] and since and waited >= CHASE_DAYS:
                    # No date ahead: it is due from the fourteenth day on.
                    key = f"chase:{item['id']}:{since.isoformat()}:{CHASE_DAYS}"
                    past = self.data["notices"].get(key, {})
                    if past.get("later", "") <= today.isoformat():
                        found.append(
                            {
                                "key": key,
                                "kind": "chase",
                                "item": item["id"],
                                "date": cancellation["sent"],
                                "days": (today - since).days,
                                "given": list(past.get("given", [])),
                            }
                        )
                continue
            if (contract["renews"] or contract["notice"]) and not self.cancel_unknown(item):
                term = dates.next_cancel(contract, today)
                if (
                    term is not None
                    and dates.cancel_worth_a_notice(contract, term)
                    and item.get("keep_until", "") < term.end.isoformat()
                ):
                    offer("cancel", item, term.cancel_by, settings["cancel_days"])
                    left = (term.cancel_by - today).days
                    review = settings["review_days"]
                    # Not on the day the first notice about cancelling is due as well.
                    if review and left > max(settings["cancel_days"], default=0):
                        offer("review", item, term.cancel_by, [review])
            if not contract["renews"]:
                over = dates.current_term(contract, today)
                if over is not None:
                    offer("end", item, over.end, settings["end_days"])
        return found

    def given(self, key: str, who: list[str]) -> None:
        note = self.data["notices"].setdefault(key, {})
        note["given"] = sorted({*note.get("given", []), *who})
        note.pop("later", None)

    def later(self, item_id: Any, kind: str, today: date) -> None:
        """ "Ricordamelo più tardi": tomorrow; for a letter without an answer, in three days."""
        item = self.item(item_id)
        wait = {"chase": 3, "review": 7}.get(kind, 1)
        for notice in self.due(today):
            if notice["item"] == item["id"] and notice["kind"] == kind:
                self.data["notices"][notice["key"]] = {
                    "later": (today + timedelta(days=wait)).isoformat()
                }

    def prune_notices(self, today: date) -> None:
        old = (today - timedelta(days=400)).isoformat()
        self.data["notices"] = {
            key: note
            for key, note in self.data["notices"].items()
            if key.split(":")[1] in self.items and key.split(":")[2] >= old
        }

    # ----- attachments (only what they are; the files are Home Assistant's) ------------------

    def add_file(self, item_id: Any, file: dict[str, Any]) -> dict[str, Any]:
        item = self.item(item_id)
        if len(item["files"]) >= 30:
            raise ExpenseError("too_many")
        item["files"].append(file)
        return file

    def remove_file(self, item_id: Any, file_id: Any) -> dict[str, Any]:
        item = self.item(item_id)
        found = next((f for f in item["files"] if f["id"] == file_id), None)
        if found is None:
            raise ExpenseError("not_found", 404)
        item["files"].remove(found)
        return found  # type: ignore[no-any-return]
