"""End to end, 0.13.0b1: shifts put in the calendar from a photo of the shift table.

Against a real Home Assistant and a Chromium phone, with a stand-in for the AI Task entity:
the "Foto turni" button, "Condividi" (the share target: a multipart POST received by the
service worker), a photo taken without internet that waits in the outbox on the phone and is
sent when the connection is back, the notice with "Annulla", and the layout from 320 to 1920 px.
Names are invented.
"""

from __future__ import annotations

import asyncio
from datetime import timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from test_guests import _unlimited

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
ANDROID = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Mobile Safari/537.36"
)
JPEG = b"\xff\xd8\xff\xe0" + b"photo-of-the-table-Colleganomesegreto" * 20
TIMEOUT = 20_000
WIDTHS = [320, 360, 390, 768, 1024, 1280, 1920]


@pytest.fixture
def expected_lingering_tasks() -> bool:
    return True


@pytest.fixture
def expected_lingering_timers() -> bool:
    return True


async def _wait(check: Any, seconds: float = 25.0) -> bool:
    for _ in range(int(seconds * 5)):
        result = check()
        if asyncio.iscoroutine(result):
            result = await result
        if result:
            return True
        await asyncio.sleep(0.2)
    return False


def _entry(hass: HomeAssistant) -> MockConfigEntry:
    return hass.config_entries.async_entries(DOMAIN)[0]  # type: ignore[return-value]


def _shift_events(hass: HomeAssistant) -> list[dict[str, Any]]:
    return [r for r in _entry(hass).runtime_data.store.events.values() if r.get("shift_id")]


async def _panel(page: Any, hass: HomeAssistant, seen: list[int], idle: Any) -> None:
    """ "Completa": the panel's own "Foto turni" tab, for the phone's own person only."""
    await page.reload()
    await page.wait_for_selector("#menu-btn")
    await page.click("#menu-btn")
    await page.click("#menu-shifts")
    await page.wait_for_selector("#shifts-overlay:not([hidden])")
    # The shift types have a code column.
    await page.wait_for_selector("#shifts-models .shift-code")
    assert await page.input_value("#shifts-models .shift-code") == "G"
    await page.click("#tab-photo")
    await page.wait_for_selector("#photo-name")
    assert await page.input_value("#photo-name") == "Elia S."
    # Never the AI and never the secret address on a guest's phone.
    assert await page.locator("#photo-entity, #photo-noai, #photo-url-box").count() == 0
    await page.set_input_files(
        "#photo-file", {"name": "turni.jpg", "mimeType": "image/jpeg", "buffer": JPEG}
    )
    await page.wait_for_selector("#status-note:has-text('Foto ricevuta')")
    assert await _wait(lambda: len(_shift_events(hass)) == 2)
    await idle()
    assert seen == [1]
    undo = page.locator("#shifts-photo .photo-row button", has_text="Annulla")
    for _ in range(10):
        if await undo.count():
            break
        await page.click("#tab-models")
        await page.click("#tab-photo")
        await asyncio.sleep(0.5)
    for width in WIDTHS:
        await page.set_viewport_size({"width": width, "height": 900})
        over = await page.evaluate(
            "() => document.documentElement.scrollWidth - document.documentElement.clientWidth"
        )
        assert over <= 0, (width, over)
    await undo.first.click()
    assert await _wait(lambda: len(_shift_events(hass)) == 0)


@pytest.mark.parametrize("mode", ["simple", "full"])
async def test_shifts_from_a_photo(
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
            OPT_PERSONS: [{"id": "sofia", "name": "Sofia", "color": "#F97316", "role": "child"}],
            OPT_CATEGORIES: [{"id": "lavoro", "name": "Lavoro", "color": "#654321"}],
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    # The stand-in for the AI: the shift "G" on two days of next week, certain.
    first = dt_util.now().date() + timedelta(days=5)
    days = [first + timedelta(days=i) for i in range(2)]
    seen: list[int] = []

    async def generate(call: ServiceCall) -> dict[str, Any]:
        seen.append(len(call.data["attachments"]))
        return {
            "conversation_id": "c",
            "data": {
                "is_shift_roster": True,
                "person_found": True,
                "month": first.month,
                "year": first.year,
                "days": [{"date": d.isoformat(), "code": "G", "certainty": "high"} for d in days],
            },
        }

    hass.services.async_register(
        "ai_task", "generate_data", generate, supports_response=SupportsResponse.ONLY
    )
    hass.states.async_set(
        "ai_task.fake", "unknown", {"supported_features": 3, "friendly_name": "AI"}
    )

    ws = await hass_ws_client()

    async def admin(command: str, **data: Any) -> Any:
        await ws.send_json_auto_id({"type": f"family_hub/guest/{command}", **data})
        answer = await ws.receive_json()
        assert answer["success"], answer
        return answer["result"]

    created = await admin(
        "invite_create",
        invite={
            "name": "Nonna Èlia",
            "persons": ["sofia"],
            "categories": ["lavoro"],
            "permission": "edit_own",
            "approval": "direct",
            "has_shifts": True,
            "shifts_category": "lavoro",
            **({"mode": "full"} if mode == "full" else {}),
        },
    )
    client = await hass_client_no_auth()
    base = str(client.make_url("/")).rstrip("/") + "/api/family_hub/guest/"

    async with playwright_api.async_playwright() as p:
        try:
            browser = await p.chromium.launch(headless=True)
        except Exception as err:  # noqa: BLE001
            pytest.skip(f"Chromium for Playwright is not installed: {err}")
        try:
            context = await browser.new_context(
                viewport=PHONE,
                user_agent=ANDROID,
                is_mobile=True,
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
            if mode == "full":
                await page.wait_for_url("**/full.html")
                await page.wait_for_selector("#menu-btn")
            else:
                await page.wait_for_selector("#photo-button:not([hidden])")
            _unlimited(hass)  # the limits have their own tests; this one sends many photos

            token = await page.evaluate("() => FHOffline.get('token')")
            headers = {"Authorization": f"Bearer {token}"}
            api = "/api/family_hub/guest/api/"
            # The shift type "G" and the name in the table, set once.
            await client.put(
                f"{api}shifts/types",
                json={"types": [{"name": "Giorno", "start": "07:00", "end": "15:00", "code": "G"}]},
                headers=headers,
            )
            await hass.async_block_till_done()
            await client.put(
                f"{api}shifts/photo/settings",
                json={"name": "Elia S.", "aliases": [], "auto": True},
                headers=headers,
            )
            await _entry(hass).runtime_data.shift_photo.async_save_entity("ai_task.fake")
            await hass.async_block_till_done()

            async def idle() -> None:
                await _entry(hass).runtime_data.shift_photo.async_idle()
                await hass.async_block_till_done()

            if mode == "full":
                await _panel(page, hass, seen, idle)
                assert problems == []
                return

            # ----- 1. the "Foto turni" button -----
            await page.reload()
            await page.wait_for_selector("#photo-button:not([hidden])")
            await page.set_input_files(
                "#photo-file", {"name": "turni.jpg", "mimeType": "image/jpeg", "buffer": JPEG}
            )
            await page.wait_for_selector("#toast:has-text('Foto ricevuta, leggo i turni')")
            assert await _wait(lambda: len(_shift_events(hass)) == 2)
            await idle()
            await page.wait_for_selector("#photo-card:not([hidden]) #photo-undo")
            assert "inseriti" in await page.inner_text("#photo-line")
            assert seen == [1]
            # The picture is not kept anywhere on the server.
            assert all(
                "Colleganomesegreto" not in str(v)
                for v in _entry(hass).runtime_data.shift_photo.data.values()
            )

            # Same photo again: nothing changes (and the AI is not asked again).
            await page.set_input_files(
                "#photo-file", {"name": "turni.jpg", "mimeType": "image/jpeg", "buffer": JPEG}
            )
            await asyncio.sleep(1.5)
            await idle()
            assert len(_shift_events(hass)) == 2 and seen == [1]

            # ----- 2. "Annulla" restores the previous shifts -----
            await page.click("#photo-undo")
            assert await _wait(lambda: len(_shift_events(hass)) == 0)

            # ----- 3. "Condividi": the worker receives the multipart POST -----
            assert await _wait(lambda: page.evaluate("() => !!navigator.serviceWorker.controller"))
            history = len(_entry(hass).runtime_data.shift_photo.data["history"])
            other = bytes(JPEG) + b"-second"
            shared = await page.evaluate(
                """async ([url, bytes]) => {
                  const form = new FormData();
                  const blob = new Blob([new Uint8Array(bytes)], {type: 'image/jpeg'});
                  form.append('photo', blob, 'x.jpg');
                  const response = await fetch(url, {method: 'POST', body: form});
                  return {status: response.status, url: response.url};
                }""",
                [base + "share", list(other)],
            )
            assert shared["status"] == 200 and shared["url"].endswith("?shared=1")
            result = await page.evaluate("() => FHOffline.takeShareResult()")
            assert result["result"] == {"sent": True}
            assert await _wait(lambda: len(_shift_events(hass)) == 2)
            await idle()
            assert len(_entry(hass).runtime_data.shift_photo.data["history"]) == history + 1

            # ----- 4. no internet: the photo waits on the phone, then goes -----
            await page.click("#photo-undo")
            assert await _wait(lambda: len(_shift_events(hass)) == 0)
            await context.set_offline(True)
            third = bytes(JPEG) + b"-third"
            queued = await page.evaluate(
                """async ([url, bytes]) => {
                  const form = new FormData();
                  const blob = new Blob([new Uint8Array(bytes)], {type: 'image/jpeg'});
                  form.append('photo', blob, 'x.jpg');
                  await fetch(url, {method: 'POST', body: form});
                  return (await FHOffline.takeShareResult()).result;
                }""",
                [base + "share", list(third)],
            )
            assert queued == {"queued": True}
            assert await page.evaluate("() => FHOffline.photos().then(l => l.length)") == 1
            assert len(_shift_events(hass)) == 0
            await context.set_offline(False)
            # The page, the worker (Background Sync) or this call sends it: once, whoever is first.
            first_try = await page.evaluate("() => FHOffline.flush({force: true})")
            assert await _wait(
                lambda: page.evaluate("() => FHOffline.photos().then(l => l.length === 0)"), 30
            ), first_try
            assert await _wait(lambda: len(_shift_events(hass)) == 2)
            await idle()

            # ----- 5. not a picture / too big: refused on the phone -----
            refused = await page.evaluate(
                "() => FHOffline.sendPhoto(new Blob(['x'], {type: 'text/plain'}), 'text/plain')"
            )
            assert refused == {"error": "not_image"}

            # ----- 6. layout, 320 to 1920 px -----
            await page.reload()
            await page.wait_for_selector("#photo-button:not([hidden])")
            for width in WIDTHS:
                await page.set_viewport_size({"width": width, "height": 900})
                over = await page.evaluate(
                    "() => document.documentElement.scrollWidth - document.documentElement.clientWidth"  # noqa: E501
                )
                assert over <= 0, (width, over)
            await page.set_viewport_size(PHONE)
            await page.click("#shifts-button")
            await page.wait_for_selector("#board-photo")
            await page.click("#board-photo summary")
            await page.wait_for_selector("#photo-name")
            for width in WIDTHS:
                await page.set_viewport_size({"width": width, "height": 900})
                box = await page.evaluate(
                    "() => { const r = document.querySelector('#sheet .sheet').getBoundingClientRect();"  # noqa: E501
                    " return [r.left, r.right, window.innerWidth]; }"
                )
                assert box[0] >= -1 and box[1] <= box[2] + 1, (width, box)
            assert problems == []
        finally:
            await browser.close()
