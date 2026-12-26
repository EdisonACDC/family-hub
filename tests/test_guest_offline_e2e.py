"""End to end, 0.12.0b4: the guest web app works without internet, in "Semplice" and "Completa".

Against a real Home Assistant and a Chromium phone: it opens offline from the copy kept on the
phone (days of another week included), an appointment added offline waits in a queue on the phone
(marked "In attesa di invio") and survives closing and reopening, it is sent by itself when the
connection returns (once only, even when the answer is lost), a refusal leaves it on the phone as
"Non inviato", and an access taken away empties the copy and the queue. Names are invented.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import re
from datetime import timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.family_hub.const import (
    CONF_FAMILY_NAME,
    CONF_FIRST_WEEKDAY,
    CONF_LANGUAGE,
    DOMAIN,
    OPT_CATEGORIES,
    OPT_PERSONS,
)

playwright_api = pytest.importorskip("playwright.async_api")

PHONE = {"width": 390, "height": 844}
TABLET = {"width": 1180, "height": 820}  # "Completa" on a tablet: the week with its arrows
ANDROID = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Mobile Safari/537.36"
)
TIMEOUT = 20_000
POST_EVENTS = re.compile(r".*/api/family_hub/guest/api/events$")
IDB_KEYS = """() => new Promise(resolve => {
  const request = indexedDB.open('family-hub-guest');
  request.onsuccess = () => {
    const db = request.result;
    if (!db.objectStoreNames.contains('kv')) { resolve([]); return; }
    const keys = db.transaction('kv', 'readonly').objectStore('kv').getAllKeys();
    keys.onsuccess = () => resolve(keys.result.sort());
  };
  request.onerror = () => resolve(null);
})"""


def _day(offset: int) -> str:
    return (dt_util.now().date() + timedelta(days=offset)).isoformat()


def _dmy(offset: int) -> str:
    """The date as the panel's field takes it: dd/mm/yyyy."""
    return (dt_util.now().date() + timedelta(days=offset)).strftime("%d/%m/%Y")


@pytest.fixture
def expected_lingering_tasks() -> bool:
    return True  # Playwright's own pipes


@pytest.fixture
def expected_lingering_timers() -> bool:
    return True


async def _wait(check: Any, seconds: float = 25.0) -> bool:
    """Waits until check() is true (it may be a coroutine function)."""
    for _ in range(int(seconds * 5)):
        result = check()
        if asyncio.iscoroutine(result):
            result = await result
        if result:
            return True
        await asyncio.sleep(0.2)
    return False


@pytest.mark.parametrize("expected_lingering_tasks", [True])
@pytest.mark.parametrize("mode", ["simple", "full"])
async def test_the_web_app_works_without_internet(
    hass: HomeAssistant,
    hass_client_no_auth: Any,
    hass_ws_client: Any,
    socket_enabled: Any,
    mode: str,
) -> None:
    assert await async_setup_component(hass, "http", {})
    await hass.config.async_set_time_zone("Europe/Rome")
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_FAMILY_NAME: "Esempio", CONF_LANGUAGE: "it", CONF_FIRST_WEEKDAY: "monday"},
        options={
            CONF_LANGUAGE: "it",
            OPT_PERSONS: [
                {"id": "sofia", "name": "Sofia", "color": "#F97316", "role": "child"},
                {"id": "mamma", "name": "Mamma Segreta", "color": "#123456", "role": "adult"},
            ],
            OPT_CATEGORIES: [
                {"id": "scuola", "name": "Scuola", "color": "#10B981"},
                {"id": "lavoro", "name": "Lavoro riservato", "color": "#654321"},
            ],
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    for summary, persons, category, day in (
        ("Recita vicina", ["sofia"], "scuola", 1),
        ("Gita lontana", ["sofia"], "scuola", 10),  # another week, inside the 90 days
        ("CENA-RISERVATA", ["mamma"], "lavoro", 1),
    ):
        await hass.services.async_call(
            DOMAIN,
            "add_event",
            {
                "category": category,
                "summary": summary,
                "persons": persons,
                "start": f"{_day(day)} 10:00:00",
                "end": f"{_day(day)} 11:00:00",
            },
            blocking=True,
        )
    ws = await hass_ws_client()

    async def admin(command: str, **data: Any) -> Any:
        await ws.send_json_auto_id({"type": f"family_hub/guest/{command}", **data})
        answer = await ws.receive_json()
        assert answer["success"], answer
        return answer["result"]

    invite: dict[str, Any] = {
        "name": "Nonna Èlia",
        "persons": ["sofia"],
        "categories": ["scuola"],
        "permission": "edit_own",
        "approval": "direct",
    }
    if mode == "full":
        invite["mode"] = "full"
    created = await admin("invite_create", invite=invite)
    client = await hass_client_no_auth()
    base = str(client.make_url("/")).rstrip("/") + "/api/family_hub/guest/"
    store = entry.runtime_data.store

    def server_titles(title: str) -> list[str]:
        return [r["summary"] for r in store.events.values() if r["summary"] == title]

    async with playwright_api.async_playwright() as p:
        try:
            browser = await p.chromium.launch(headless=True)
        except Exception as err:  # noqa: BLE001
            pytest.skip(f"Chromium for Playwright is not installed: {err}")
        try:
            context = await browser.new_context(
                viewport=TABLET if mode == "full" else PHONE,
                user_agent=ANDROID,
                is_mobile=mode != "full",
                has_touch=True,
                locale="it-IT",
                timezone_id="Europe/Rome",
            )
            page = await context.new_page()
            page.set_default_timeout(TIMEOUT)
            problems: list[str] = []
            page.on("pageerror", lambda err: problems.append(str(err)))
            await page.goto(f"{base}#i={created['link'].split('#i=', 1)[1]}")
            await page.click("#install-continue")
            await page.wait_for_selector("text=In attesa della conferma della famiglia")
            device = next(d for d in (await admin("list"))["devices"] if d["status"] == "pending")
            await admin("device_confirm", device_id=device["id"], accept=True)
            await hass.async_block_till_done()

            full = mode == "full"
            if full:
                await page.wait_for_url("**/full.html")
                await page.wait_for_selector("#week .event:has-text('Recita vicina')")
            else:
                await page.wait_for_selector("#days >> text=Recita vicina")
            # Never the adult's private appointment, on screen or in the copy.
            assert "CENA-RISERVATA" not in await page.content()

            # The copy (30 days back, 90 ahead) and the files of the app are on the phone.
            assert await _wait(
                lambda: page.evaluate(
                    "() => FHOffline.copy().then(c => !!c && c.events.length >= 2)"
                )
            )
            assert await _wait(
                lambda: page.evaluate(
                    """async () => {
                      const keys = await caches.keys();
                      if (!keys.includes('family-hub-guest-v9')) return false;
                      const files = await (await caches.open('family-hub-guest-v9')).keys();
                      return files.length >= 16 && !!navigator.serviceWorker.controller;
                    }"""
                )
            )
            copy = await page.evaluate("() => FHOffline.copy()")
            assert "CENA-RISERVATA" not in json.dumps(copy)
            assert {e["title"] for e in copy["events"]} == {"Recita vicina", "Gita lontana"}

            # ----- 1. no internet: the app opens from the copy -----
            await context.set_offline(True)
            await page.reload()
            if full:
                await page.wait_for_selector("#fh-offline-strip:not([hidden])")
                assert page.url.endswith("/full.html") or "/full.html" in page.url
                await page.wait_for_selector("#week .event:has-text('Recita vicina')")
                await page.click("#next-week")
                await page.wait_for_selector("#week .event:has-text('Gita lontana')")
                strip = await page.inner_text("#fh-offline-strip")
            else:
                await page.wait_for_selector("#offline:not([hidden])")
                await page.wait_for_selector("#days >> text=Recita vicina")
                await page.click("#tab-week")
                await page.click("#week-next")
                await page.wait_for_selector("#days >> text=Gita lontana")
                await page.click("#tab-list")
                strip = await page.inner_text("#offline")
            assert "Non aggiornato – senza connessione" in strip
            assert "Ultimo aggiornamento:" in strip

            # ----- 2. an appointment added offline waits on the phone -----
            if full:
                await page.click("#add-btn")
                await page.wait_for_selector("#event-overlay:not([hidden])")
                await page.fill("#event-form input[name='summary']", "Merenda senza rete")
                await page.fill("#event-form input[name='date']", _dmy(3))
                await page.fill("#event-form input[name='start_time']", "16:00")
                await page.fill("#event-form input[name='end_time']", "17:00")
                await page.locator("#event-persons label", has_text="Sofia").click()
                await page.click("#event-form button[type='submit']")
                await page.wait_for_selector("#event-overlay", state="hidden")
                await page.click("#prev-week")
                card = page.locator("#week .event", has_text="Merenda senza rete")
            else:
                await page.click("#add-button")
                await page.fill("#f-title", "Merenda senza rete")
                await page.click('[data-name="category"] [data-value="scuola"]')
                await page.fill("#f-date", _day(3))
                await page.fill("#f-start", "16:00")
                await page.fill("#f-end", "17:00")
                await page.click("#f-save")
                await page.wait_for_selector(
                    "text=Salvato sul telefono: verrà inviato appena c'è internet."
                )
                card = page.locator(".event", has_text="Merenda senza rete")
            await card.wait_for()
            assert "In attesa di invio" in await card.inner_text()
            assert "queued" in (await card.get_attribute("class") or "")
            assert server_titles("Merenda senza rete") == []
            (queued,) = await page.evaluate("() => FHOffline.outbox()")
            assert re.fullmatch(r"[0-9a-f]{32}", queued["client_id"])
            assert queued["payload"]["title"] == "Merenda senza rete"

            # Closed and opened again, still offline: it is still there.
            await page.reload()
            if full:
                await page.wait_for_selector("#fh-offline-strip:not([hidden])")
                card = page.locator("#week .event", has_text="Merenda senza rete")
            else:
                await page.wait_for_selector("#offline:not([hidden])")
                card = page.locator(".event", has_text="Merenda senza rete")
            await card.wait_for()
            assert "In attesa di invio" in await card.inner_text()

            # ----- 3. the connection returns: it is sent by itself, once -----
            await context.set_offline(False)
            if not await _wait(lambda: len(server_titles("Merenda senza rete")) == 1, 12):
                await page.evaluate("() => window.dispatchEvent(new Event('online'))")
            assert await _wait(lambda: len(server_titles("Merenda senza rete")) == 1)
            assert await _wait(
                lambda: page.evaluate("() => FHOffline.outbox().then(l => l.length === 0)")
            )
            await page.wait_for_selector(".event.queued", state="detached")
            assert await _wait(
                lambda: page.evaluate(
                    "() => FHOffline.copy().then("
                    "c => c.events.some(e => e.title === 'Merenda senza rete'))"
                )
            )
            await asyncio.sleep(1)
            assert len(server_titles("Merenda senza rete")) == 1

            async def flush_now() -> dict[str, Any]:
                """Sends now; waits while the page itself is sending (it has the lock)."""
                for _ in range(50):
                    answer = await page.evaluate("() => FHOffline.flush({ force: true })")
                    if not answer["busy"]:
                        return dict(answer)
                    await asyncio.sleep(0.2)
                raise AssertionError("the outbox stayed busy")

            # ----- 4. the answer gets lost after Family Hub took it: no second appointment -----
            async def lose_answer(route: Any) -> None:
                if route.request.method != "POST":
                    await route.continue_()
                    return
                await route.fetch()  # Family Hub receives and answers...
                await route.abort()  # ...and the phone never sees the answer

            await page.route(POST_EVENTS, lose_answer)
            if full:
                await page.click("#add-btn")
                await page.wait_for_selector("#event-overlay:not([hidden])")
                await page.fill("#event-form input[name='summary']", "Risposta persa")
                await page.fill("#event-form input[name='date']", _dmy(4))
                await page.fill("#event-form input[name='start_time']", "18:00")
                await page.fill("#event-form input[name='end_time']", "19:00")
                await page.locator("#event-persons label", has_text="Sofia").click()
                await page.click("#event-form button[type='submit']")
                await page.wait_for_selector("#event-overlay", state="hidden")
            else:
                await page.click("#add-button")
                await page.fill("#f-title", "Risposta persa")
                await page.click('[data-name="category"] [data-value="scuola"]')
                await page.fill("#f-date", _day(4))
                await page.fill("#f-start", "18:00")
                await page.fill("#f-end", "19:00")
                await page.click("#f-save")
            assert await _wait(lambda: len(server_titles("Risposta persa")) == 1)
            assert await _wait(
                lambda: page.evaluate("() => FHOffline.outbox().then(l => l.length === 1)")
            )
            await page.unroute(POST_EVENTS)
            result = await flush_now()
            assert result["sent"] == 1
            assert await _wait(
                lambda: page.evaluate("() => FHOffline.outbox().then(l => l.length === 0)")
            )
            await asyncio.sleep(0.5)
            assert len(server_titles("Risposta persa")) == 1

            # ----- 5. Family Hub says no while sending: it stays on the phone, "Non inviato" -----
            await context.set_offline(True)
            if full:
                await page.reload()
                await page.wait_for_selector("#fh-offline-strip:not([hidden])")
                await page.click("#add-btn")
                await page.wait_for_selector("#event-overlay:not([hidden])")
                await page.fill("#event-form input[name='summary']", "Non permesso")
                await page.fill("#event-form input[name='date']", _dmy(5))
                await page.fill("#event-form input[name='start_time']", "09:00")
                await page.fill("#event-form input[name='end_time']", "10:00")
                await page.locator("#event-persons label", has_text="Sofia").click()
                await page.click("#event-form button[type='submit']")
                await page.wait_for_selector("#event-overlay", state="hidden")
            else:
                await page.click("#add-button")
                await page.fill("#f-title", "Non permesso")
                await page.click('[data-name="category"] [data-value="scuola"]')
                await page.fill("#f-date", _day(5))
                await page.fill("#f-start", "09:00")
                await page.fill("#f-end", "10:00")
                await page.click("#f-save")
                await page.wait_for_selector(".event.queued")

            async def refuse(route: Any) -> None:
                if route.request.method != "POST":
                    await route.continue_()
                    return
                await route.fulfill(
                    status=403,
                    content_type="application/json",
                    body=json.dumps({"error": "forbidden"}),
                )

            await page.route(POST_EVENTS, refuse)
            await context.set_offline(False)
            result = await flush_now()
            assert result["sent"] == 0 and result["failed"] == 1
            (waiting,) = await page.evaluate("() => FHOffline.outbox()")
            assert waiting["state"] == "failed" and waiting["reason"] == "forbidden"
            assert server_titles("Non permesso") == []
            await page.reload()
            card = page.locator(".event", has_text="Non permesso")
            await card.first.wait_for()
            assert "Non inviato" in await page.content()
            await page.unroute(POST_EVENTS)
            if not full:
                # Corrected or tried again from the card: sent.
                await page.click(".event:has-text('Non permesso')")
                await page.click("#queued-retry")
                assert await _wait(lambda: len(server_titles("Non permesso")) == 1)
                assert await _wait(
                    lambda: page.evaluate("() => FHOffline.outbox().then(l => l.length === 0)")
                )

            # ----- 6. access taken away: the copy and the queue are gone -----
            await context.set_offline(True)
            if full:
                await page.reload()
                await page.wait_for_selector("#fh-offline-strip:not([hidden])")
                await page.click("#add-btn")
                await page.wait_for_selector("#event-overlay:not([hidden])")
                await page.fill("#event-form input[name='summary']", "Ultimo")
                await page.fill("#event-form input[name='date']", _dmy(6))
                await page.fill("#event-form input[name='start_time']", "09:00")
                await page.fill("#event-form input[name='end_time']", "10:00")
                await page.locator("#event-persons label", has_text="Sofia").click()
                await page.click("#event-form button[type='submit']")
                await page.wait_for_selector("#event-overlay", state="hidden")
            else:
                await page.click("#add-button")
                await page.fill("#f-title", "Ultimo")
                await page.click('[data-name="category"] [data-value="scuola"]')
                await page.fill("#f-date", _day(6))
                await page.fill("#f-start", "09:00")
                await page.fill("#f-end", "10:00")
                await page.click("#f-save")
                await page.wait_for_selector(".event.queued")
            assert await page.evaluate("() => FHOffline.outbox().then(l => l.length)") >= 1
            await admin("device_disable", device_id=device["id"])
            await context.set_offline(False)
            # The browser may tell the page first, and the page may already be on its way out.
            with contextlib.suppress(playwright_api.Error):
                await page.evaluate("() => window.dispatchEvent(new Event('online'))")
            await page.wait_for_selector("text=Accesso disattivato", timeout=30_000)
            assert await page.evaluate(IDB_KEYS) == ["ended"]
            assert server_titles("Ultimo") == []
            assert "Gita lontana" not in await page.content()
            assert not problems, problems
        finally:
            await browser.close()
