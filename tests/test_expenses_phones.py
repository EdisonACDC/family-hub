# ruff: noqa: F401, F811, E501 - the fixtures of test_expenses are used by name
""" "Spese di casa" on the phones: who may have it (checked here, never only hidden), the letter
from a phone, the notices with their buttons, and what is shared to the app."""

from __future__ import annotations

import base64
import json
from collections.abc import Iterator
from typing import Any
from unittest.mock import patch

import pytest
from aiohttp import FormData
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import async_mock_service
from test_expenses import (
    API,
    ITEM,
    PDF,
    PERSONS,
    SECRETS,
    _at,
    _guest,
    _messages,
    _round,
    client,
    clock,
    expected_lingering_timers,
    family,
    manager,
    phones,
)
from test_expenses_loads import FULL, PNG, ai, quiet_log, waits

from custom_components.family_hub import guest_features as gf
from custom_components.family_hub.const import OPT_PERSONS
from custom_components.family_hub.expenses_manager import ExpensesManager
from custom_components.family_hub.guests import guest_hub

JSON = {"Content-Type": "application/json"}


@pytest.fixture
def pushed() -> Iterator[list[dict[str, Any]]]:
    """What the web app's phones are told."""
    found: list[dict[str, Any]] = []

    async def send(_hass: Any, _sub: Any, payload: Any, _key: Any, _who: Any) -> str:
        found.append(payload)
        return "sent"

    with patch("custom_components.family_hub.guests.webpush.async_send", send):
        yield found


async def _phone(hass: HomeAssistant, client: Any, desk: ExpensesManager, **scope: Any) -> Any:
    """A phone that takes notifications: (its id, its authorization)."""
    device, auth = await _guest(hass, client, desk, **{"expenses": "edit", **scope})
    await hass.async_block_till_done()  # the phone's own person: the entry starts again
    desk.entry.runtime_data.guests.devices[device]["push"] = {"endpoint": "https://push.example/x"}
    return device, auth


# ----- who may have it ------------------------------------------------------------------------


async def test_a_childs_phone_never_has_the_expenses(
    hass: HomeAssistant, manager: ExpensesManager, client: Any
) -> None:
    guests = manager.entry.runtime_data.guests
    base = {"mode": "full", "categories": ["scuola"], "expenses": "edit"}
    child = {**base, "persons": ["anna", "carla"], "has_shifts": True, "shifts_person": "carla"}
    for scope, level in (
        ({**base, "persons": ["carla"]}, "none"),
        (child, "none"),
        ({**child, "template": "adult"}, "none"),
        ({**base, "persons": ["anna"], "template": "grandparents"}, "none"),
        ({**base, "persons": ["anna"], "template": "babysitter"}, "none"),
        ({**base, "persons": ["anna", "carla"]}, "edit"),
        # Separated parents: a phone made for an adult that sees the child's calendar only.
        ({**base, "persons": ["carla"], "template": "adult"}, "edit"),
        ({**base, "persons": ["anna"], "mode": "simple"}, "edit"),
    ):
        assert guests.clean_scope(scope)["expenses"] == level, scope
    # Whoever becomes a child later loses it at once, whatever is written for the phone.
    device, auth = await _guest(hass, client, manager, expenses="edit")
    assert (await client.get(API + "expenses/state", headers=auth)).status == 200
    guests.devices[device]["shifts_person"] = "carla"
    assert (await client.get(API + "expenses/state", headers=auth)).status == 403
    answer = await client.post(API + "expenses/item_save", headers=auth, json={"name": "x"})
    assert answer.status == 403
    assert (await (await client.get(API + "me", headers=auth)).json())["expenses"] == "none"


async def test_a_revoked_phone_is_out(
    hass: HomeAssistant, manager: ExpensesManager, client: Any
) -> None:
    device, auth = await _guest(hass, client, manager, expenses="edit")
    await manager.entry.runtime_data.guests.async_disable(device)
    for op in ("state", "summary", "history"):
        assert (await client.get(API + f"expenses/{op}", headers=auth)).status in (401, 403, 404)


async def test_what_a_phone_was_not_shown_stays(
    hass: HomeAssistant, manager: ExpensesManager, client: Any
) -> None:
    raw = {**ITEM, "payers": ["bruno", "anna"], "holder": "bruno", "notify": ["bruno"]}
    item = (await manager.run("item_save", raw))["item"]
    _device, auth = await _guest(hass, client, manager, expenses="edit")
    state = await (await client.get(API + "expenses/state", headers=auth)).json()
    seen = state["items"][0]
    assert seen["payers"] == ["anna"] and seen["holder"] == "" and "notify" not in seen
    assert "bruno" not in str(state).lower()
    seen.update(name="Rete", payers=[])
    answer = await client.post(API + "expenses/item_save", headers=auth, json=seen)
    assert answer.status == 200 and "bruno" not in (await answer.text()).lower()
    kept = manager.book.items[item["id"]]
    assert (kept["name"], kept["payers"], kept["holder"], kept["notify"]) == (
        "Rete",
        ["bruno"],
        "bruno",
        ["bruno"],
    )


async def test_the_whole_cancellation_from_a_phone(
    hass: HomeAssistant, manager: ExpensesManager, client: Any
) -> None:
    item = (await manager.run("item_save", ITEM))["item"]
    _device, auth = await _guest(hass, client, manager, expenses="edit", mode="simple")

    async def post(op: str, **data: Any) -> Any:
        answer = await client.post(API + f"expenses/{op}", headers=auth, json=data)
        assert answer.status == 200, (op, await answer.text())
        return await answer.json()

    made = await post("letter", id=item["id"], variant="ordinary")
    text = {
        k: made[k]
        for k in ("sender", "recipient", "place_date", "subject", "body", "signature", "language")
    }
    file = await post("letter_pdf", id=item["id"], letter=text, accept=True)
    assert base64.b64decode(file["data"]).startswith(b"%PDF-")
    await post("sent", id=item["id"], method="email", date="2026-10-01", letter=text)
    form = FormData()
    form.add_field("f", PDF, filename="conferma.pdf", content_type="application/pdf")
    answer = await client.post(API + "expenses/upload", headers=auth, data=form)
    key = (await answer.json())["id"]
    found = (await post("confirm", id=item["id"], upload=key))["item"]
    assert [f["kind"] for f in found["files"]] == ["letter", "confirmation"]
    got = await post("file_get", item=item["id"], file=found["files"][1]["id"])
    assert base64.b64decode(got["data"]) == PDF


# ----- the notices ---------------------------------------------------------------------------------


async def test_the_notices_say_nothing_on_a_locked_screen(
    hass: HomeAssistant, manager: ExpensesManager, client: Any, pushed: Any, freezer: Any
) -> None:
    item = (await manager.run("item_save", ITEM))["item"]
    device, auth = await _phone(hass, client, manager)
    view = next(iter((await manager.run("state"))["items"]))
    _at(freezer, view["cancel_by"])
    await _round(hass, manager)
    [first] = [p for p in pushed if p["tag"].endswith("_cancel")]
    assert (first["title"], first["body"]) == ("Family Hub", "Una disdetta scade presto")
    assert not [s for s in SECRETS if s in json.dumps(first)] and ITEM["name"] not in str(first)
    assert first["actions"] == [
        {"action": f"letter.{item['id']}", "title": "📄 Prepara la disdetta"},
        {"action": f"later.cancel.{item['id']}", "title": "Ricordamelo dopo"},
    ]
    assert first["expense"] == f"expense.{item['id']}"
    await _round(hass, manager)
    assert len([p for p in pushed if p["tag"].endswith("_cancel")]) == 1
    # "Ricordamelo dopo", as the service worker asks for it.
    body = {"id": item["id"], "kind": "cancel"}
    assert (await client.post(API + "expenses/later", headers=auth, json=body)).status == 200
    # Names and amounts only when this phone wants them.
    answer = await client.post(API + "expenses/phone", headers=auth, json={"details": True})
    assert answer.status == 200
    changed = {**manager.book.items[item["id"]], "amount": 9000}
    await manager.run("item_save", changed)
    await hass.async_block_till_done()
    rise = pushed[-1]
    assert ITEM["name"] in rise["body"] and "9.000,00" in rise["body"]
    assert [a["action"] for a in rise["actions"]] == ["open"]
    # Only seeing: nothing to do from the notice. Without the permission: no notice at all.
    guests = manager.entry.runtime_data.guests
    await guests.async_update_device(device, {"expenses": "view"})
    assert guests.expenses_phones()[0]["level"] == "view"
    await guests.async_update_device(device, {"expenses": "none"})
    assert guests.expenses_phones() == []


async def test_a_saved_contract_can_be_undone_from_the_notice(
    hass: HomeAssistant, manager: ExpensesManager, client: Any, pushed: Any, ai: Any
) -> None:
    _device, auth = await _phone(hass, client, manager)
    head = {**auth, "Content-Type": "application/pdf"}
    where = API + "expenses/send?id=" + "ab" * 16
    assert (await client.post(where, headers=head, data=PDF)).status == 202
    await hass.async_block_till_done(wait_background_tasks=True)
    [told] = pushed
    assert told["body"] == "Contratto salvato"
    assert [a["action"] for a in told["actions"]] == ["open", f"undo.{'ab' * 16}"]
    body = {"id": "ab" * 16}
    assert (await client.post(API + "expenses/load_undo", headers=auth, json=body)).status == 200
    assert manager.book.items == {}


# ----- the calendar's reminders, on the phone and on Alexa -----------------------------------------


@pytest.fixture
def said(hass: HomeAssistant) -> list[Any]:
    return async_mock_service(hass, "tts", "speak")


async def _echo(hass: HomeAssistant, desk: ExpensesManager, **anna: Any) -> ExpensesManager:
    """Anna and Bruno have a speaker each; only Anna gets the notices of the entry."""
    persons = [
        {**PERSONS[0], "speaker": "media_player.cucina", **anna},
        {**PERSONS[1], "speaker": "media_player.studio"},
        PERSONS[2],
    ]
    entry = desk.entry
    hass.config_entries.async_update_entry(
        entry,
        options={**entry.options, OPT_PERSONS: persons, "reminders": {"tts_entity": "tts.prova"}},
    )
    await hass.async_block_till_done()
    found: ExpensesManager = entry.runtime_data.expenses
    return found


INTERNET = {**ITEM, "name": "Internet Telekom", "notify": ["anna"]}


async def test_reminders_on_the_phone_and_on_alexa_on_the_right_days(
    hass: HomeAssistant, manager: ExpensesManager, phones: Any, said: Any, freezer: Any
) -> None:
    manager = await _echo(hass, manager)
    await manager.run("item_save", INTERNET)
    heard: dict[str, list[str]] = {}
    for day in ("11-30", "12-01", "12-02", "12-24", "12-25", "12-31"):
        for hour in (8, 9, 10, 18):
            _at(freezer, f"2026-{day}", hour)
            await _round(hass, manager)
        heard[day] = [c.data["message"] for c in said]
        assert all(c.data["media_player_entity_id"] == "media_player.cucina" for c in said)
        assert len(_messages(phones["tel_anna"])) == len(said), day
        said.clear()
        phones["tel_anna"].clear()
    text = "Promemoria: la disdetta di Internet Telekom scade {}."
    assert heard == {
        "11-30": ["Promemoria: il contratto Internet Telekom è da rivedere."],
        "12-01": [text.format("tra 30 giorni")],
        "12-02": [],
        "12-24": [text.format("tra 7 giorni")],
        "12-25": [],
        "12-31": [text.format("oggi")],
    }
    assert phones["tel_bruno"] == []


async def test_alexa_waits_for_the_end_of_the_quiet_hours(
    hass: HomeAssistant, manager: ExpensesManager, said: Any, freezer: Any
) -> None:
    manager = await _echo(hass, manager, quiet_start="08:00", quiet_end="11:00")
    await manager.run("item_save", INTERNET)
    _at(freezer, "2026-12-01", 9)
    await _round(hass, manager)
    assert said == []
    _at(freezer, "2026-12-01", 11)
    await _round(hass, manager)
    await _round(hass, manager)
    assert len(said) == 1


async def test_alexa_can_be_off_for_one_entry_or_for_all(
    hass: HomeAssistant, manager: ExpensesManager, phones: Any, said: Any, freezer: Any
) -> None:
    manager = await _echo(hass, manager)
    item = (await manager.run("item_save", {**INTERNET, "alexa": False}))["item"]
    assert item["alexa"] is False
    _at(freezer, "2026-12-01", 9)
    await _round(hass, manager)
    assert said == [] and len(_messages(phones["tel_anna"])) == 1
    await manager.run("item_save", {**INTERNET, "id": item["id"], "alexa": True})
    await manager.run("settings", {"channels": ["phone"]})
    _at(freezer, "2026-12-24", 9)
    await _round(hass, manager)
    assert said == [] and len(_messages(phones["tel_anna"])) == 2


async def test_a_shared_echo_speaks_once(
    hass: HomeAssistant, manager: ExpensesManager, said: Any, freezer: Any
) -> None:
    quiet = {"quiet_start": "08:00", "quiet_end": "11:00"}
    manager = await _echo(hass, manager, speaker="media_player.studio", **quiet)
    await manager.run("item_save", {**INTERNET, "notify": []})
    for hour in (9, 12):
        _at(freezer, "2026-12-01", hour)
        await _round(hass, manager)
    assert len(said) == 1


# ----- "Condividi" ------------------------------------------------------------------------------------


async def _share(hass: HomeAssistant, client: Any, auth: Any, *files: bytes, what: str = "") -> int:
    form = FormData()
    for n, data in enumerate(files):
        kind = "application/pdf" if data.startswith(b"%PDF") else "image/png"
        form.add_field("photo", data, filename=f"pagina{n}", content_type=kind)
    query = f"?from=share&id={'cd' * 16}{what}"
    answer = await client.post(API + "expenses/send" + query, headers=auth, data=form)
    await hass.async_block_till_done(wait_background_tasks=True)
    return int(answer.status)


SHIFTS = {"has_shifts": True, "expenses": "edit"}


async def test_a_shared_pdf_with_pictures_is_a_document(
    hass: HomeAssistant, manager: ExpensesManager, client: Any, ai: Any, pushed: Any
) -> None:
    _device, auth = await _phone(hass, client, manager, **SHIFTS)
    manager = manager.entry.runtime_data.expenses
    assert await _share(hass, client, auth, PDF, PNG) == 202
    assert len(ai.calls) == 1  # no question about what it is
    [item] = manager.book.items.values()
    assert len(item["files"]) == 2


@pytest.mark.parametrize("kind", ["contract", "bill"])
async def test_a_shared_picture_of_a_document_is_recognised(
    hass: HomeAssistant, manager: ExpensesManager, client: Any, ai: Any, pushed: Any, kind: str
) -> None:
    _device, auth = await _phone(hass, client, manager, **SHIFTS)
    manager = manager.entry.runtime_data.expenses
    ai.answer = {**FULL, "what": "document", "kind": kind, "bill_date": "2026-09-28"}
    assert await _share(hass, client, auth, PNG) == 202
    assert len(ai.calls) == 2 and "V-100" not in ai.calls[0]["instructions"]
    assert manager.loads[0]["status"] == ("saved" if kind == "contract" else "ask")


async def test_a_shared_shift_table_goes_to_the_shifts(
    hass: HomeAssistant, manager: ExpensesManager, client: Any, ai: Any, pushed: Any
) -> None:
    _device, auth = await _phone(hass, client, manager, **SHIFTS)
    manager = manager.entry.runtime_data.expenses
    ai.answer = {"what": "shifts"}
    photos = manager.entry.runtime_data.shift_photo
    with patch.object(photos, "submit") as submit:
        assert await _share(hass, client, auth, PNG) == 202
    assert submit.call_args.args[1] == PNG
    # Nothing of it stays with the expenses, on the disk either.
    assert manager.loads == [] and manager.book.items == {}
    assert not list(manager._folder.glob("*"))


async def test_when_it_is_not_certain_the_phone_is_asked(
    hass: HomeAssistant, manager: ExpensesManager, client: Any, ai: Any, pushed: Any, phones: Any
) -> None:
    _device, auth = await _phone(hass, client, manager, **SHIFTS)
    manager = manager.entry.runtime_data.expenses
    phones["tel_anna"].clear()
    ai.answer = {"what": "unsure"}
    assert await _share(hass, client, auth, PNG) == 202
    [asked] = pushed
    assert asked["body"] == "È un contratto o i turni?"
    key = "cd" * 16
    assert [a["action"] for a in asked["actions"]] == [f"document.{key}", f"shifts.{key}"]
    assert phones["tel_anna"] == []  # the others at home have nothing to say about it
    ai.answer = dict(FULL)
    body = {"id": key, "what": "document"}
    assert (await client.post(API + "expenses/load_which", headers=auth, json=body)).status == 200
    await hass.async_block_till_done(wait_background_tasks=True)
    assert manager.loads[0]["status"] == "saved"


async def test_a_phone_without_shifts_is_not_asked(
    hass: HomeAssistant, manager: ExpensesManager, client: Any, ai: Any, pushed: Any
) -> None:
    _device, auth = await _phone(hass, client, manager)
    assert await _share(hass, client, auth, PNG, PNG + b"2") == 202
    assert len(ai.calls) == 1 and manager.loads[0]["status"] == "saved"
