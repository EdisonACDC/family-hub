# ruff: noqa: F401, F811, E501 - the fixtures of test_expenses are used by name
"""Contracts and bills that are loaded and saved by themselves ("Salva in automatico i contratti
caricati"). The AI is simulated and every name is invented."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from datetime import timedelta
from typing import Any

import pytest
from aiohttp import FormData
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from test_expenses import (
    API,
    PDF,
    _at,
    _guest,
    _kept,
    _messages,
    _round,
    _upload,
    client,
    clock,
    expected_lingering_timers,
    family,
    manager,
    phones,
)

from custom_components.family_hub.expenses import intake, texts
from custom_components.family_hub.expenses.book import ExpenseError
from custom_components.family_hub.expenses_manager import ExpensesManager

PNG = b"\x89PNG\r\n\x1a\n" + b"pagina finta" * 20
FULL = {
    "is_document": True,
    "kind": "contract",
    "name": "Internet",
    "provider": "Telefoni Esempio GmbH",
    "category": "internet",
    "amount": 39.95,
    "frequency": "monthly",
    "contract_number": "V-100 200",
    "customer_number": "K77",
    "start": "2026-04-01",
    "minimum_months": 12,
    "renews": True,
    "renew_months": 12,
    "notice_count": 1,
    "notice_unit": "months",
}
BILL = {
    "is_document": True,
    "kind": "bill",
    "name": "Luce",
    "provider": "Energia Finta",
    "category": "energy",
    "amount": 88.4,
    "customer_number": "K 900-1",
    "bill_date": "2026-09-28",
}


@pytest.fixture(autouse=True)
def quiet_log(caplog: pytest.LogCaptureFixture) -> Iterator[None]:
    """No name, provider, number or amount in the log."""
    yield
    text = " | ".join(r.getMessage() for r in caplog.records if "family_hub" in r.name)
    for word in ("Telefoni Esempio", "Energia Finta", "V-100", "K77", "39.95", "39,95"):
        assert word not in text


class AI:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass, self.answer, self.errors = hass, dict(FULL), []
        self.calls: list[dict[str, Any]] = []

    async def answers(self, call: ServiceCall) -> dict[str, Any]:
        self.calls.append(dict(call.data))
        if self.errors:
            raise HomeAssistantError(self.errors.pop(0))
        return {"conversation_id": "c", "data": self.answer}


@pytest.fixture
async def ai(hass: HomeAssistant, manager: ExpensesManager) -> AI:
    fake = AI(hass)
    hass.services.async_register(
        "ai_task", "generate_data", fake.answers, supports_response=SupportsResponse.ONLY
    )
    await manager.entry.runtime_data.shift_photo.async_save_entity("ai_task.fake")
    return fake


@pytest.fixture(autouse=True)
def waits(monkeypatch: pytest.MonkeyPatch) -> list[float]:
    """The waits between two tries, without waiting."""
    found: list[float] = []

    async def pause(_self: Any, seconds: float) -> None:
        found.append(seconds)
        await asyncio.sleep(0)

    monkeypatch.setattr(ExpensesManager, "pause", pause)
    return found


async def _load(
    hass: HomeAssistant,
    desk: ExpensesManager,
    answer: dict[str, Any] | None = None,
    ai: AI | None = None,
    files: tuple[bytes, ...] = (PDF,),
) -> dict[str, Any]:
    if answer is not None and ai is not None:
        ai.answer = answer
    keys = [await _upload(desk, data, f"pagina {n}") for n, data in enumerate(files)]
    load = await desk.run("load", {"uploads": keys})
    await hass.async_block_till_done(wait_background_tasks=True)
    return dict(await desk.run("load_get", {"id": load["id"]}))


async def _dates(desk: ExpensesManager) -> set[tuple[str, str]]:
    rows = await desk.run("events", {"start": "2026-10-01", "end": "2028-01-01"})
    return {(r["kind"], r["date"]) for r in rows["events"]}


def _buttons(call: ServiceCall) -> dict[str, str]:
    return {a["title"]: a.get("uri", a["action"]) for a in call.data["data"].get("actions", [])}


# ----- a contract with everything in it ------------------------------------------------------------


async def test_a_whole_contract_is_saved_without_a_page_to_confirm(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    phones: Any,
) -> None:
    load = await _load(hass, manager, files=(PDF, PNG, PNG + b"2"))
    # The three pages were one question.
    assert len(ai.calls) == 1 and len(ai.calls[0]["attachments"]) == 3
    assert (load["status"], load["can_undo"], load["pages"]) == ("saved", True, 0)
    state = await manager.run("state")
    [item] = state["items"]
    assert item["name"] == "Internet" and item["amount"] == 39.95 and item["missing"] == []
    assert (item["cancel_by"], item["cancel_end"]) == ("2027-02-28", "2027-03-31")
    assert len(item["files"]) == 3 and "question" not in item
    assert ("cancel", "2027-02-28") in await _dates(manager)
    # The history begins with this month, not with the contract.
    assert [r["date"] for r in (await manager.run("history", {"item": item["id"]}))["rows"]] == [
        "2026-10-01"
    ]
    assert item["can_go_back"]
    for phone in ("tel_anna", "tel_bruno"):
        assert _messages(phones[phone]) == [
            "Contratto salvato: Internet Telefoni Esempio GmbH, 39,95 €/mese, "
            "disdetta entro il 28/02/2027"
        ]
    assert phones["tel_c"] == []
    assert _buttons(phones["tel_anna"][0])["Annulla"] == f"FHX_U_load_{load['id']}"
    assert [x["id"] for x in state["loads"]] == [load["id"]]
    # The months before, only when asked.
    back = await manager.run("history_back", {"id": item["id"]})
    assert back["added"] == 6 and not back["item"]["can_go_back"]


async def test_undo_takes_everything_away_for_seven_days(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    phones: Any,
    freezer: FrozenDateTimeFactory,
) -> None:
    load = await _load(hass, manager)
    assert _kept(manager) == [PDF]
    await manager.async_handle_action(f"FHX_U_load_{load['id']}")
    assert manager.book.items == {} and manager.book.payments == {} and _kept(manager) == []
    assert await _dates(manager) == set() and manager.book.messages == []
    assert manager.load_views()[0]["status"] == "undone"
    with pytest.raises(ExpenseError, match="undo_over"):
        await manager.run("load_undo", {"id": load["id"]})
    later = await _load(hass, manager)
    freezer.tick(timedelta(days=7, minutes=1))
    assert not manager.load_views()[0]["can_undo"]
    with pytest.raises(ExpenseError, match="undo_over"):
        await manager.run("load_undo", {"id": later["id"]})
    assert len(manager.book.items) == 1


# ----- what is not certain ----------------------------------------------------------------------------


async def test_a_missing_notice_is_asked_and_never_made_up(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    phones: Any,
    freezer: FrozenDateTimeFactory,
) -> None:
    answer = {k: v for k, v in FULL.items() if not k.startswith("notice")}
    await _load(hass, manager, answer, ai)
    [item] = (await manager.run("state"))["items"]
    assert item["missing"] == ["notice"]
    assert item["cancel_by"] == "" and item["cancel_days"] is None
    assert not [d for d in await _dates(manager) if d[0] == "cancel"]
    saved, question = phones["tel_anna"]
    assert saved.data["message"].endswith("39,95 €/mese, da completare")
    label = "Internet Telefoni Esempio GmbH"
    assert question.data["message"] == f"{label}: qual è il preavviso di disdetta?"
    assert list(_buttons(question)) == ["1 mese", "3 mesi", "Nessuno"]
    for day in ("2027-02-01", "2027-02-22", "2027-03-24"):  # when a notice could be due
        _at(freezer, day)
        await _round(hass, manager)
    assert len(_messages(phones["tel_anna"])) == 2
    # A tap on "3 mesi", and everything is worked out.
    await manager.async_handle_action(_buttons(question)["3 mesi"])
    [item] = (await manager.run("state"))["items"]
    assert item["missing"] == [] and item["contract"]["notice"] == {"n": 3, "unit": "months"}
    assert item["cancel_by"] == "2027-12-31"
    await manager.async_handle_action(_buttons(question)["1 mese"])  # tapped on another phone
    assert item["contract"]["notice"]["n"] == 3


async def test_a_doubtful_value_is_only_proposed(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    phones: Any,
) -> None:
    unsure = ["notice", "amount", "frequency", "start", "minimum", "renews"]
    await _load(hass, manager, {**FULL, "notice_count": 6, "unsure": unsure}, ai)
    [item] = manager.book.items.values()
    assert item["amount"] is None and item["contract"]["notice"] is None
    assert item["contract"]["start"] == "" and manager.book.payments == {}
    asked = []
    while question := manager.view(item).get("question"):
        asked.append((question["field"], question["options"][0]["label"]))
        first = question["options"][0]["value"]
        with pytest.raises(ExpenseError):
            await manager.run(
                "answer", {"id": item["id"], "field": question["field"], "value": "?"}
            )
        await manager.run("answer", {"id": item["id"], "field": question["field"], "value": first})
    assert asked == [
        ("amount", "39,95 €"),
        ("frequency", "Ogni mese"),
        ("start", "01/04/2026"),
        ("minimum", "12 mesi"),
        ("renews", "Sì, di 12 mesi"),
        ("notice", "6 mesi"),
    ]
    view = manager.view(item)
    assert view["amount"] == 39.95 and view["yearly"] == 479.4
    assert view["cancel_by"] == "2027-09-30"  # the notice for this term is over already
    # The history began when the amount was known, from this month.
    assert [p["date"] for p in manager.book.payments.values()] == ["2026-10-01"]
    assert manager.book.messages == []


async def test_an_amount_without_how_often_is_not_a_monthly_one(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
) -> None:
    await _load(hass, manager, {**FULL, "amount": 480, "unsure": ["frequency"]}, ai)
    [item] = manager.book.items.values()
    assert item["amount"] is None and manager.view(item)["yearly"] == 0
    assert "480,00 €" in manager.view(item)["question"]["text"]
    await manager.run("answer", {"id": item["id"], "field": "frequency", "value": "yearly"})
    assert manager.view(item)["yearly"] == 480


async def test_the_form_completes_an_entry_too(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
) -> None:
    await _load(hass, manager, {"is_document": True, "kind": "contract", "name": "Palestra"}, ai)
    [item] = (await manager.run("state"))["items"]
    assert item["missing"] == list(intake.ASKED)
    changed = {**item, "amount": 30, "frequency": "monthly", "charge_from": "2026-10-01"}
    changed["contract"] = {**item["contract"], "start": "2026-10-01"}
    item = (await manager.run("item_save", changed))["item"]
    assert item["missing"] == ["minimum", "notice"]
    done = {"id": item["id"], "field": "minimum", "value": "none"}
    assert (await manager.run("answer", done))["item"]["missing"] == ["notice"]


# ----- the same contract again --------------------------------------------------------------------------


async def test_the_same_contract_is_updated_and_not_doubled(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    phones: Any,
) -> None:
    await _load(hass, manager)
    [item] = manager.book.items.values()
    await manager.run("item_save", {**item, "name": "Internet di casa", "notes": "in cantina"})
    again = {
        **FULL,
        "name": "Altro nome",
        "provider": "TELEFONI ESEMPIO",
        "contract_number": "v100200",
        "amount": 44.95,
    }
    load = await _load(hass, manager, again, ai, (PNG,))
    assert load["status"] == "updated" and len(manager.book.items) == 1
    view = manager.view(item)
    assert view["name"] == "Internet di casa" and view["notes"] == "in cantina"
    assert view["amount"] == 44.95 and len(view["files"]) == 2
    told = _messages(phones["tel_anna"])
    assert any("salito da 39,95 € a 44,95 €" in m and "60,00 €" in m for m in told)
    assert any(m.startswith("Contratto aggiornato: Internet di casa") for m in told)
    # Undo: the entry is as before, with its own attachment.
    await manager.run("load_undo", {"id": load["id"]})
    view = manager.view(item)
    assert view["amount"] == 39.95 and len(view["files"]) == 1 and "rise" not in item
    assert view["name"] == "Internet di casa" and _kept(manager) == [PDF]


async def test_another_number_or_provider_is_another_contract(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
) -> None:
    await _load(hass, manager)
    await _load(hass, manager, {**FULL, "contract_number": "V-100 201"}, ai)
    await _load(hass, manager, {**FULL, "provider": "Altra Rete"}, ai)
    assert len(manager.book.items) == 3


# ----- bills ---------------------------------------------------------------------------------------------


async def test_a_bill_goes_to_its_entry(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    phones: Any,
) -> None:
    for name, provider, number in (
        ("Gas", "Energia Finta", "K9002"),
        ("Luce", "Energia Finta S.p.A.", "K9001"),
        ("Acqua", "Acquedotto", "K9001"),
    ):
        raw = {"name": name, "provider": provider, "customer_number": number}
        await manager.run("item_save", {**raw, "frequency": "variable"})
    load = await _load(hass, manager, BILL, ai)
    light = next(i for i in manager.book.items.values() if i["name"] == "Luce")
    assert load["status"] == "bill" and load["item"] == light["id"]
    [payment] = manager.book.payments.values()
    assert (payment["item"], payment["amount"], payment["date"]) == (
        light["id"],
        88.4,
        "2026-09-28",
    )
    assert light["files"][0]["kind"] == "bill"
    assert _messages(phones["tel_anna"]) == [
        "Bolletta salvata: Luce Energia Finta S.p.A., 88,40 €, 28/09/2026"
    ]
    # The same bill again: one payment.
    await _load(hass, manager, BILL, ai)
    assert len(manager.book.payments) == 1 and len(manager.book.items) == 3
    await manager.run("load_undo", {"id": load["id"]})


async def test_a_bill_of_a_fixed_price_takes_the_place_of_the_automatic_line(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    freezer: Any,
) -> None:
    await _load(hass, manager)
    bill = {**BILL, "provider": "Telefoni Esempio", "customer_number": "K77"}
    load = await _load(hass, manager, {**bill, "amount": 41.2, "bill_date": "2026-10-03"}, ai)
    assert [(p["date"], p["amount"]) for p in manager.book.payments.values()] == [
        ("2026-10-03", 41.2)
    ]
    await manager.run("load_undo", {"id": load["id"]})
    assert [(p["date"], p["amount"]) for p in manager.book.payments.values()] == [
        ("2026-10-01", 39.95)
    ]
    # The one of the next payment, before its day: not twice either.
    await _load(hass, manager, {**bill, "amount": 39.95, "bill_date": "2026-11-02"}, ai)
    _at(freezer, "2026-11-05")
    manager.book.tick(manager.today())
    assert len(manager.book.payments) == 2


async def test_a_bill_of_nobody_knows_what_is_asked(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    phones: Any,
) -> None:
    raw = {"name": "Luce", "provider": "Energia Finta", "frequency": "variable"}
    item = (await manager.run("item_save", raw))["item"]
    load = await _load(hass, manager, BILL, ai)
    assert load["status"] == "ask" and manager.book.payments == {}
    assert [m["id"] for m in load["maybe_of"]] == [item["id"]]
    [call] = phones["tel_anna"]
    assert "nuova spesa o è di" in call.data["message"]
    assert list(_buttons(call)) == ["Luce Energia Finta", "Nuova spesa"]
    await manager.async_handle_action(_buttons(call)["Luce Energia Finta"])
    assert [p["item"] for p in manager.book.payments.values()] == [item["id"]]
    # The customer number is known from now on: the next bill finds its way.
    october = {**BILL, "bill_date": "2026-10-28", "amount": 90}
    assert (await _load(hass, manager, october, ai))["status"] == "bill"
    # And one that is a new expense.
    other = {**BILL, "provider": "Spazzatura Srl", "name": "Rifiuti", "category": "home"}
    load = await _load(hass, manager, other, ai)
    await manager.run("load_assign", {"id": load["id"], "item": "new"})
    assert sorted(i["name"] for i in manager.book.items.values()) == ["Luce", "Rifiuti"]
    await manager.run("load_undo", {"id": load["id"]})
    assert len(manager.book.items) == 1 and len(manager.book.payments) == 2


async def test_a_bill_without_a_sure_amount_waits_for_a_look(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
) -> None:
    load = await _load(hass, manager, {**BILL, "unsure": ["amount"]}, ai)
    assert load["status"] == "check" and load["unsure"] == ["amount"]
    assert manager.book.payments == {} and len(_kept(manager)) == 1


# ----- the switch off ----------------------------------------------------------------------------------------


async def test_with_the_switch_off_it_waits_to_be_checked(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    phones: Any,
) -> None:
    assert manager.book.settings["auto_save"] is True
    await manager.run("settings", {"auto_save": False})
    load = await _load(hass, manager)
    assert load["status"] == "check" and manager.book.items == {}
    assert load["proposal"]["amount"] == 39.95 and len(_kept(manager)) == 1
    assert "Controlla e salva" in _messages(phones["tel_anna"])[0]
    raw = {**load["proposal"], "name": "Corretto", "load": load["id"]}
    item = (await manager.run("item_save", raw))["item"]
    assert len(item["files"]) == 1 and manager.load_views()[0]["status"] == "saved"
    with pytest.raises(ExpenseError, match="not_found"):
        await manager.run("item_save", raw)
    assert len(manager.book.items) == 1
    # Thrown away: with its file.
    load = await _load(hass, manager)
    await manager.run("load_drop", {"id": load["id"]})
    assert len(_kept(manager)) == 1 and len(manager.loads) == 1


# ----- the AI does not answer --------------------------------------------------------------------------------


async def test_a_busy_ai_is_asked_again(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    waits: list[float],
) -> None:
    ai.errors = ["503 high demand", "503 high demand"]
    load = await _load(hass, manager)
    assert waits == [60, 300] and load["status"] == "saved" and len(manager.book.items) == 1


async def test_after_the_tries_it_is_told_and_the_file_stays(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    phones: Any,
    waits: list[float],
) -> None:
    ai.errors = ["503 high demand"] * 4
    load = await _load(hass, manager)
    assert waits == [60, 300, 900]
    assert (load["status"], load["pages"]) == ("failed", 1) and _kept(manager) == [PDF]
    [call] = phones["tel_anna"]
    assert call.data["message"].startswith("Non sono riuscito a leggere il contratto")
    await manager.async_handle_action(_buttons(call)["Riprova"])
    await hass.async_block_till_done(wait_background_tasks=True)
    assert manager.load_views()[0]["status"] == "saved"


async def test_a_wrong_key_is_not_tried_again(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    waits: list[float],
) -> None:
    ai.errors = ["401 API key not valid"]
    load = await _load(hass, manager)
    assert waits == [] and (load["status"], load["reason"]) == ("failed", "key")
    load = await _load(hass, manager, {"is_document": False}, ai)
    assert (load["status"], load["reason"]) == ("failed", "not_document")
    assert len(_kept(manager)) == 2


async def test_a_restart_in_the_middle_loses_nothing(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    monkeypatch: Any,
) -> None:
    async def forever(_self: Any, _seconds: float) -> None:
        await asyncio.Event().wait()

    monkeypatch.setattr(ExpensesManager, "pause", forever)
    ai.errors = ["503 high demand"]
    await manager.run("load", {"uploads": [await _upload(manager)]})
    await hass.async_block_till_done()
    assert manager.loads[0]["status"] == "retry" and manager.loads[0]["retry_at"]

    async def at_once(_self: Any, _seconds: float) -> None:
        await asyncio.sleep(0)

    monkeypatch.setattr(ExpensesManager, "pause", at_once)
    entry = manager.entry
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert [i["name"] for i in entry.runtime_data.expenses.book.items.values()] == ["Internet"]


async def test_nothing_is_kept_or_sent_without_an_ai(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
) -> None:
    await manager.entry.runtime_data.shift_photo.async_save_entity("off")
    with pytest.raises(ExpenseError, match="no_ai"):
        await manager.run("load", {"uploads": [await _upload(manager)]})
    assert ai.calls == [] and _kept(manager) == [] and manager.loads == []


# ----- the other ways in, and who may not ---------------------------------------------------------------------


async def test_the_secret_address(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    client: Any,
    caplog: pytest.LogCaptureFixture,
) -> None:
    path = (await manager.run("token"))["path"]
    secret = path.rsplit("/", 1)[1]
    assert len(secret) >= 43 and secret not in str(manager.book.data)
    form = FormData()
    form.add_field("a", PDF, filename="contratto.pdf", content_type="application/pdf")
    form.add_field("b", PNG, filename="agb.png", content_type="image/png")
    answer = await client.post(path, data=form)
    assert (answer.status, await answer.json()) == (202, {"status": "received"})
    await hass.async_block_till_done(wait_background_tasks=True)
    [item] = manager.book.items.values()
    assert len(item["files"]) == 2 and manager.load_views()[0]["source"] == "url"
    page = await client.post(path, data=b"<html>", headers={"Content-Type": "application/pdf"})
    assert page.status == 415
    assert (await client.post(path[:-3] + "xxx", data=PDF)).status == 404
    assert (await client.get(path)).status == 405
    await manager.run("token", {"remove": True})
    head = {"Content-Type": "application/pdf"}
    assert (await client.post(path, data=PDF, headers=head)).status == 404
    assert secret not in caplog.text


async def test_only_a_phone_that_may_change_the_expenses_sends(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    client: Any,
) -> None:
    device, auth = await _guest(hass, client, manager)
    guests = manager.entry.runtime_data.guests
    where = API + "expenses/send?id=" + "ab" * 16
    head = {**auth, "Content-Type": "application/pdf"}
    for level in ("none", "view"):
        await guests.async_update_device(device, {"expenses": level})
        assert (await client.post(where, data=PDF, headers=head)).status == 403
    assert manager.loads == [] and ai.calls == []
    await manager.run("item_save", {"name": "Voce di altri"})
    own = await _load(hass, manager, {**FULL, "contract_number": "ALTRO"}, ai)
    ai.answer = dict(FULL)
    await guests.async_update_device(device, {"expenses": "edit"})
    for _ in range(2):  # sent again after an uncertain connection
        assert (await client.post(where, data=PDF, headers=head)).status == 202
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(manager.book.items) == 3
    state = await (await client.get(API + "expenses/state", headers=auth)).json()
    # Which phone sent a document is told only of its own.
    assert {x["id"]: x["who"] for x in state["loads"]} == {"ab" * 16: "Zia Prova", own["id"]: ""}
    undo = API + "expenses/load_undo"
    assert (await client.post(undo, headers=auth, json={"id": "ab" * 16})).status == 200
    assert len(manager.book.items) == 2


async def test_quiet_hours_put_the_messages_off(
    hass: HomeAssistant,
    manager: ExpensesManager,
    ai: AI,
    phones: Any,
    monkeypatch: Any,
) -> None:
    reminders = manager.entry.runtime_data.reminders
    real, quiet = reminders.targets_for, True

    def targets(persons: list[str]) -> list[Any]:
        found = real(persons)
        for target in found:
            if quiet:
                object.__setattr__(target, "quiet", True)
        return list(found)

    monkeypatch.setattr(reminders, "targets_for", targets)
    await _load(hass, manager)
    assert phones["tel_anna"] == [] and len(manager.book.messages) == 1
    quiet = False
    await _round(hass, manager)
    await _round(hass, manager)
    assert len(_messages(phones["tel_anna"])) == 1 and manager.book.messages == []


# ----- the words ----------------------------------------------------------------------------------------------


def test_every_language_has_the_same_words() -> None:
    assert {frozenset(t) for t in texts.TEXTS.values()} == {frozenset(texts.TEXTS["it"])}


def test_providers_with_and_without_their_legal_form() -> None:
    assert intake.same_provider("Esempio GmbH & Co. KG", "esempio")
    assert intake.same_provider("Esempio Energia S.p.A.", "Esempio Energia")
    assert not intake.same_provider("", "") and not intake.same_provider("Uno", "Due")
    assert not intake.same_provider("AG", "Altra AG")
    assert intake.label({"name": "Internet Rete", "provider": "Rete AG"}) == "Internet Rete"
