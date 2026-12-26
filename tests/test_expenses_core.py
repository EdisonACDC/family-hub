"""Household expenses (0.14.0b1): dates, payments, notices, card numbers, CSV and letters."""

from __future__ import annotations

import re
import zlib
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlsplit

import pytest

from custom_components.family_hub.expenses import csvio, dates, letter, pdf, sites, texts
from custom_components.family_hub.expenses.book import DEFAULT_CATEGORIES, ExpenseBook, ExpenseError
from custom_components.family_hub.expenses.guard import has_payment_number, mask

D = date.fromisoformat
ADULTS = {"anna", "bruno"}
PEOPLE = ADULTS | {"carla"}
IBAN = "DE89 3704 0044 0532 0130 00"
CARD = "4111 1111 1111 1111"


def length(n: int, unit: str) -> dict[str, Any]:
    return {"n": n, "unit": unit}


def contract(**more: Any) -> dict[str, Any]:
    return {
        "start": "",
        "minimum": None,
        "end": "",
        "renews": False,
        "renew_every": None,
        "notice": None,
        **more,
    }


def book(**settings: Any) -> ExpenseBook:
    made = ExpenseBook()
    made.save_settings({"enabled": True, **settings})
    return made


def put(made: ExpenseBook, today: str, **raw: Any) -> dict[str, Any]:
    return made.save_item({"name": "Internet", **raw}, D(today), ADULTS, PEOPLE)[0]


# ----- the last day to cancel -----------------------------------------------------------


@pytest.mark.parametrize(
    ("end", "notice", "expected"),
    [
        ("2027-03-31", length(3, "months"), "2026-12-31"),
        ("2027-03-31", length(30, "days"), "2027-03-01"),
        ("2027-03-31", length(6, "weeks"), "2027-02-17"),
        # The end of February, in a normal and in a leap year.
        ("2027-02-28", length(3, "months"), "2026-11-30"),
        ("2028-02-29", length(1, "months"), "2028-01-31"),
        ("2028-03-31", length(1, "months"), "2028-02-29"),
        ("2027-03-31", length(1, "months"), "2027-02-28"),
        ("2028-03-15", length(30, "days"), "2028-02-14"),
        ("2027-03-31", None, "2027-03-31"),
    ],
)
def test_last_day_to_cancel(end: str, notice: Any, expected: str) -> None:
    found = dates.next_cancel(contract(end=end, notice=notice), D("2026-01-01"))
    assert found is not None and found.cancel_by == D(expected) and found.end == D(end)


def test_a_minimum_term_ends_the_day_before() -> None:
    made = contract(start="2026-04-01", minimum=length(12, "months"), notice=length(3, "months"))
    found = dates.next_cancel(made, D("2026-05-01"))
    assert found is not None and (found.end, found.cancel_by) == (D("2027-03-31"), D("2026-12-31"))


def test_repeated_renewals_do_not_drift() -> None:
    made = contract(
        end="2026-01-31",
        renews=True,
        renew_every=length(1, "months"),
        notice=length(1, "months"),
    )
    ends = [dates.term(made, i).end.isoformat() for i in range(4)]  # type: ignore[union-attr]
    assert ends == ["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30"]
    yearly = contract(end="2027-02-28", renews=True, renew_every=length(1, "years"))
    assert dates.term(yearly, 1).end == D("2028-02-29")  # type: ignore[union-attr]


def test_after_the_deadline_the_next_term_counts() -> None:
    made = contract(
        end="2027-03-31", renews=True, renew_every=length(1, "years"), notice=length(3, "months")
    )
    assert dates.next_cancel(made, D("2026-12-31")).end == D("2027-03-31")  # type: ignore[union-attr]
    late = dates.next_cancel(made, D("2027-01-01"))
    assert late is not None and (late.end, late.cancel_by) == (D("2028-03-31"), D("2027-12-31"))
    assert dates.current_term(made, D("2027-01-01")).end == D("2027-03-31")  # type: ignore[union-attr]
    assert dates.end_if_cancelled(made, D("2027-01-01")) == D("2028-03-31")
    # Five renewals later.
    assert dates.next_cancel(made, D("2032-02-01")).end == D("2033-03-31")  # type: ignore[union-attr]


def test_a_contract_without_an_end() -> None:
    assert dates.next_cancel(contract(notice=length(1, "months")), D("2026-01-31")) is None
    assert dates.end_if_cancelled(contract(notice=length(1, "months")), D("2026-01-31")) == D(
        "2026-02-28"
    )
    assert dates.end_if_cancelled(contract(), D("2026-01-31")) is None


def test_charge_days() -> None:
    found = dates.charges("monthly", D("2025-01-31"), D("2028-01-01"), D("2028-04-30"))
    assert [d.isoformat() for d in found] == [
        "2028-01-31",
        "2028-02-29",
        "2028-03-31",
        "2028-04-30",
    ]
    leap = dates.charges("yearly", D("2024-02-29"), D("2025-01-01"), D("2028-12-31"))
    assert [d.isoformat() for d in leap] == ["2025-02-28", "2026-02-28", "2027-02-28", "2028-02-29"]
    for frequency, count in (
        ("weekly", 53),
        ("bimonthly", 6),
        ("quarterly", 4),
        ("halfyearly", 2),
        ("once", 1),
        ("variable", 0),
    ):
        days = dates.charges(frequency, D("2026-01-01"), D("2026-01-01"), D("2026-12-31"))
        assert len(days) == count, frequency
    assert dates.next_charge("once", D("2030-01-01"), D("2026-01-01")) == D("2030-01-01")
    assert dates.next_charge("once", D("2025-01-01"), D("2026-01-01")) is None


# ----- card and account numbers ---------------------------------------------------------


@pytest.mark.parametrize("text", [IBAN, "de89370400440532013000", f"conto {IBAN} comune", CARD])
def test_card_and_account_numbers_are_refused(text: str) -> None:
    assert has_payment_number(text)
    for field in ("payment_method", "name", "provider", "notes"):
        with pytest.raises(ExpenseError, match="card_number"):
            put(book(), "2026-05-01", **{field: text})


def test_the_payment_method_takes_words_only() -> None:
    made = book()
    for text in ("4111 1111 1111 1112", "IT60 X054 2811 1010 0000 0123 457", "123456789012"):
        with pytest.raises(ExpenseError, match="card_number"):
            put(made, "2026-05-01", payment_method=text)
    for text in ("conto comune", "carta di Marco", "Karte ••42", "SEPA 2026"):
        assert put(made, "2026-05-01", payment_method=text)["payment_method"] == text
    with pytest.raises(ExpenseError, match="card_number"):
        put(made, "2026-05-01", contract_number=IBAN)
    # A contract number may be long: it is not a payment number.
    assert put(made, "2026-05-01", contract_number="4111111111111111")
    assert mask(f"Rata {IBAN} casa {CARD}.") == "Rata ••• casa •••."
    assert mask("Fattura 2026-0012345") == "Fattura 2026-0012345"


# ----- payments and history -------------------------------------------------------------


def amounts(made: ExpenseBook) -> list[tuple[str, float]]:
    return sorted((p["date"], p["amount"]) for p in made.payments.values())


def test_fixed_payments_are_written_down_once_and_can_be_corrected() -> None:
    made = book()
    item = put(made, "2026-01-10", amount=20.0, charge_from="2026-01-31")
    assert amounts(made) == []
    assert made.tick(D("2026-03-31")) is True
    assert made.tick(D("2026-03-31")) is False
    days = ["2026-01-31", "2026-02-28", "2026-03-31"]
    assert amounts(made) == [(d, 20.0) for d in days]
    row = next(p for p in made.payments.values() if p["date"] == "2026-02-28")
    made.save_payment({"id": row["id"], "amount": 18.5, "date": "2026-02-27"}, D("2026-04-01"))
    made.delete_payment(next(p["id"] for p in made.payments.values() if p["date"] == days[0]))
    made.tick(D("2026-04-01"))
    assert amounts(made) == [("2026-02-27", 18.5), ("2026-03-31", 20.0)]
    made.delete_item(item["id"])
    assert [r["name"] for r in made.history()] == ["Internet", "Internet"]


def test_the_payments_of_this_year_can_be_added_at_the_start() -> None:
    made = book()
    put(made, "2026-04-10", amount=10.0, charge_from="2024-01-05", backfill=True)
    assert [d for d, _ in amounts(made)] == ["2026-01-05", "2026-02-05", "2026-03-05", "2026-04-05"]
    # A single payment of the past counts by itself.
    put(made, "2026-04-10", name="Frigo", frequency="once", amount=500, charge_from="2026-02-01")
    assert ("2026-02-01", 500.0) in amounts(made)


def test_a_higher_price_says_what_it_costs_in_a_year() -> None:
    made = book()
    item = put(made, "2026-01-10", amount=20.0, charge_from="2026-02-01")
    raw = {**item, "amount": 22.5}
    _, rise = made.save_item(raw, D("2026-03-01"), ADULTS, PEOPLE)
    assert rise == {"old": 20.0, "new": 22.5, "yearly": 30.0}
    assert made.save_item({**item, "amount": 19}, D("2026-03-02"), ADULTS, PEOPLE)[1] is None
    # Two-monthly bills: the difference six times a year.
    bill = put(made, "2026-01-10", name="Luce", frequency="variable")
    first = {"item": bill["id"], "amount": 80, "date": "2026-01-15"}
    assert made.save_payment(first, D("2026-03-20"))[2] is None
    rise = made.save_payment({**first, "amount": 95, "date": "2026-03-15"}, D("2026-03-20"))[2]
    assert rise == {"old": 80.0, "new": 95.0, "yearly": 90.0}


def test_the_same_new_entry_sent_twice_is_one() -> None:
    made = book()
    key = "ab" * 16
    first = put(made, "2026-01-10", client_id=key)
    assert put(made, "2026-01-10", client_id=key)["id"] == first["id"]
    assert len(made.items) == 1
    assert "client_id" not in made.view(first, D("2026-01-10"))


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        ({"name": ""}, "name_missing"),
        ({"amount": -1}, "amount_range"),
        ({"amount": "12"}, "invalid"),
        ({"amount": float("nan")}, "invalid"),
        ({"charge_from": "2026-02-30"}, "date_invalid"),
        ({"cancel_email": "x@y"}, "email_invalid"),
        ({"cancel_url": "javascript:alert(1)"}, "url_invalid"),
        ({"frequency": "daily"}, "invalid"),
        ({"contract": {"start": "2026-02-01", "end": "2026-01-01"}}, "end_before_start"),
    ],
)
def test_wrong_values_are_refused(raw: dict[str, Any], code: str) -> None:
    with pytest.raises(ExpenseError, match=code):
        put(book(), "2026-01-01", **raw)


# ----- summary --------------------------------------------------------------------------


def test_summary() -> None:
    made = book()
    put(
        made,
        "2025-01-01",
        name="Film",
        category="subscriptions",
        amount=10.0,
        charge_from="2025-01-01",
    )
    made.tick(D("2026-03-15"))
    bill = put(made, "2026-01-01", name="Luce", category="energy", frequency="variable")
    for day, amount in (("2026-01-20", 60), ("2026-03-10", 90), ("2025-02-01", 30)):
        made.save_payment({"item": bill["id"], "date": day, "amount": amount}, D("2026-03-15"))
    found = made.summary(D("2026-03-15"), None, "it")
    assert found["month"] == 100.0 and found["total"] == 180.0
    assert found["average"] == 60.0
    assert found["previous"] == 60.0 and found["previous_total"] == 150.0
    assert found["months"][:3] == [70.0, 10.0, 100.0]
    assert [(c["name"], c["amount"]) for c in found["categories"]] == [
        ("Energia", 150.0),
        ("Abbonamenti e streaming", 30.0),
    ]
    assert [t["name"] for t in found["top"]] == ["Luce", "Film"]
    assert found["subscriptions"] == 120.0 and found["all_yearly"] == 270.0
    assert found["years"] == [2026, 2025]
    assert made.summary(D("2026-03-15"), 2025)["average"] == 12.5


def test_categories_can_be_changed_and_keep_their_language() -> None:
    made = book()
    item = put(made, "2026-01-01", category="car")
    rows = [c for c in made.categories("it") if c["id"] != "car"]
    rows[0]["name"] = "Casa al mare"
    made.save_settings({"categories": [*rows, {"name": "Animali", "icon": "🐈"}]}, "it")
    names = [c["name"] for c in made.categories("de")]
    assert names[0] == "Casa al mare" and "Energie" in names and "Animali" in names
    assert item["category"] == "other"
    assert len(DEFAULT_CATEGORIES) == 10


# ----- notices --------------------------------------------------------------------------


def due(made: ExpenseBook, today: str) -> list[tuple[str, int]]:
    """What is given on a day, marking it as given."""
    found = [n for n in made.due(D(today)) if not n["given"]]
    for notice in found:
        made.given(notice["key"], ["anna"])
    return sorted((n["kind"], n["days"]) for n in found)


def every_day(made: ExpenseBook, first: str, last: str) -> dict[str, list[tuple[str, int]]]:
    found = {}
    for number in range(D(first).toordinal(), D(last).toordinal() + 1):
        day = date.fromordinal(number).isoformat()
        made.tick(D(day))
        if given := due(made, day):
            found[day] = given
    return found


def test_each_notice_comes_on_its_day_and_once() -> None:
    made = book()
    put(
        made,
        "2026-10-01",
        contract=contract(
            end="2027-03-31",
            renews=True,
            renew_every=length(1, "years"),
            notice=length(3, "months"),
        ),
    )
    assert every_day(made, "2026-10-01", "2027-03-31") == {
        "2026-11-16": [("review", 45)],
        "2026-12-01": [("cancel", 30)],
        "2026-12-24": [("cancel", 7)],
        "2026-12-31": [("cancel", 0)],
    }


def test_a_missed_notice_comes_later_and_only_the_nearest() -> None:
    made = book(review_days=0)
    put(made, "2026-12-20", contract=contract(end="2026-12-31", notice=length(1, "days")))
    assert due(made, "2026-12-26") == [("cancel", 4), ("end", 5)]
    assert due(made, "2026-12-27") == []


def test_later_and_renew() -> None:
    made = book(review_days=0)
    item = put(
        made,
        "2026-01-01",
        contract=contract(end="2026-12-31", renews=True, notice=length(1, "months")),
    )
    assert due(made, "2026-10-31") == [("cancel", 30)]
    made.later(item["id"], "cancel", D("2026-10-31"))
    assert due(made, "2026-10-31") == []
    assert due(made, "2026-11-01") == [("cancel", 29)]
    made.renew(item["id"], D("2026-11-02"))
    assert every_day(made, "2026-11-02", "2027-10-30") == {}
    assert due(made, "2027-10-31") == [("cancel", 30)]


def test_a_monthly_contract_does_not_warn_every_month() -> None:
    made = book()
    put(
        made,
        "2026-01-01",
        contract=contract(end="2026-01-31", renews=True, renew_every=length(1, "months")),
    )
    assert every_day(made, "2026-02-01", "2026-12-31") == {}


def test_end_and_charge_notices() -> None:
    made = book(charge_days=2)
    put(made, "2026-01-01", name="Revisione", frequency="once", contract=contract(end="2026-06-30"))
    put(made, "2026-01-01", name="Affitto", amount=700, charge_from="2026-07-10")
    put(made, "2026-01-01", name="Radio", amount=5, charge_from="2026-07-09", charge_notice=0)
    assert every_day(made, "2026-05-01", "2026-08-01") == {
        "2026-05-31": [("end", 30)],
        "2026-06-23": [("end", 7)],
        "2026-06-30": [("end", 0)],
        "2026-07-08": [("charge", 2)],
    }


def test_cancelling_chasing_and_closing() -> None:
    made = book(review_days=0)
    item = put(
        made,
        "2026-01-01",
        amount=30.0,
        charge_from="2026-01-05",
        contract=contract(end="2026-06-30", renews=True, notice=length(1, "months")),
    )
    made.tick(D("2026-05-10"))
    made.mark_sent(item["id"], {"method": "registered", "tracking": "RR1"}, D("2026-05-10"))
    assert item["cancellation"]["end"] == "2026-06-30"
    assert made.view(item, D("2026-05-10"))["state"] == "cancelling"
    assert every_day(made, "2026-05-11", "2026-05-27") == {"2026-05-24": [("chase", 14)]}
    made.mark_chased(item["id"], D("2026-05-28"))
    assert every_day(made, "2026-05-28", "2026-06-20") == {"2026-06-11": [("chase", 14)]}
    made.confirm(item["id"], {}, D("2026-06-21"))
    assert every_day(made, "2026-06-21", "2026-12-31") == {}
    assert item["status"] == "closed" and item["closed"] == "2026-06-30"
    assert max(d for d, _ in amounts(made)) == "2026-06-05"
    assert made.yearly(item, D("2026-07-01")) == 0
    assert len(made.history()) == 6


def test_a_cancellation_after_the_deadline_ends_a_term_later() -> None:
    made = book()
    item = put(
        made,
        "2026-01-01",
        contract=contract(end="2026-06-30", renews=True, notice=length(1, "months")),
    )
    made.mark_sent(item["id"], {}, D("2026-06-10"))
    assert item["cancellation"]["end"] == "2027-06-30"
    made.reopen(item["id"], D("2026-06-11"))
    assert item["status"] == "active" and "cancellation" not in item


def test_calendar_events_and_next_dates() -> None:
    made = book()
    put(
        made,
        "2026-01-01",
        amount=5,
        charge_from="2026-01-01",
        contract=contract(end="2026-06-30", renews=True, notice=length(1, "months")),
    )
    policy = put(made, "2026-01-01", name="Bollo", contract=contract(end="2026-04-30"))
    whole = (D("2026-01-01"), D("2027-12-31"), D("2026-01-01"))
    assert [(e["date"], e["kind"]) for e in made.events(*whole)] == [
        ("2026-04-30", "end"),
        ("2026-05-31", "cancel"),
        ("2027-05-31", "cancel"),
    ]
    made.save_settings({"show_charges": True})
    assert len([e for e in made.events(*whole) if e["kind"] == "charge"]) == 24
    assert made.upcoming(D("2026-02-01"), "end") == (D("2026-04-30"), policy)
    assert made.upcoming(D("2026-02-01"), "cancel")[0] == D("2026-04-30")  # type: ignore[index]


# ----- CSV ------------------------------------------------------------------------------


def test_csv_out_and_in_again() -> None:
    made = book()
    bill = put(made, "2026-01-01", name="Luce; casa", category="energy", frequency="variable")
    for day, amount in (("2026-01-20", 1234.5), ("2025-02-01", 30)):
        made.save_payment(
            {"item": bill["id"], "date": day, "amount": amount, "note": "=SUM(A1)"}, D("2026-03-01")
        )
    text = made.export_csv("it")
    assert text.startswith("\ufeffData;Voce;Categoria")
    assert '"Luce; casa";Energia;;1234,50;EUR;\'=SUM(A1)' in text
    assert "2025-02-01" not in made.export_csv("en", 2026)
    assert ",1234.50," in made.export_csv("en", 2026)
    other = book()
    shown = csvio.preview(text)
    assert shown["count"] == 2 and shown["columns"][0] == "Data"
    guess = shown["guess"]
    assert (guess["date"], guess["name"], guess["amount"]) == (0, 1, 4)
    assert other.import_csv(text, guess, D("2026-03-01")) == {
        "added": 2,
        "double": 0,
        "skipped": 0,
    }
    assert other.import_csv(text, guess, D("2026-03-01"))["double"] == 2
    assert {r["category_id"] for r in other.history()} == {"energy"}


def test_a_bank_statement() -> None:
    text = (
        "Konto;Musterbank\n\n"
        "Buchungstag;Empfänger;Verwendungszweck;Betrag\n"
        f"03.02.2026;Strom AG;Abschlag {IBAN};-1.080,50 €\n"
        "04.02.2026;Arbeitgeber;Gehalt;2.000,00 €\n"
        "kaputt;x;y;z\n"
    )
    shown = csvio.preview(text)
    assert shown["columns"][:2] == ["Buchungstag", "Empfänger"] and "•••" in shown["rows"][0][2]
    made = book()
    mapping = {"date": 0, "name": 1, "note": 2, "amount": 3, "only_out": True}
    assert made.import_csv(text, mapping, D("2026-03-01")) == {
        "added": 1,
        "double": 0,
        "skipped": 2,
    }
    row = made.history()[0]
    assert (row["date"], row["amount"], row["name"]) == ("2026-02-03", 1080.5, "Strom AG")
    assert "3704" not in str(made.data)
    for wrong in ({}, {"date": 0, "name": 1, "amount": 9}, {"date": 0, "name": 1, "amount": True}):
        with pytest.raises(ExpenseError, match="csv_columns"):
            made.import_csv(text, wrong, D("2026-03-01"))


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("1.234,56", 1234.56),
        ("1,234.56", 1234.56),
        ("-12,5", -12.5),
        ("(7.00)", -7),
        ("1.234", 1234),
        ("0,999", 0.999),
        ("€ 12", 12),
        ("1.234.567", 1234567),
        ("abc", None),
    ],
)
def test_amounts_of_a_file(text: str, value: float | None) -> None:
    assert csvio.parse_amount(text) == value


def test_dates_of_a_file() -> None:
    assert csvio.parse_date("3.2.26") == D("2026-02-03")
    assert csvio.parse_date("02/03/2026", month_first=True) == D("2026-02-03")
    assert csvio.parse_date("2026-02-30") is None


# ----- letters --------------------------------------------------------------------------

TEMPLATES, _ = sites.load("letters")
ITEM = {
    "name": "Internet",
    "provider": "Telefonia Esempio",
    "contract_number": "C-77/12",
    "customer_number": "K 9",
    "contract": contract(end="2027-03-31", renews=True, notice=length(3, "months")),
    "cancel_address": "Via Prova 1\n20100 Milano",
    "holder_name": "",
    "holder_address": "",
}


def write(
    country: str = "IT",
    language: str = "it",
    item: Any = None,
    today: str = "2026-10-02",
    **more: Any,
) -> dict[str, Any]:
    return letter.compose(
        TEMPLATES,
        {**ITEM, **(item or {})},
        more,
        country=country,
        language=language,
        holder="Anna Esempio",
        address="Via Roma 2\n39100 Bolzano (BZ)",
        today=D(today),
    )


@pytest.mark.parametrize(
    ("country", "family", "language", "words"),
    [
        ("DE", "it", "de", "ordentlich zum nächstmöglichen Zeitpunkt"),
        ("IT", "it", "it", "recesso"),
        ("AT", "en", "de", "ersatzweise zum nächstmöglichen Zeitpunkt"),
        ("CH", "de", "de", "ersatzweise zum nächstmöglichen Zeitpunkt"),
        ("CH", "it", "it", "con effetto al 31/03/2027 o alla prima data possibile"),
        ("FR", "it", "en", "I hereby cancel"),
        ("", "de", "de", "hiermit kündige ich"),
    ],
)
def test_the_letter_follows_the_country(
    country: str, family: str, language: str, words: str
) -> None:
    made = write(country, family)
    assert made["language"] == language and words in made["body"]
    assert made["missing"] == []
    assert "31" in made["body"] and "2027" in made["body"] and "C-77/12" in made["body"]


def test_the_words_asked_for() -> None:
    german = write("DE")
    assert german["subject"].startswith("Kündigung")
    assert (
        "Bitte bestätigen Sie mir die Kündigung und das Vertragsende schriftlich." in german["body"]
    )
    assert german["place_date"] == "Bolzano, 02.10.2026"
    italian = write("IT")
    assert italian["subject"].startswith("Disdetta / recesso")
    assert "raccomandata A/R" in italian["sending"] and "PEC" in italian["sending"]
    assert italian["place_date"] == "Bolzano, 02/10/2026"
    assert italian["recipient"] == "Telefonia Esempio\nVia Prova 1\n20100 Milano"
    assert italian["sender"].startswith("Anna Esempio\nVia Roma 2")
    # The direct debit only when it was asked for.
    assert "addebito" not in italian["body"]
    assert "addebito" in write("IT", debit=True)["body"]


@pytest.mark.parametrize("language", ["it", "de", "en"])
def test_variants_in_every_language(language: str) -> None:
    fields = {
        "increase_date": "2026-09-15",
        "move_date": "2026-11-01",
        "new_address": "Via Nuova 3\n39012 Merano",
        "deceased": "Carlo Esempio",
        "death_date": "2026-09-01",
    }
    item = {"cancellation": {"sent": "2026-09-10", "end": "2027-03-31"}}
    subjects = set()
    for variant in letter.VARIANTS:
        made = letter.compose(
            TEMPLATES,
            {**ITEM, **(item if variant == "chase" else {})},
            {"variant": variant, "language": language, **fields},
            country="XX",
            language="en",
            holder="Anna Esempio",
            address="Via Roma 2\n39100 Bolzano",
            today=D("2026-10-02"),
        )
        assert made["missing"] == [] and letter.BLANK not in made["body"] + made["subject"]
        assert "{" not in made["body"] + made["subject"]
        subjects.add(made["subject"])
        assert letter.render(made).startswith(b"%PDF-1.4")
    assert len(subjects) == 5


def test_what_is_missing_is_told_before_the_file() -> None:
    made = write(item={"cancel_address": "", "contract_number": ""})
    assert made["missing"] == ["provider_address", "contract_number"]
    assert letter.BLANK in made["body"]
    assert write(variant="price")["missing"] == ["increase_date"]
    assert write(variant="move")["missing"] == ["move_date", "new_address"]
    assert write(variant="death")["missing"] == ["deceased", "death_date"]


def test_without_an_end_the_first_possible_date() -> None:
    made = write(item={"contract": contract()})
    assert "con effetto alla prima data possibile" in made["body"] and made["end"] == ""


def pdf_text(data: bytes) -> str:
    """The text of the page as a reader copies it: codes through the ToUnicode map."""
    streams = [
        zlib.decompress(m) for m in re.findall(rb"stream\n(.*?)\nendstream", data, re.DOTALL)
    ]
    content, cmap = streams[0].decode(), streams[1].decode()
    codes = {
        int(a, 16): bytes.fromhex(b).decode("utf-16-be")
        for a, b in re.findall(r"<(\w\w)> <(\w{4})>", cmap)
    }
    rows = [bytes.fromhex(row) for row in re.findall(r"<([0-9A-F]*)> Tj", content)]
    return "\n".join("".join(codes.get(c, "?") for c in row) for row in rows)


def test_the_file_is_one_a4_page_with_text() -> None:
    made = write("DE", item={"provider": "Müller & Söhne (Süd)", "holder_name": "Ștefan Łącki"})
    data = letter.render(made)
    assert data.startswith(b"%PDF-") and data.endswith(b"%%EOF\n")
    assert b"/MediaBox [0 0 595.28 841.89]" in data and data.count(b"/Type /Page ") == 1
    text = pdf_text(data)
    for words in ("Ștefan Łącki", "Müller & Söhne (Süd)", "Kündigung des Vertrags", "31.03.2027"):
        assert words in text, words
    # A reader's Helvetica may not have "Ș": it is an "S" with the comma drawn, copied as "Ș".
    assert b"/Differences" in data and b"/S" in data and b"commaaccent" not in data
    # The table of contents of the file points at its objects.
    start = int(data.rsplit(b"startxref\n", 1)[1].split()[0])
    assert data[start:].startswith(b"xref")
    for number, place in enumerate(re.findall(rb"(\d{10}) 00000 n", data), 1):
        assert data[int(place) :].startswith(f"{number} 0 obj".encode())


def test_a_long_letter_shrinks_and_a_too_long_one_is_refused() -> None:
    made = write()
    longer = {**made, "body": made["body"] + "\n\n" + "Una frase in più. " * 110}
    assert b" 11 Tf" not in zlib.decompress(
        re.search(rb"stream\n(.*?)\nendstream", letter.render(longer), re.DOTALL).group(1)  # type: ignore[union-attr]
    )
    with pytest.raises(letter.LetterError, match="letter_too_long"):
        letter.render({**made, "body": "Una frase in più. " * 300})
    with pytest.raises(letter.LetterError, match="letter_characters"):
        letter.render({**made, "sender": "Иван"})
    assert pdf.unsupported("Aș 😀 ж") == "😀ж"


def test_the_email_is_well_formed() -> None:
    link = letter.mailto(write("DE"), "kuendigung+a@example.org")
    parts = urlsplit(link)
    assert parts.scheme == "mailto" and unquote(parts.path) == "kuendigung+a@example.org"
    assert " " not in link and "\n" not in link and "+" not in parts.query
    fields = parse_qs(parts.query, strict_parsing=True)
    assert set(fields) == {"subject", "body"}
    assert fields["subject"] == ["Kündigung des Vertrags Internet"]
    assert "Sehr geehrte Damen und Herren,\r\n\r\n" in fields["body"][0]
    assert fields["body"][0].endswith("Anna Esempio\r\n\r\nVia Roma 2\r\n39100 Bolzano (BZ)")


# ----- the files a family can change ----------------------------------------------------


def test_own_files_on_top_of_the_ones_here(tmp_path: Path) -> None:
    own = tmp_path / "letters.json"
    own.write_text('{"letters": {"it": {"closing": "Saluti"}}}', "utf-8")
    data, good = sites.load("letters", own)
    assert good and data["letters"]["it"]["closing"] == "Saluti"
    assert data["letters"]["it"]["greeting"] == "Spettabile Società,"
    for broken in ("{", "[]", '{"letters": 3}', '{"letters": {"it": {"variants": {"move": 1}}}}'):
        own.write_text(broken, "utf-8")
        data, good = sites.load("letters", own)
        assert not good and data["letters"]["it"]["closing"] == "Distinti saluti"
    own = tmp_path / "compare_sites.json"
    own.write_text('{"countries": {"FR": {"*": [{"name": "X", "url": "http://x"}]}}}', "utf-8")
    assert sites.load("compare_sites", own)[1] is False


def test_the_files_here_are_complete() -> None:
    for name in ("letters", "compare_sites"):
        sites.check(name, sites.load(name)[0])
    categories = {row[0] for row in DEFAULT_CATEGORIES}
    for language in ("it", "de", "en"):
        rows = sites.presets(language)
        assert len({r["name"] for r in rows}) == len(rows) >= 15
        for row in rows:
            assert row["category"] in categories and "amount" not in row
            made = put(book(), "2026-01-01", **{k: v for k, v in row.items() if k != "id"})
            assert made["amount"] is None


@pytest.mark.parametrize(
    ("country", "category", "names"),
    [
        ("DE", "energy", ["Check24", "Verivox", "DuckDuckGo"]),
        ("IT", "energy", ["Facile.it", "SOStariffe", "DuckDuckGo"]),
        ("AT", "insurance", ["durchblicker", "DuckDuckGo"]),
        ("CH", "internet", ["comparis", "DuckDuckGo"]),
        ("FR", "energy", ["DuckDuckGo"]),
        ("", "other", ["DuckDuckGo"]),
        ("DE", "subscriptions", ["DuckDuckGo"]),
    ],
)
def test_alternatives_by_country(country: str, category: str, names: list[str]) -> None:
    data, _ = sites.load("compare_sites")
    found = sites.alternatives(data, country, category, "Film & Co", "it")
    assert [s["name"] for s in found] == names
    assert all(s["url"].startswith("https://") for s in found)
    if category == "subscriptions":
        assert found[-1]["url"].endswith("?q=alternative+a+Film+%26+Co")


def test_the_country_as_the_family_wrote_it() -> None:
    data, _ = sites.load("compare_sites")
    for text, code in (("Germania", "DE"), ("österreich", "AT"), ("it", "IT"), ("", "CH")):
        assert sites.country_code(data, text, "CH") == code
    assert sites.country_code(data, "", None) == ""


def test_the_events_follow_their_entry() -> None:
    """Made, moved and taken away with it; never twice."""
    made = book(show_charges=True)
    span = (D("2026-01-01"), D("2026-12-31"), D("2026-01-01"))
    raw = {
        "amount": 5,
        "charge_from": "2026-12-10",
        "contract": contract(end="2026-10-31", notice=length(1, "months")),
    }
    item = put(made, "2026-01-01", **raw)

    def rows() -> list[tuple[str, str]]:
        return [(e["kind"], e["date"]) for e in made.events(*span) if e["kind"] != "charge"]

    assert rows() == [("cancel", "2026-09-30"), ("end", "2026-10-31")]
    moved = {
        **raw,
        "id": item["id"],
        "contract": contract(end="2026-12-31", notice=length(1, "months")),
    }
    put(made, "2026-01-02", **moved)
    assert rows() == [("cancel", "2026-11-30"), ("end", "2026-12-31")]
    assert [e["date"] for e in made.events(*span) if e["kind"] == "charge"] == ["2026-12-10"]
    made.save_settings({"show_charges": False})
    assert len(made.events(*span)) == 2
    made.mark_sent(item["id"], {}, D("2026-02-01"))
    assert rows() == []
    made.reopen(item["id"], D("2026-02-02"))
    assert len(rows()) == 2
    made.delete_item(item["id"])
    assert made.events(*span) == []


def test_what_is_said_aloud_has_no_amounts_and_no_numbers() -> None:
    made = book()
    name = "Internet Telekom 39,95 € V-100"
    item = put(
        made,
        "2026-01-01",
        name=name,
        amount=39.95,
        contract_number="V-100",
        contract=contract(end="2026-10-31", renews=True, notice=length(1, "months")),
    )
    note = {"kind": "cancel", "date": "2026-09-30", "days": 7, "old": 1, "new": 2, "yearly": 12}
    say = {
        "it": "Promemoria: la disdetta di Internet Telekom scade tra 7 giorni.",
        "de": "Erinnerung: Die Kündigungsfrist für Internet Telekom endet in 7 Tagen.",
        "en": "Reminder: the time to cancel Internet Telekom runs out in 7 days.",
    }
    for language, text in say.items():
        assert texts.notice(note, item, "EUR", language, aloud=True) == text
        for kind in ("review", "end", "charge", "rise", "chase"):
            said = texts.notice({**note, "kind": kind}, item, "EUR", language, aloud=True)
            assert "Telekom" in said and "39" not in said and "V-100" not in said


def test_an_emoji_of_a_name_does_not_stop_the_letter() -> None:
    made = write(item={"name": "Palestra 🏋️ Finta 👨‍👩‍👧", "provider": "Sport 🏅 Èlite"})
    assert "Palestra Finta" in made["subject"] and made["recipient"].startswith("Sport Èlite")
    assert letter.render(made).startswith(b"%PDF-")
    # A letter of another alphabet is never taken away in silence.
    assert "Спорт" in write(item={"provider": "Спорт 🏅"})["recipient"]
