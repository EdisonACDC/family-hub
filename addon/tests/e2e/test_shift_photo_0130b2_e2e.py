"""0.13.0b2: "Foto turni" in the panel. "Scatta foto" and "Galleria" on a wall tablet and on a PC
(webcam, drop, paste, refused camera), the photo made smaller for the panel's connection, and what
the list says while the AI is busy or when it cannot be used."""

from __future__ import annotations

import base64
import io
import os
import time
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Browser, Page, expect

from tests.e2e.conftest import TABLET, Stack
from tests.helpers import ADULT_USER

Image = pytest.importorskip("PIL.Image")

WIDTHS = [320, 360, 390, 768, 1024, 1366, 1920]
ANDROID = (
    "Mozilla/5.0 (Linux; Android 14; Tablet) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/140.0.0.0 Safari/537.36"
)


@pytest.fixture(scope="module")
def camera_browser(browser: Browser) -> Iterator[Browser]:
    """Another browser, with the pretend camera (the first one stays as the other tests want)."""
    channel = os.environ.get("FH_E2E_CHANNEL", "msedge")
    args = ["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]
    other = browser.browser_type.launch(
        channel=None if channel == "chromium" else channel, headless=True, args=args
    )
    yield other
    other.close()


def _photo(width: int, height: int, noise: bool = False) -> bytes:
    if noise:  # the worst to compress: over the 4 MB of the connection if sent as it is
        image = Image.frombytes("RGB", (width, height), os.urandom(width * height * 3))
    else:
        image = Image.new("RGB", (width, height), (200, 30, 30))
    exif = Image.Exif()
    exif[0x0112] = 6
    out = io.BytesIO()
    image.save(out, "JPEG", quality=90, exif=exif)
    return out.getvalue()


def _open(page: Page, stack: Stack, lang: str = "it") -> None:
    page.goto(f"{stack.url}/?lang={lang}")
    expect(page.locator("body[data-ready='1']")).to_be_attached(timeout=5000)
    page.locator("#menu-btn").click()
    page.locator("#menu-shifts").click()
    page.locator("#tab-photo").click()
    expect(page.locator("#photo-pick")).to_be_visible()


def _imports(stack: Stack) -> list[dict[str, Any]]:
    return [c for c in stack.fake.photo_calls if c.get("op") == "import"]


def _sent(page: Page, stack: Stack, count: int) -> Any:
    deadline = time.monotonic() + 20
    while len(_imports(stack)) < count and time.monotonic() < deadline:
        page.wait_for_timeout(100)
    calls = _imports(stack)
    assert len(calls) == count
    return Image.open(io.BytesIO(base64.b64decode(calls[-1]["image"])))


def _whole(page: Page) -> None:
    size = page.viewport_size
    for width in WIDTHS:
        page.set_viewport_size({"width": width, "height": 900})
        for button in ("#photo-take", "#photo-pick"):
            box = page.locator(button).bounding_box()
            assert box and box["height"] >= 44, (width, button, box)
            assert box["x"] >= 0 and box["x"] + box["width"] <= width, (width, button, box)
    assert size
    page.set_viewport_size(size)


def test_the_wall_tablet_opens_its_camera_or_its_gallery(
    stack_full: Stack, browser: Browser
) -> None:
    context = browser.new_context(viewport=TABLET, has_touch=True, user_agent=ANDROID)
    context.set_extra_http_headers({"X-Remote-User-Id": ADULT_USER})
    page = context.new_page()
    try:
        _open(page, stack_full)
        assert page.get_attribute("#photo-camera", "capture") == "environment"
        assert page.get_attribute("#photo-file", "capture") is None
        _whole(page)
        with page.expect_file_chooser() as gallery:
            page.locator("#photo-pick").click()
        assert gallery.value.element.get_attribute("id") == "photo-file"
        with page.expect_file_chooser() as camera:
            page.locator("#photo-take").click()
        assert camera.value.element.get_attribute("id") == "photo-camera"
        before = len(_imports(stack_full))
        camera.value.set_files(
            {"name": "a.jpg", "mimeType": "image/jpeg", "buffer": _photo(3200, 2400, noise=True)}
        )
        sent = _sent(page, stack_full, before + 1)
        assert len(_imports(stack_full)[-1]["image"]) < 3_700_000
        assert sent.format == "JPEG" and not sent.getexif()
        assert sent.height > sent.width and sent.height <= 2500  # upright, as it was taken
    finally:
        context.close()


def test_a_pc_uses_the_webcam_drops_and_pastes(stack_full: Stack, camera_browser: Browser) -> None:
    context = camera_browser.new_context(viewport={"width": 1280, "height": 800})
    context.set_extra_http_headers({"X-Remote-User-Id": ADULT_USER})
    page = context.new_page()
    try:
        _open(page, stack_full)
        expect(page.locator("#photo-take")).to_be_visible()
        _whole(page)
        count = len(_imports(stack_full))
        page.locator("#photo-take").click()
        page.locator("#webcam-shot:not([disabled])").click()
        assert _sent(page, stack_full, count + 1).format == "JPEG"
        expect(page.locator("#webcam")).to_have_count(0)
        for n, kind in enumerate(("drop", "paste")):
            page.evaluate(
                """([kind, data]) => {
                  const bytes = Uint8Array.from(atob(data), c => c.charCodeAt(0));
                  const transfer = new DataTransfer();
                  transfer.items.add(new File([bytes], 'a.jpg', {type: 'image/jpeg'}));
                  const options = {bubbles: true, cancelable: true};
                  document.body.dispatchEvent(kind === 'drop'
                    ? new DragEvent('drop', {...options, dataTransfer: transfer})
                    : new ClipboardEvent('paste', {...options, clipboardData: transfer}));
                }""",
                [kind, base64.b64encode(_photo(400, 300)).decode()],
            )
            assert _sent(page, stack_full, count + 2 + n).size == (300, 400)
        page.evaluate(
            """() => { navigator.mediaDevices.getUserMedia =
                 () => Promise.reject(new DOMException('no', 'NotAllowedError')); }"""
        )
        page.locator("#photo-take").click()
        expect(page.locator("#webcam-note")).to_contain_text("La fotocamera è bloccata. PC e Mac")
        page.keyboard.press("Escape")
        expect(page.locator("#webcam")).to_have_count(0)
        expect(page.locator("#shifts-overlay")).to_be_visible()
        # No camera: no button, a file still can be chosen.
        page.add_init_script("navigator.mediaDevices.enumerateDevices = () => Promise.resolve([]);")
        _open(page, stack_full)
        page.wait_for_timeout(300)
        expect(page.locator("#photo-take")).to_be_hidden()
    finally:
        context.close()


def test_the_list_says_the_ai_is_busy_or_why_it_cannot_read(
    stack_full: Stack, tablet: Page
) -> None:
    now = datetime.now(UTC)
    row = {"source": "app", "at": now.isoformat(), "days": 0, "months": []}
    stack_full.fake.photo_history = [
        {**row, "id": "a", "status": "reading"},
        {
            **row,
            "id": "b",
            "status": "retry",
            "retry_at": (now + timedelta(minutes=4, seconds=50)).isoformat(),
        },
        {**row, "id": "c", "status": "failed", "reason": "model"},
        {**row, "id": "d", "status": "failed"},
    ]
    try:
        _open(tablet, stack_full)
        box = tablet.locator("#shifts-photo")
        expect(box).to_contain_text("In lettura…")
        expect(box).to_contain_text("AI occupata, riprovo tra 5 min")
        expect(box).to_contain_text("il modello AI scelto non è disponibile")
        expect(box).to_contain_text("Non letta: mandala di nuovo")
    finally:
        stack_full.fake.photo_history = []


@pytest.mark.parametrize(
    ("lang", "text", "link", "anchor"),
    [
        ("it", "Nessuna AI disponibile", "Come si fa", "README.it.md#turni-da-foto-ai"),
        ("en", "No AI available", "How to do it", "README.md#shift-photos-ai"),
        ("de", "Keine KI verfügbar", "So geht es", "README.de.md#schichten-vom-foto-ki"),
    ],
)
def test_without_an_ai_the_guide_is_one_tap_away(
    stack_full: Stack, tablet: Page, lang: str, text: str, link: str, anchor: str
) -> None:
    fake = stack_full.fake
    kept, fake.photo_entities = fake.photo_entities, []
    spoken = fake.config.get("family", {})
    fake.config["family"] = {**spoken, "language": lang}  # the panel speaks this
    try:
        _open(tablet, stack_full, lang)
        warn = tablet.locator("#photo-noai")
        expect(warn).to_contain_text(text)
        expect(warn.locator("a")).to_have_text(link)
        expect(warn.locator("a")).to_have_attribute(
            "href", f"https://github.com/EdisonACDC/family-hub/blob/main/{anchor}"
        )
        # The place it points to is in that README.
        name, place = anchor.split("#")
        readme = (Path(__file__).resolve().parents[3] / name).read_text("utf-8")
        assert readme.count(f'<a id="{place}"></a>') == 1
    finally:
        fake.photo_entities = kept
        fake.config["family"] = spoken


@pytest.mark.parametrize(
    ("lang", "standard", "off"),
    [
        ("it", "Predefinita di Home Assistant (Casa $& AI)", "Nessuna: non leggere le foto"),
        ("en", "Home Assistant's default (Casa $& AI)", "None: do not read the photos"),
        ("de", "Standard von Home Assistant (Casa $& AI)", "Keine: Fotos nicht lesen"),
    ],
)
def test_the_panel_names_the_default_ai_and_can_switch_it_off(
    stack_full: Stack, tablet: Page, lang: str, standard: str, off: str
) -> None:
    fake = stack_full.fake
    spoken = fake.config.get("family", {})
    fake.config["family"] = {**spoken, "language": lang}
    fake.photo_entity = ""
    fake.photo_default = {"entity_id": "ai_task.x", "name": "Casa $& AI"}
    try:
        _open(tablet, stack_full, lang)
        choice = tablet.locator("#photo-entity")
        expect(choice).to_have_value("")
        expect(choice.locator("option")).to_have_text([standard, "X", off])
        before = len(fake.photo_calls)
        choice.select_option("off")
        deadline = time.monotonic() + 5
        while len(fake.photo_calls) == before and time.monotonic() < deadline:
            tablet.wait_for_timeout(50)
        saved = [c for c in fake.photo_calls[before:] if c.get("op") == "save"]
        assert saved and saved[0]["entity"] == "off"
        # Without a default there is nothing to switch off.
        fake.photo_entity, fake.photo_default = "", None
        _open(tablet, stack_full, lang)
        expect(tablet.locator("#photo-entity option")).to_have_text(["—", "X"])
    finally:
        fake.photo_entity, fake.photo_default = "ai_task.x", None
        fake.config["family"] = spoken
