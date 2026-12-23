"""End to end, 0.13.0b1: shifts put in the calendar from a photo of the shift table.

Against a real Home Assistant and a Chromium phone, with a stand-in for the AI Task entity:
the "Foto turni" button, "Condividi" (the share target: a multipart POST received by the
service worker), a photo taken without internet that waits in the outbox on the phone and is
sent when the connection is back, the notice with "Annulla", and the layout from 320 to 1920 px.
0.13.0b2: "Scatta foto" and "Galleria" on phones and on a PC (webcam, drop, paste, a refused
camera), and the photo drawn again before it leaves: smaller, turned as EXIF says, without GPS.
Names are invented.
"""

from __future__ import annotations

import asyncio
import base64
import io
from datetime import timedelta
from pathlib import Path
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
Image = pytest.importorskip("PIL.Image")

PHONE = {"width": 390, "height": 844}
ANDROID = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Mobile Safari/537.36"
)
GUIDE = "https://github.com/EdisonACDC/family-hub/blob/main/README.it.md#turni-da-foto-ai"
CAMERA = ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]
HEIC = b"\x00\x00\x00\x18ftypheic" + b"no browser here can read this" * 20


def _photo(width: int = 640, height: int = 480, blue: int = 255, turned: bool = False) -> bytes:
    """A picture, red on the left and blue on the right. turned: held upright, as a phone says it
    (EXIF: turn it a quarter clockwise), with the place where it was taken."""
    image = Image.new("RGB", (width, height), (255, 0, 0))
    image.paste((0, 0, blue), (width // 2, 0, width, height))
    exif = Image.Exif()
    if turned:
        exif[0x0112] = 6
        exif.get_ifd(0x8825).update({1: "N", 2: (41.0, 53.0, 24.0), 3: "E", 4: (12.0, 29.0, 32.0)})
    out = io.BytesIO()
    image.save(out, "JPEG", quality=95, exif=exif)
    return out.getvalue()


JPEG = _photo()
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


async def _no_ai(page: Any) -> None:
    warn = page.locator("#photo-noai")
    await warn.wait_for()
    assert "Chi gestisce Family Hub deve ancora scegliere l'AI" in await warn.inner_text()
    link = warn.locator("a", has_text="Come si fa")
    assert await link.get_attribute("href") == GUIDE
    assert await link.get_attribute("rel") == "noopener noreferrer"


async def _buttons_everywhere(page: Any) -> None:
    """The two buttons, whole and side by side or one above the other, at every width."""
    size = page.viewport_size
    for width in WIDTHS:
        await page.set_viewport_size({"width": width, "height": 900})
        for button in ("#photo-take", "#photo-pick"):
            box = await page.locator(button).bounding_box()
            assert box and box["height"] >= 44, (width, button, box)
            assert box["x"] >= 0 and box["x"] + box["width"] <= width, (width, button, box)
        over = await page.evaluate(
            "() => document.documentElement.scrollWidth - document.documentElement.clientWidth"
        )
        assert over <= 0, (width, over)
    await page.set_viewport_size(size)


async def _deny_camera(page: Any, context: Any) -> None:
    """The person said no. The pretend camera of Chromium says yes to everybody, so the refusal
    of getUserMedia is given here, as browsers give it."""
    origin = await page.evaluate("() => location.origin")
    await context.clear_permissions()
    await context.grant_permissions([], origin=origin)
    await page.evaluate(
        """() => { navigator.mediaDevices.getUserMedia =
             () => Promise.reject(new DOMException('no', 'NotAllowedError')); }"""
    )


async def _on_a_phone(page: Any, context: Any, pictures: list[bytes], idle: Any) -> None:
    """ "Scatta foto" opens the back camera and "Galleria" the pictures; what is sent is upright,
    smaller and without the place."""
    assert await page.get_attribute("#photo-camera", "capture") == "environment"
    assert await page.get_attribute("#photo-camera", "accept") == "image/*"
    assert await page.get_attribute("#photo-file", "capture") is None
    await _buttons_everywhere(page)
    before = len(pictures)
    async with page.expect_file_chooser() as gallery:
        await page.click("#photo-pick")
    assert await (await gallery.value).element.get_attribute("id") == "photo-file"
    async with page.expect_file_chooser() as camera:
        await page.click("#photo-take")
    chooser = await camera.value
    assert await chooser.element.get_attribute("id") == "photo-camera"
    big = _photo(3200, 2400, turned=True)
    assert Image.open(io.BytesIO(big)).getexif()
    await chooser.set_files({"name": "IMG.jpg", "mimeType": "image/jpeg", "buffer": big})
    assert await _wait(lambda: len(pictures) == before + 1)
    await idle()
    sent = Image.open(io.BytesIO(pictures[-1]))
    assert sent.format == "JPEG" and sent.size == (1875, 2500)
    assert not sent.getexif() and b"Exif" not in pictures[-1]
    top, bottom = sent.getpixel((900, 100)), sent.getpixel((900, 2400))
    assert top[0] > 200 > 60 > top[2] and bottom[2] > 200 > 60 > bottom[0]
    # The camera refused: it says so, and how to allow it on this device.
    await _deny_camera(page, context)
    async with page.expect_file_chooser():
        await page.click("#photo-take")
    await page.wait_for_selector("#photo-denied:has-text('Android: Impostazioni')")


async def _on_a_pc(page: Any, context: Any, pictures: list[bytes], idle: Any) -> None:
    """The webcam in a window, a file, a photo dropped or pasted, and a refused camera."""

    async def sent() -> bytes:
        before = len(pictures)
        assert await _wait(lambda: len(pictures) > before)
        await idle()
        return pictures[-1]

    await page.wait_for_selector("#photo-take:visible")
    await _buttons_everywhere(page)
    # The webcam (Chromium's pretend one).
    await page.click("#photo-take")
    await page.wait_for_selector("#webcam-shot:not([disabled])")
    size = page.viewport_size
    for width in WIDTHS:
        await page.set_viewport_size({"width": width, "height": 700})
        for part in ("#webcam-video", "#webcam-shot", "#webcam-cancel"):
            box = await page.locator(part).bounding_box()
            assert box and box["x"] >= 0 and box["x"] + box["width"] <= width, (width, part, box)
            assert box["y"] >= 0 and box["y"] + box["height"] <= 700, (width, part, box)
    await page.set_viewport_size(size)
    track = (
        "() => { window.track = document.querySelector('#webcam-video').srcObject.getTracks()[0]; }"
    )
    await page.evaluate(track)
    waiting = asyncio.ensure_future(sent())
    await asyncio.sleep(0)
    await page.click("#webcam-shot")
    assert Image.open(io.BytesIO(await waiting)).format == "JPEG"
    assert await page.locator("#webcam").count() == 0
    assert await page.evaluate("() => window.track.readyState") == "ended"
    # Escape closes the webcam only, not what is behind it.
    await page.click("#photo-take")
    await page.wait_for_selector("#webcam-shot:not([disabled])")
    await page.keyboard.press("Escape")
    assert await page.locator("#webcam").count() == 0
    assert await page.locator("#photo-pick").is_visible()

    # Dropped on the window, then pasted.
    for kind, blue in (("drop", 200), ("paste", 180)):
        waiting = asyncio.ensure_future(sent())
        await asyncio.sleep(0)
        handled = await page.evaluate(
            """([kind, data]) => {
              const bytes = Uint8Array.from(atob(data), c => c.charCodeAt(0));
              const transfer = new DataTransfer();
              transfer.items.add(new File([bytes], 'turni.jpg', {type: 'image/jpeg'}));
              const options = {bubbles: true, cancelable: true};
              const event = kind === 'drop'
                ? new DragEvent('drop', {...options, dataTransfer: transfer})
                : new ClipboardEvent('paste', {...options, clipboardData: transfer});
              document.body.dispatchEvent(event);
              return event.defaultPrevented;
            }""",
            [kind, base64.b64encode(_photo(blue=blue)).decode()],
        )
        assert handled, kind
        assert abs(Image.open(io.BytesIO(await waiting)).getpixel((600, 200))[2] - blue) < 12

    # A HEIC photo this browser cannot read goes as it is.
    waiting = asyncio.ensure_future(sent())
    await asyncio.sleep(0)
    await page.set_input_files("#photo-file", {"name": "IMG.HEIC", "mimeType": "", "buffer": HEIC})
    assert await waiting == HEIC
    # Something that is not a picture is refused here.
    count = len(pictures)
    await page.set_input_files(
        "#photo-file", {"name": "x.jpg", "mimeType": "image/jpeg", "buffer": b"not a picture"}
    )
    await page.wait_for_selector("text=Questo file non è una foto.")
    assert len(pictures) == count

    # The camera refused: the window says so, and how to allow it on this device.
    await _deny_camera(page, context)
    await page.click("#photo-take")
    await page.wait_for_selector("#webcam-note:has-text('PC e Mac')")
    assert "La fotocamera è bloccata." in await page.inner_text("#webcam-note")
    await page.click("#webcam-cancel")
    # No camera at all: the button is not there, choosing a file still is.
    await page.evaluate("() => { navigator.mediaDevices.enumerateDevices = async () => []; }")
    assert await page.evaluate("() => FHPhoto.canTake()") is False


@pytest.mark.parametrize("pc", [False, True], ids=["phone", "pc"])
@pytest.mark.parametrize("mode", ["simple", "full"])
async def test_shifts_from_a_photo(
    hass: HomeAssistant,
    hass_client_no_auth: Any,
    hass_ws_client: Any,
    socket_enabled: Any,
    mode: str,
    pc: bool,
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
    pictures: list[bytes] = []

    async def generate(call: ServiceCall) -> dict[str, Any]:
        seen.append(len(call.data["attachments"]))
        folder, name = call.data["attachments"][0]["media_content_id"].split("/")[-2:]
        pictures.append(Path(hass.config.media_dirs[folder], name).read_bytes())  # noqa: ASYNC240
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
            browser = await p.chromium.launch(headless=True, args=CAMERA if pc else [])
        except Exception as err:  # noqa: BLE001
            pytest.skip(f"Chromium for Playwright is not installed: {err}")
        try:
            context = await browser.new_context(
                viewport={"width": 1280, "height": 800} if pc else PHONE,
                user_agent=None if pc else ANDROID,
                is_mobile=not pc,
                has_touch=not pc,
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

            await context.grant_permissions(["camera"], origin=base.split("/api/")[0])
            if mode == "full" and not pc:
                await _panel(page, hass, seen, idle)
            if pc or mode == "full":
                await page.reload()
                if mode == "full":
                    await page.click("#menu-btn")
                    await page.click("#menu-shifts")
                    await page.click("#tab-photo")
                else:
                    await page.click("#photo-button")
                await page.wait_for_selector("#photo-name")
                await (_on_a_pc if pc else _on_a_phone)(page, context, pictures, idle)
                if mode == "full" and not pc:
                    await _entry(hass).runtime_data.shift_photo.async_save_entity("")
                    await page.click("#tab-models")
                    await page.click("#tab-photo")
                    await _no_ai(page)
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

            # ----- 6. no AI chosen: it says so, with the guide in the language of the page -----
            await _entry(hass).runtime_data.shift_photo.async_save_entity("")
            await page.click("#photo-button")
            await _no_ai(page)
            await page.set_input_files(
                "#photo-file",
                {"name": "x.jpg", "mimeType": "image/jpeg", "buffer": _photo(blue=90)},
            )
            await page.wait_for_selector("#toast:has-text('deve ancora scegliere')")
            await _entry(hass).runtime_data.shift_photo.async_save_entity("ai_task.fake")
            await hass.async_block_till_done()

            # ----- 7. layout, 320 to 1920 px -----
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
            await page.click("#board-photo")
            await page.wait_for_selector("#photo-name")
            for width in WIDTHS:
                await page.set_viewport_size({"width": width, "height": 900})
                box = await page.evaluate(
                    "() => { const r = document.querySelector('#sheet .sheet').getBoundingClientRect();"  # noqa: E501
                    " return [r.left, r.right, window.innerWidth]; }"
                )
                assert box[0] >= -1 and box[1] <= box[2] + 1, (width, box)
            await page.set_viewport_size(PHONE)

            # ----- 8. "Scatta foto" and "Galleria" on the phone -----
            await _on_a_phone(page, context, pictures, idle)
            assert problems == []
        finally:
            await browser.close()
