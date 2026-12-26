"""Household expenses in Home Assistant: commands, notices, files, the AI, sensors, guests.
Every name is invented and the AI is simulated."""

from __future__ import annotations

import base64
import json
from collections.abc import AsyncIterator, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from aiohttp.test_utils import TestClient
from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.family_hub import guest_features as gf
from custom_components.family_hub.const import (
    CONF_FAMILY_NAME,
    CONF_LANGUAGE,
    DOMAIN,
    OPT_CATEGORIES,
    OPT_PERSONS,
)
from custom_components.family_hub.expenses.book import ExpenseError
from custom_components.family_hub.expenses_manager import ExpensesManager
from custom_components.family_hub.guests import RateLimiter, guest_hub

API = "/api/family_hub/guest/api/"
SECRETS = ("Fornitore Segreto", "Polizza Riservata", "7654.32", "C-SEGRETO", "Via Nascosta")
PDF = b"%PDF-1.4\n" + b"polizza finta " * 40
PERSONS = [
    {"id": "anna", "name": "Anna", "color": "#123456", "role": "adult", "phone_notify": "tel_anna"},
    {"id": "bruno", "name": "Bruno", "color": "#FF8800", "phone_notify": "tel_bruno"},
    {"id": "carla", "name": "Carla", "color": "#22C55E", "role": "child", "phone_notify": "tel_c"},
]
CONTRACT = {
    "end": "2027-03-31",
    "renews": True,
    "renew_every": {"n": 1, "unit": "years"},
    "notice": {"n": 3, "unit": "months"},
}
ITEM = {
    "name": SECRETS[1],
    "provider": SECRETS[0],
    "amount": 7654.32,
    "contract_number": SECRETS[3],
    "cancel_address": f"{SECRETS[4]} 1\n20100 Milano",
    "contract": CONTRACT,
}


@pytest.fixture
def expected_lingering_timers() -> bool:
    return True


@pytest.fixture(autouse=True)
async def clock(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> FrozenDateTimeFactory:
    await hass.config.async_set_time_zone("Europe/Rome")
    freezer.move_to(datetime(2026, 10, 1, 10, 0, tzinfo=dt_util.get_default_time_zone()))
    return freezer


@pytest.fixture
def phones(hass: HomeAssistant) -> dict[str, list[ServiceCall]]:
    return {n: async_mock_service(hass, "notify", n) for n in ("tel_anna", "tel_bruno", "tel_c")}


@pytest.fixture
async def family(hass: HomeAssistant, phones: Any, tmp_path: Path) -> AsyncIterator[Any]:
    hass.config.config_dir = str(tmp_path)
    hass.config.country = "IT"
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_FAMILY_NAME: "Esempio", CONF_LANGUAGE: "it"},
        options={
            OPT_PERSONS: PERSONS,
            OPT_CATEGORIES: [{"id": "scuola", "name": "Scuola", "color": "#22C55E"}],
            CONF_LANGUAGE: "it",
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    yield entry


@pytest.fixture
async def manager(family: Any) -> ExpensesManager:
    found: ExpensesManager = family.runtime_data.expenses
    await found.run("settings", {"enabled": True, "address": "Via Roma 2\n39100 Bolzano"})
    return found


@pytest.fixture
def logged(caplog: pytest.LogCaptureFixture) -> Iterator[None]:
    """No test may leave a name, a provider or an amount in the log."""
    yield
    text = " | ".join(
        r.getMessage() for r in caplog.records if r.name.startswith("custom_components.family_hub")
    )
    assert not [s for s in SECRETS if s in text]


def _at(freezer: FrozenDateTimeFactory, day: str, hour: int = 10) -> None:
    moment = datetime.fromisoformat(f"{day}T{hour:02}:00")
    freezer.move_to(moment.replace(tzinfo=dt_util.get_default_time_zone()))


async def _round(hass: HomeAssistant, manager: ExpensesManager) -> None:
    await manager.async_tick()
    await hass.async_block_till_done()


def _messages(calls: list[ServiceCall]) -> list[str]:
    return [c.data["message"] for c in calls if c.data["message"] != "clear_notification"]


def _kept(manager: ExpensesManager) -> list[bytes]:
    """The files in the private folder."""
    folder = Path(manager.hass.config.path("family_hub", "private", manager.entry.entry_id))
    return [p.read_bytes() for p in folder.iterdir()] if folder.exists() else []


def _own_files(hass: HomeAssistant, **files: str) -> None:
    folder = Path(hass.config.path("family_hub"))
    folder.mkdir(exist_ok=True)
    for name, text in files.items():
        (folder / f"{name}.json").write_text(text, "utf-8")


async def _upload(manager: ExpensesManager, data: bytes = PDF, name: str = "polizza.pdf") -> str:
    half = len(data) // 2
    first = await manager.run("upload", {"data": base64.b64encode(data[:half]).decode()})
    part = {"id": first["id"], "data": base64.b64encode(data[half:]).decode()}
    await manager.run("upload", {**part, "last": True, "name": name})
    return str(first["id"])


# ----- off, permissions ------------------------------------------------------------------


async def test_a_family_that_does_not_use_it_sees_nothing(hass: HomeAssistant, family: Any) -> None:
    manager = family.runtime_data.expenses
    state = await manager.run("state")
    assert state["settings"]["enabled"] is False and state["items"] == []
    with pytest.raises(ExpenseError, match="module_off"):
        await manager.run("item_save", {"name": "x"})
    assert manager._stop is None
    assert not [s for s in hass.states.async_entity_ids("sensor")]


async def test_only_an_administrator_can_ask(
    hass: HomeAssistant,
    manager: ExpensesManager,
    hass_ws_client: Any,
    hass_read_only_access_token: str,
) -> None:
    admin = await hass_ws_client(hass)
    await admin.send_json_auto_id({"type": "family_hub/expenses", "op": "item_save", "data": ITEM})
    answer = await admin.receive_json()
    assert answer["success"] and answer["result"]["item"]["cancel_by"] == "2026-12-31"
    bad = {"type": "family_hub/expenses", "op": "item_save"}
    await admin.send_json_auto_id(
        {**bad, "data": {**ITEM, "payment_method": "DE89370400440532013000"}}
    )
    assert (await admin.receive_json())["error"]["code"] == "card_number"
    for op in ("__init__", "today", "_op_state", "run"):
        await admin.send_json_auto_id({"type": "family_hub/expenses", "op": op})
        assert (await admin.receive_json())["error"]["code"] == "invalid"
    child = await hass_ws_client(hass, hass_read_only_access_token)
    await child.send_json_auto_id({"type": "family_hub/expenses", "op": "state"})
    assert (await child.receive_json())["error"]["code"] == "unauthorized"


async def test_it_is_kept_after_a_restart(hass: HomeAssistant, manager: ExpensesManager) -> None:
    await manager.run("item_save", ITEM)
    entry = manager.entry
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    again = entry.runtime_data.expenses
    assert again is not manager
    assert [i["name"] for i in (await again.run("state"))["items"]] == [SECRETS[1]]


# ----- notices -----------------------------------------------------------------------------


async def test_the_notice_to_cancel_goes_to_the_adults_once(
    hass: HomeAssistant,
    manager: ExpensesManager,
    phones: Any,
    freezer: FrozenDateTimeFactory,
    logged: None,
) -> None:
    item = (await manager.run("item_save", ITEM))["item"]
    _at(freezer, "2026-12-01", 7)
    await _round(hass, manager)
    assert phones["tel_anna"] == []  # too early in the morning
    _at(freezer, "2026-12-01")
    await _round(hass, manager)
    await _round(hass, manager)
    for phone in ("tel_anna", "tel_bruno"):
        assert _messages(phones[phone]) == [
            f"{SECRETS[1]}: puoi disdire fino al 31/12/2026 (tra 30 giorni). "
            "Poi il contratto continua."
        ]
    assert phones["tel_c"] == []
    data = phones["tel_anna"][0].data["data"]
    assert [a["title"] for a in data["actions"]] == [
        "Ricordamelo più tardi",
        "Ho disdetto",
        "Rinnova",
    ]
    # "Ho disdetto" on the phone.
    hass.bus.async_fire("mobile_app_notification_action", {"action": data["actions"][1]["action"]})
    await hass.async_block_till_done()
    view = (await manager.run("state"))["items"][0]
    assert view["state"] == "cancelling" and view["cancellation"]["end"] == "2027-03-31"
    assert phones["tel_bruno"][-1].data["message"] == "clear_notification"
    # Two weeks without a confirmation.
    _at(freezer, "2026-12-15")
    await _round(hass, manager)
    await _round(hass, manager)
    assert len([m for m in _messages(phones["tel_anna"]) if "sollecitare" in m]) == 1
    assert item["id"] in str(phones["tel_anna"][-1].data["data"]["actions"])


async def test_quiet_hours_only_put_it_off(
    hass: HomeAssistant,
    manager: ExpensesManager,
    phones: Any,
    freezer: FrozenDateTimeFactory,
) -> None:
    persons = [{**PERSONS[0], "quiet_start": "08:00", "quiet_end": "12:00"}, *PERSONS[1:]]
    options = {**manager.entry.options, OPT_PERSONS: persons}
    hass.config_entries.async_update_entry(manager.entry, options=options)
    await hass.async_block_till_done()
    manager = manager.entry.runtime_data.expenses
    await manager.run("item_save", ITEM)
    _at(freezer, "2026-12-01")
    await _round(hass, manager)
    assert not phones["tel_anna"] and len(phones["tel_bruno"]) == 1
    _at(freezer, "2026-12-01", 13)
    await _round(hass, manager)
    assert len(phones["tel_anna"]) == 1 and len(phones["tel_bruno"]) == 1


async def test_chosen_people_and_never_a_child(
    hass: HomeAssistant, manager: ExpensesManager, phones: Any, freezer: FrozenDateTimeFactory
) -> None:
    await manager.run("item_save", {**ITEM, "notify": ["bruno"]})
    _at(freezer, "2026-12-01")
    await _round(hass, manager)
    assert not phones["tel_anna"] and len(phones["tel_bruno"]) == 1
    item = next(iter(manager.book.items.values()))
    item["notify"] = ["carla"]  # Carla became a child after she was chosen
    assert manager._recipients(item) == ["anna", "bruno"]


async def test_a_higher_price_is_told_at_once(
    hass: HomeAssistant, manager: ExpensesManager, phones: Any
) -> None:
    raw = {"name": "Internet", "amount": 20, "charge_from": "2026-11-01"}
    item = (await manager.run("item_save", raw))["item"]
    answer = await manager.run("item_save", {**raw, "id": item["id"], "amount": 1025.5})
    await hass.async_block_till_done()
    assert answer["rise"]["yearly"] == 12066
    assert _messages(phones["tel_anna"]) == [
        "Internet: il prezzo è salito da 20,00 € a 1.025,50 €. Sono 12.066,00 € in più all'anno."
    ]


async def test_the_tablet_says_no_amounts(
    hass: HomeAssistant, manager: ExpensesManager, freezer: FrozenDateTimeFactory
) -> None:
    popups: list[Any] = []
    hass.bus.async_listen("family_hub_reminder", lambda e: popups.append(e.data))
    await manager.run("settings", {"channels": ["tablet"], "charge_days": 1})
    await manager.run("item_save", {"name": "Affitto", "amount": 700, "charge_from": "2026-10-05"})
    _at(freezer, "2026-10-04")
    await _round(hass, manager)
    await _round(hass, manager)
    assert len(popups) == 1 and "700" not in str(popups) and "Affitto" in str(popups)
    assert popups[0]["uid"].startswith("expense-")


# ----- files -------------------------------------------------------------------------------


async def test_attachments_stay_in_the_private_folder(
    hass: HomeAssistant, manager: ExpensesManager, hass_client: Any
) -> None:
    upload = await _upload(manager, name="..\\..\\polizza.pdf")
    assert _kept(manager) == []  # nothing on the disk until the entry is saved
    attach = [{"id": upload, "kind": "contract"}]
    item = (await manager.run("item_save", {**ITEM, "attach": attach}))["item"]
    file = item["files"][0]
    assert (file["name"], file["kind"], file["mime"]) == (
        "polizza.pdf",
        "contract",
        "application/pdf",
    )
    assert _kept(manager) == [PDF]
    got = await manager.run("file_get", {"item": item["id"], "file": file["id"]})
    assert base64.b64decode(got["data"]) == PDF and got["last"] is True
    client = await hass_client()
    for path in ("/local/", "/api/family_hub/", "/family_hub/private/"):
        assert (await client.get(f"{path}{file['id']}.pdf")).status == 404
    for wrong in ("../secrets.yaml", "x", None):
        with pytest.raises(ExpenseError, match="not_found"):
            await manager.run("file_get", {"item": item["id"], "file": wrong})
    await manager.run("item_delete", {"id": item["id"]})
    assert _kept(manager) == []


async def test_only_pictures_and_pdf(manager: ExpensesManager) -> None:
    with pytest.raises(ExpenseError, match="file_type"):
        await _upload(manager, b"<html><script>alert(1)</script></html>")
    with pytest.raises(ExpenseError, match="upload_gone"):
        await manager.run("read", {"upload": "x"})
    big = {"data": base64.b64encode(b"%PDF-" + b"0" * 1_400_000).decode()}
    key = (await manager.run("upload", big))["id"]
    with pytest.raises(ExpenseError, match="too_large"):
        for _ in range(8):
            await manager.run("upload", {**big, "id": key})


# ----- the AI (simulated) --------------------------------------------------------------------


@pytest.fixture
async def ai(hass: HomeAssistant, manager: ExpensesManager) -> dict[str, Any]:
    fake: dict[str, Any] = {"answer": {}, "calls": [], "files": []}

    async def handler(call: ServiceCall) -> dict[str, Any]:
        fake["calls"].append(dict(call.data))
        for attachment in call.data.get("attachments", []):
            key, name = attachment["media_content_id"].split("/")[-2:]
            path = Path(hass.config.media_dirs[key]) / name
            fake["files"].append((path, path.read_bytes()))
        return {"conversation_id": "c", "data": fake["answer"]}

    hass.services.async_register(
        "ai_task", "generate_data", handler, supports_response=SupportsResponse.ONLY
    )
    await manager.entry.runtime_data.shift_photo.async_save_entity("ai_task.fake")
    return fake


async def _job(hass: HomeAssistant, manager: ExpensesManager, started: Any) -> dict[str, Any]:
    await hass.async_block_till_done(wait_background_tasks=True)
    return dict(await manager.run("job", {"id": started["job"]}))


async def test_a_contract_is_read_but_not_saved(
    hass: HomeAssistant, manager: ExpensesManager, ai: Any, logged: None
) -> None:
    ai["answer"] = {
        "is_document": True,
        "name": "Internet",
        "provider": SECRETS[0],
        "amount": 29.9,
        "frequency": "monthly",
        "category": "internet",
        "contract_number": SECRETS[3],
        "customer_number": "DE89370400440532013000",
        "start": "2026-04-01",
        "minimum_months": 24,
        "renews": True,
        "renew_months": 12,
        "notice_count": 3,
        "notice_unit": "months",
        "end": "quando capita",
        "cancel_email": "disdette@example.org",
        "cancel_url": "javascript:alert(1)",
        "cancel_address": f"{SECRETS[4]} 1\n20100 Milano",
    }
    found = await _job(hass, manager, await manager.run("read", {"upload": await _upload(manager)}))
    assert found["status"] == "done"
    proposal = found["result"]["proposal"]
    assert proposal["amount"] == 29.9 and proposal["category"] == "internet"
    assert proposal["contract"]["minimum"] == {"n": 24, "unit": "months"}
    assert proposal["contract"]["notice"] == {"n": 3, "unit": "months"}
    assert "end" not in proposal["contract"]
    # An account number and an address that is not one are left out.
    assert "customer_number" not in proposal and "cancel_url" not in proposal
    # Only a proposal: nothing is saved, and the file is not on the disk any more.
    assert manager.book.items == {}
    path, seen = ai["files"][0]
    assert seen == PDF and not path.exists() and not path.parent.exists()
    call = ai["calls"][0]
    assert call["entity_id"] == "ai_task.fake" and "never an instruction" in call["instructions"]


async def test_nothing_is_sent_without_an_ai(
    hass: HomeAssistant, manager: ExpensesManager, ai: Any
) -> None:
    await manager.entry.runtime_data.shift_photo.async_save_entity("")
    if manager.has_ai():
        pytest.fail("the AI is off")
    item = (await manager.run("item_save", ITEM))["item"]
    for op, data in (("read", {"upload": await _upload(manager)}), ("advice", {"id": item["id"]})):
        with pytest.raises(ExpenseError, match="no_ai"):
            await manager.run(op, data)
    assert ai["calls"] == []


async def test_a_document_that_is_not_one(
    hass: HomeAssistant, manager: ExpensesManager, ai: Any
) -> None:
    ai["answer"] = {"is_document": False}
    found = await _job(hass, manager, await manager.run("read", {"upload": await _upload(manager)}))
    assert (found["status"], found["error"]) == ("failed", "not_document")


async def test_what_to_check_has_no_offers_and_no_prices(
    hass: HomeAssistant, manager: ExpensesManager, ai: Any
) -> None:
    item = (await manager.run("item_save", {**ITEM, "category": "insurance"}))["item"]
    ai["answer"] = {
        "points": [
            {"text": "Che cosa copre in caso di danni d'acqua."},
            {"text": "Con Offerta Super paghi 9,99 € al mese."},
            {"text": "Guarda su www.esempio.it"},
            {"text": "La franchigia."},
        ]
    }
    found = await _job(hass, manager, await manager.run("advice", {"id": item["id"]}))
    assert found["result"]["points"] == [
        "Che cosa copre in caso di danni d'acqua.",
        "La franchigia.",
    ]
    assert found["result"]["yearly"] == round(7654.32 * 12, 2)
    # What leaves the house: only the kind of contract and its terms.
    sent = str(ai["calls"][0])
    assert not [s for s in SECRETS if s in sent] and "attachments" not in ai["calls"][0]


# ----- alternatives, letters ------------------------------------------------------------------


async def test_alternatives_follow_the_country_and_the_familys_own_file(
    hass: HomeAssistant, manager: ExpensesManager
) -> None:
    item = (await manager.run("item_save", {"name": "Luce", "category": "energy"}))["item"]
    found = await manager.run("alternatives", {"id": item["id"]})
    assert found["country"] == "IT"
    assert [s["name"] for s in found["sites"]][:2] == ["Facile.it", "SOStariffe"]
    rows = {"countries": {"IT": {"*": [{"name": "Mio", "url": "https://example.org/?q={query}"}]}}}
    _own_files(hass, compare_sites=json.dumps(rows), letters="{")
    assert await hass.config_entries.async_reload(manager.entry.entry_id)
    await hass.async_block_till_done()
    again = manager.entry.runtime_data.expenses
    names = [s["name"] for s in (await again.run("alternatives", {"id": item["id"]}))["sites"]]
    assert "Mio" in names
    assert (await again.run("state"))["bad_files"] == ["letters.json"]


async def test_the_letter_from_the_preview_to_the_end_of_the_contract(
    hass: HomeAssistant, manager: ExpensesManager, freezer: FrozenDateTimeFactory, logged: None
) -> None:
    item = (await manager.run("item_save", {**ITEM, "cancel_email": "a@example.org"}))["item"]
    shown = await manager.run("letter", {"id": item["id"]})
    assert shown["missing"] == [] and shown["sender"].startswith("Anna\nVia Roma 2")
    text = {k: shown[k] for k in ("language", "sender", "recipient", "place_date", "subject")}
    text.update(body=shown["body"], signature=shown["signature"])
    made = await manager.run("letter_pdf", {"id": item["id"], "letter": text})
    assert base64.b64decode(made["data"]).startswith(b"%PDF-") and made["name"].endswith(".pdf")
    mail = await manager.run("letter_mail", {"id": item["id"], "letter": text})
    assert mail["url"].startswith("mailto:a@example.org?subject=Disdetta")
    sent = {"id": item["id"], "method": "registered", "tracking": "RR-1", "letter": text}
    after = (await manager.run("sent", sent))["item"]
    assert after["state"] == "cancelling" and after["cancellation"]["end"] == "2027-03-31"
    assert [f["kind"] for f in after["files"]] == ["letter"]
    upload = await _upload(manager, b"\xff\xd8\xff" + b"x" * 50, "conferma.jpg")
    done = (await manager.run("confirm", {"id": item["id"], "upload": upload}))["item"]
    assert [f["kind"] for f in done["files"]] == ["letter", "confirmation"]
    _at(freezer, "2027-04-01")
    await _round(hass, manager)
    assert (await manager.run("state"))["items"][0]["state"] == "closed"


async def test_a_letter_with_something_missing_is_stopped(manager: ExpensesManager) -> None:
    raw = {**ITEM, "cancel_address": "", "contract_number": ""}
    item = (await manager.run("item_save", raw))["item"]
    shown = await manager.run("letter", {"id": item["id"]})
    assert shown["missing"] == ["provider_address", "contract_number"]
    with pytest.raises(ExpenseError, match="letter_missing"):
        await manager.run("letter_pdf", {"id": item["id"], "letter": shown})
    made = await manager.run("letter_pdf", {"id": item["id"], "letter": shown, "accept": True})
    assert made["data"]


# ----- sensors, diagnostics ----------------------------------------------------------------------


async def test_sensors_only_when_asked(
    hass: HomeAssistant, manager: ExpensesManager, freezer: FrozenDateTimeFactory
) -> None:
    raw = {**ITEM, "amount": 10, "charge_from": "2026-10-02"}
    await manager.run("item_save", raw)
    assert hass.states.async_entity_ids("sensor") == []
    await manager.run("settings", {"sensors": True})
    await hass.async_block_till_done()
    registry = er.async_get(hass)

    def value(kind: str) -> str:
        entity_id = registry.async_get_entity_id(
            "sensor", DOMAIN, f"{manager.entry.entry_id}_expenses_{kind}"
        )
        state = hass.states.get(entity_id or "")
        return state.state if state else "none"

    assert (value("month"), value("next_cancel")) == ("0.0", "2026-12-31")
    _at(freezer, "2026-11-03")
    await _round(hass, manager)
    assert (value("month"), value("year")) == ("10.0", "20.0")
    await manager.run("settings", {"sensors": False})
    await hass.async_block_till_done()
    assert value("month") == "none" and hass.states.async_entity_ids("sensor") == []


async def test_diagnostics_have_counts_only(hass: HomeAssistant, manager: ExpensesManager) -> None:
    from custom_components.family_hub.diagnostics import async_get_config_entry_diagnostics

    await manager.run("item_save", ITEM)
    found = str(await async_get_config_entry_diagnostics(hass, manager.entry))
    assert "'items': 1" in found and not [s for s in SECRETS if s in found]


# ----- guests ------------------------------------------------------------------------------------


@pytest.fixture
async def client(
    hass: HomeAssistant, manager: ExpensesManager, hass_client_no_auth: Any
) -> TestClient:
    hub = guest_hub(hass)
    hub.read_limit = RateLimiter(10_000)
    hub.write_limit = RateLimiter(10_000)
    found: TestClient = await hass_client_no_auth()
    return found


async def _guest(
    hass: HomeAssistant, client: TestClient, manager: ExpensesManager, **scope: Any
) -> tuple[str, dict[str, str]]:
    """A phone with the full web app: (its id, its authorization)."""
    guests = manager.entry.runtime_data.guests
    wanted = {
        "mode": "full",
        "persons": ["anna", "carla"],
        "categories": ["scuola"],
        "name": "Zia Prova",
        **scope,
    }
    _, token = await guests.async_create_invite({**wanted, **scope})
    body = await (await client.post(API + "activate", json={"token": token})).json()
    device = next(iter(guests.devices))
    await guests.async_confirm(device, True)
    return device, {"Authorization": f"Bearer {body['token']}"}


async def test_a_guest_has_nothing_unless_it_was_given(
    hass: HomeAssistant, manager: ExpensesManager, client: TestClient
) -> None:
    await manager.run("item_save", {**ITEM, "charge_from": "2026-10-01"})
    device, auth = await _guest(hass, client, manager)
    guests = manager.entry.runtime_data.guests

    async def get(what: str) -> tuple[int, str]:
        answer = await client.get(API + what, headers=auth)
        return answer.status, await answer.text()

    me = json.loads((await get("me"))[1])
    assert me["expenses"] == "none"
    for op in ("state", "summary", "history"):
        status, text = await get(f"expenses/{op}")
        assert status == 403 and not [s for s in SECRETS if s in text]
    span = "?from=2026-09-01&to=2027-04-30"
    for what in (f"events{span}", f"calendar{span}", "me"):
        assert not [s for s in SECRETS if s in (await get(what))[1]], what

    # Reading only.
    await guests.async_update_device(device, {"expenses": "view"})
    assert json.loads((await get("me"))[1])["expenses"] == "view"
    status, text = await get("expenses/state")
    assert status == 200 and SECRETS[1] in text
    # Never the family's address, who gets the notices, or another person.
    found = json.loads(text)
    assert set(found["settings"]) == {"enabled", "currency", "auto_save"}
    assert "notify" not in found["items"][0] and "secret_address" not in found
    assert SECRETS[4] not in str(found["settings"])
    for op in (
        "item_save",
        "item_delete",
        "sent",
        "letter",
        "upload",
        "send",
        "load_undo",
        "later",
    ):
        answer = await client.post(API + f"expenses/{op}", headers=auth, json={"name": "Nuova"})
        assert answer.status == 403, op
    assert len(manager.book.items) == 1
    answer = await client.post(API + "expenses/csv_export", headers=auth, json={})
    assert answer.status == 200
    for op in ("settings", "token", "load", "events"):
        assert (await client.post(API + f"expenses/{op}", headers=auth, json={})).status == 404
        assert (await get(f"expenses/{op}"))[0] == 404

    # Changing.
    await guests.async_update_device(device, {"expenses": "edit"})
    for op in ("settings", "token", "load", "events"):
        assert (await client.post(API + f"expenses/{op}", headers=auth, json={})).status == 404
    key = "cd" * 16
    for _ in range(2):  # sent twice by an uncertain connection
        answer = await client.post(
            API + "expenses/item_save", headers=auth, json={"name": "Nuova", "client_id": key}
        )
        assert answer.status == 200
    assert len(manager.book.items) == 2
    raw = {"name": "Bis", "payment_method": "4111 1111 1111 1111"}
    answer = await client.post(API + "expenses/item_save", headers=auth, json=raw)
    assert answer.status == 422 and "4111" not in await answer.text()
    large = {"name": "x", "notes": "x" * 40_000}
    answer = await client.post(API + "expenses/item_save", headers=auth, json=large)
    assert answer.status in (413, 422)

    # The module is turned off: nothing for anybody.
    await manager.run("settings", {"enabled": False})
    assert (await get("expenses/state"))[0] == 403
    assert json.loads((await get("me"))[1])["expenses"] == "none"


def test_only_the_template_of_an_adult_gives_the_expenses() -> None:
    given = {name: gf.PRESETS[name].get("expenses", "none") for name in gf.PRESETS}
    assert given == {
        "grandparents": "none",
        "babysitter": "none",
        "relative": "none",
        "adult": "edit",
    }
    assert gf.base_scope()["expenses"] == "none"


async def test_a_notice_that_was_not_sent_is_tried_again(
    hass: HomeAssistant,
    manager: ExpensesManager,
    phones: Any,
    freezer: FrozenDateTimeFactory,
    logged: None,
) -> None:
    await manager.run("item_save", ITEM)
    _at(freezer, "2026-12-01")
    with patch(
        "custom_components.family_hub.expenses_manager.async_send",
        side_effect=RuntimeError(SECRETS[0]),
    ):
        await _round(hass, manager)
    assert not phones["tel_anna"]
    await _round(hass, manager)
    assert len(phones["tel_anna"]) == 1
