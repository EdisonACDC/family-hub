"""0.13.1: "Manuale e video". The fourteen videos are played step by step (a step that no longer
finds its button fails here), one is really filmed, and the panel and the guests' web app show
"Guarda come si fa" with the right video, subtitles and text to the right person."""

from __future__ import annotations

import ast
import json
import re
import shutil
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Browser, Page, Route, expect

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from tools.tutorials import build, world  # noqa: E402
from tools.tutorials.studio import LANGS, SHAPES, read_vtt  # noqa: E402

SECTIONS = build.sections()
IDS = [s["id"] for s in SECTIONS]
PAGES = "https://edisonacdc.github.io"
VIDEOS = f"{PAGES}/family-hub/tutorials/{build.minor()}/"
STATIC = ROOT / "addon" / "app" / "static"
WIDTHS = [320, 360, 390, 768, 1024, 1366, 1920]
CUE = "WEBVTT\n\n1\n00:00:00.000 --> 00:00:03.000\nProva\n"


def _section(name: str) -> dict[str, Any]:
    return next(s for s in SECTIONS if s["id"] == name)


@pytest.fixture(scope="module")
def rossi(browser: Browser) -> Iterator[tuple[world.RossiHome, Page, Any]]:
    with world.panel(browser) as opened:
        yield opened


@pytest.fixture
def panel(rossi: tuple[world.RossiHome, Page, Any]) -> Iterator[Page]:
    """The panel, read again and wide."""
    home, page, _stack = rossi
    home.config["family"]["language"] = "it"
    page.set_viewport_size({"width": 1280, "height": 720})
    _again(page)
    yield page
    page.context.set_offline(False)


def _again(page: Page) -> None:
    page.reload()
    expect(page.locator("body[data-ready='1']")).to_be_attached(timeout=10000)
    expect(page.locator("#add-btn")).to_be_visible()


def _show(page: Page, name: str) -> None:
    page.evaluate("id => window.FHManual.open(id)", name)
    expect(page.locator("#help-overlay")).to_be_visible()


# ----- the videos -----------------------------------------------------------------------------


@pytest.mark.parametrize("name", IDS)
def test_every_step_of_a_video_finds_its_place(browser: Browser, name: str) -> None:
    section = _section(name)
    film = build.perform(browser, section, None)
    assert build.SHORTEST <= film.now <= build.LONGEST
    assert set(film.subtitles()) == set(LANGS)
    for lang, text in film.subtitles().items():
        cues = read_vtt(text)
        assert [c[2] for c in cues] == [step[lang] for step in section["steps"]]
        assert cues[-1][1] <= film.now


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")
def test_a_video_is_really_made(browser: Browser, tmp_path: Path) -> None:
    folder = tmp_path / build.minor()
    folder.mkdir()
    film = build.perform(browser, _section("lists"), folder, fps=3)
    made = build.index(folder, build.minor())["lists"]
    assert made["title"] == _section("lists")["title"]
    assert made["duration"] == pytest.approx(film.now, abs=0.5)
    info = build.probe(folder / "lists.mp4")["streams"]
    assert len(info) == 1 and info[0]["codec_name"] == "h264"  # a film and no sound
    assert (info[0]["width"], info[0]["height"]) == SHAPES["panel"].size
    assert (folder / "lists.jpg").read_bytes()[:2] == b"\xff\xd8"
    for lang in LANGS:
        assert read_vtt((folder / f"lists.{lang}.vtt").read_text("utf-8"))


def test_the_manual_is_whole_and_names_real_buttons() -> None:
    assert len(IDS) == len(set(IDS)) == 14
    words = (STATIC / "i18n.js").read_text("utf-8") + (world.GUEST_WWW / "app.js").read_text(
        "utf-8"
    )
    quoted = {"it": r"«([^»]+)»", "de": r"„([^“]+)“", "en": r"“([^”]+)”"}
    for section in SECTIONS:
        assert set(section["title"]) == set(LANGS)
        for step in section["steps"]:
            for lang in LANGS:
                assert step[lang].strip()
                for label in re.findall(quoted[lang], step[lang]):
                    assert f'"{label}"' in words, (section["id"], lang, label)


def test_the_app_and_the_readme_carry_the_same_manual() -> None:
    script = (STATIC / "manual-data.js").read_text("utf-8")
    data = json.loads(script[script.index("{") : script.rindex("}") + 1])
    assert data == {"base": VIDEOS, "sections": SECTIONS}
    for name, lang in (("README.md", "en"), ("README.it.md", "it"), ("README.de.md", "de")):
        text = (ROOT / name).read_text("utf-8")
        for section in SECTIONS:
            assert f"({build.SITE}?v={section['id']}&l={lang})" in text, (name, section["id"])


def test_subtitles_that_are_not_valid_are_refused() -> None:
    for wrong in ("", "WEBVTT", CUE.replace("WEBVTT", "VTT"), CUE.replace("03.000", "00.000")):
        with pytest.raises(ValueError):
            read_vtt(wrong)


# ----- the buttons ----------------------------------------------------------------------------


def _help_of(page: Page, title: str) -> str:
    button = page.locator(f"{title} + .help-btn")
    expect(button).to_be_visible()
    expect(button).to_have_text("▶ Guarda come si fa")
    return button.get_attribute("data-help") or ""


def test_every_window_has_the_button(panel: Page) -> None:
    menu = panel.locator("#menu-btn")
    panel.locator("#add-btn").click()
    assert _help_of(panel, "#event-title") == "events"
    assert _help_of(panel, "label:has(#repeat-kind)") == "repeats"
    panel.locator("#event-overlay .help-btn").first.click()
    expect(panel.locator("#help-title")).to_have_text(_section("events")["title"]["it"])
    # Esc closes the manual only; the appointment being written stays.
    panel.keyboard.press("Escape")
    expect(panel.locator("#help-overlay")).to_be_hidden()
    expect(panel.locator("#event-title")).to_be_visible()

    for item, title, section in (
        ("#menu-shifts", "#shifts-title", "shifts"),
        ("#menu-notify", "#notify-title", "reminders"),
        ("#menu-ics", "#ics-title", "external"),
        ("#menu-share", "#share-title", "phone"),
    ):
        _again(panel)
        menu.click()
        panel.locator(item).click()
        assert _help_of(panel, title) == section
        if section == "shifts":
            panel.locator("#tab-photo").click()
            assert _help_of(panel, title) == "shift-photo"
            panel.get_by_role("button", name="Come attivo l'AI in Home Assistant?").click()
            assert _help_of(panel, "#ai-title") == "shift-photo"
        if section == "external":
            panel.locator("#ics-manual-open").click()
            assert _help_of(panel, "#manual-title") == "waste"
    _again(panel)
    panel.locator("#todo-btn").click()
    assert _help_of(panel, "#todos-title") == "lists"
    _again(panel)
    panel.locator("#calendars-btn").click()
    assert _help_of(panel, "#filters .panel-title") == "calendars"
    for overlay, title, section in (
        ("pickups", "#pickups-title", "waste"),
        ("approvals", "#approvals-title", "phone"),
    ):
        panel.evaluate(
            "t => { document.querySelector(t).closest('.overlay').hidden = false; }", title
        )
        assert _help_of(panel, title) == section, overlay
        panel.evaluate(
            "t => { document.querySelector(t).closest('.overlay').hidden = true; }", title
        )


def test_each_step_of_the_guide_has_its_video(panel: Page) -> None:
    panel.locator("#menu-btn").click()
    panel.locator("#menu-wizard").click()
    steps = ["setup", "people", "calendars", "reminders", "external", "screen", "shift-photo"]
    for number, section in enumerate(steps, 1):
        expect(panel.locator("#wizard-progress")).to_contain_text(str(number))
        assert _help_of(panel, "#wizard-title") == section
        if number < len(steps):
            panel.locator("#wizard-next").click()


def test_the_menu_lists_every_section(panel: Page) -> None:
    panel.locator("#menu-btn").click()
    item = panel.locator("#menu-help")
    expect(item).to_have_text("Manuale e video")
    item.click()
    rows = panel.locator("#help-body [data-section]")
    assert rows.evaluate_all("l => l.map(e => e.dataset.section)") == IDS
    # The list asks nothing of the internet.
    expect(panel.locator("#help-overlay video, #help-overlay img")).to_have_count(0)
    rows.nth(8).click()
    expect(panel.locator("#help-title")).to_have_text(_section(IDS[8])["title"]["it"])
    panel.get_by_role("button", name="Tutti i video").click()
    expect(rows).to_have_count(14)


# ----- the video in the page --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("family", "home_language", "used"),
    [("it", "en", "it"), ("de", "it", "de"), ("en", "it", "en"),
     ("auto", "de", "de"), ("auto", "it", "it"), ("auto", "fr", "en")],
)  # fmt: skip
def test_the_subtitles_are_in_the_language_of_family_hub(
    rossi: tuple[world.RossiHome, Page, Any], family: str, home_language: str, used: str
) -> None:
    home, page, stack = rossi
    home.config["family"]["language"] = family
    home.ha_language = home_language
    try:
        page.goto(stack.url)
        expect(page.locator("body[data-ready='1']")).to_be_attached(timeout=10000)
        expect(page.locator("#menu-help")).to_have_text(
            {"it": "Manuale e video", "de": "Handbuch und Videos", "en": "Manual and videos"}[used]
        )
        _show(page, "lists")
        track = page.locator("#help-overlay track")
        expect(track).to_have_count(1)
        assert track.get_attribute("srclang") == used
        assert track.get_attribute("src") == f"{VIDEOS}lists.{used}.vtt"
        expect(page.locator(".help-steps li").first).to_have_text(
            _section("lists")["steps"][0][used]
        )
    finally:
        home.config["family"]["language"], home.ha_language = "it", "it"
        page.goto(f"{stack.url}/?lang=it")


def test_a_language_without_subtitles_gets_english(panel: Page) -> None:
    panel.evaluate("window.FHManual.init({ lang: () => 'pt' })")
    _show(panel, "lists")
    assert (panel.locator("#help-overlay track").get_attribute("src") or "").endswith(".en.vtt")
    expect(panel.locator("#help-title")).to_have_text(_section("lists")["title"]["en"])


def test_the_video_waits_for_play_and_comes_only_from_pages(panel: Page) -> None:
    asked: list[str] = []
    refused: list[str] = []

    def answer(route: Route) -> None:
        url = route.request.url
        asked.append(url)
        kind = "text/vtt" if url.endswith(".vtt") else "image/jpeg"
        body = CUE if url.endswith(".vtt") else ""
        headers = {"Access-Control-Allow-Origin": "*"}
        if url.endswith(".mp4"):
            route.fulfill(status=404, headers=headers)
        else:
            route.fulfill(body=body, content_type=kind, headers=headers)

    context = panel.context
    context.route(f"{PAGES}/**", answer)
    panel.on("console", lambda m: refused.append(m.text) if "Content Security" in m.text else None)
    try:
        _show(panel, "lists")
        film = panel.locator("#help-overlay video")
        for name in ("controls", "playsinline"):
            assert film.get_attribute(name) is not None
        assert film.get_attribute("preload") == "none"
        assert film.get_attribute("autoplay") is None
        panel.wait_for_timeout(500)
        assert not [u for u in asked if u.endswith(".mp4")], "the video loads before play"
        film.evaluate("e => { e.play().catch(() => {}); }")
        # It cannot be opened: said, with the steps still there and a button to try again.
        expect(panel.locator(".help-offline")).to_contain_text("Il video non si apre")
        expect(panel.locator(".help-steps li")).to_have_count(len(_section("lists")["steps"]))
        assert f"{VIDEOS}lists.mp4" in asked
        assert all(u.startswith(VIDEOS) for u in asked) and not refused
        panel.get_by_role("button", name="Riprova").click()
        expect(film).to_have_count(1)
        # A picture or a film from anywhere else is refused by the page itself.
        blocked = panel.evaluate(
            """() => new Promise((done) => {
              const seen = [];
              document.addEventListener('securitypolicyviolation', (e) => {
                seen.push(e.effectiveDirective); if (seen.length === 2) done(seen.sort()); });
              new Image().src = 'https://example.org/a.png';
              const v = document.createElement('video');
              v.src = 'https://example.org/a.mp4'; v.load();
              setTimeout(() => done(seen), 3000);
            })"""
        )
        assert blocked == ["img-src", "media-src"]
    finally:
        context.unroute(f"{PAGES}/**")


def test_without_internet_the_text_stays(panel: Page) -> None:
    _show(panel, "events")
    panel.context.set_offline(True)
    expect(panel.locator(".help-offline")).to_have_text("Serve internet per il video")
    expect(panel.locator("#help-overlay video")).to_have_count(0)
    expect(panel.locator(".help-steps li")).to_have_count(len(_section("events")["steps"]))
    panel.context.set_offline(False)
    expect(panel.locator("#help-overlay video")).to_have_count(1)


@pytest.mark.parametrize("width", WIDTHS)
def test_the_manual_fits_every_width(panel: Page, width: int) -> None:
    panel.set_viewport_size({"width": width, "height": 720})
    for name in ("shift-photo", "phone", ""):
        if name:
            _show(panel, name)
        else:
            panel.evaluate("window.FHManual.list()")
        sizes = panel.evaluate(
            """() => { const b = document.querySelector('.help-box');
              const inner = document.getElementById('help-body');
              const r = b.getBoundingClientRect(), v = document.querySelector('#help-video');
              const close = document.getElementById('help-close').getBoundingClientRect();
              return { left: r.left, right: r.right, bottom: close.bottom, high: close.height,
                sideways: inner.scrollWidth - inner.clientWidth,
                film: v ? v.getBoundingClientRect().width : 200,
                page: document.documentElement.scrollWidth }; }"""
        )
        assert sizes["left"] >= 0 and sizes["right"] <= width, (name, sizes)
        assert sizes["bottom"] <= 720 and sizes["high"] >= 40, (name, sizes)
        assert sizes["sideways"] <= 0 and sizes["page"] <= width, (name, sizes)
        assert sizes["film"] >= 180, (name, sizes)
    panel.keyboard.press("Escape")
    # The titles with their button too.
    panel.evaluate("document.getElementById('event-title').closest('.overlay').hidden = false")
    row = panel.locator(".help-row:has(#event-title)").bounding_box()
    assert row and row["x"] >= 0 and row["x"] + row["width"] <= width


@pytest.mark.parametrize("width", [1280, 1300, 1366, 1440, 1920])
def test_the_weather_never_covers_the_period(panel: Page, width: int) -> None:
    panel.set_viewport_size({"width": width, "height": 720})
    period = panel.locator("#period-title")
    period.evaluate("e => { e.textContent = '30 Dic – 5 Gen 2027'; }")
    box, weather = period.bounding_box(), panel.locator("#weather-now").bounding_box()
    assert box and weather and box["x"] + box["width"] <= weather["x"]


def test_the_main_button_is_readable_without_transparency(panel: Page) -> None:
    panel.evaluate("document.body.classList.add('reduce-transparency')")
    panel.locator("#add-btn").click()
    colour = panel.locator("#event-overlay .btn-primary").first.evaluate(
        "e => getComputedStyle(e).backgroundColor"
    )
    assert colour == "rgb(241, 245, 249)"


# ----- who sees what ----------------------------------------------------------------------------


def test_a_child_sees_only_what_a_child_can_use(browser: Browser) -> None:
    with world.panel(browser) as (_home, page, _stack):
        page.context.set_extra_http_headers({"X-Remote-User-Id": "u-sofia"})
        page.context.clear_cookies()
        _again(page)
        listed = page.evaluate("window.FHManual.sections()")
        assert listed == [s["id"] for s in SECTIONS if s["child"]]
        assert not {"setup", "people", "calendars", "phone", "external"} & set(listed)
        # A section for adults does not open, and their steps are not in the text.
        page.evaluate("window.FHManual.open('phone')")
        expect(page.locator("#help-overlay")).to_have_count(0)
        for section in SECTIONS:
            if section["child"]:
                _show(page, section["id"])
                expect(page.locator(".help-steps li")).to_have_count(
                    len([s for s in section["steps"] if not s.get("adult")])
                )


def _guest_policy() -> str:
    """The guests' real Content-Security-Policy, read from guest_http.py."""
    source = (ROOT / "custom_components/family_hub/guest_http.py").read_text("utf-8")
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "CSP":
            return str(ast.literal_eval(node.value))
    raise AssertionError("no CSP")


def test_the_guests_policy_opens_only_to_the_videos() -> None:
    rules = dict(r.strip().split(" ", 1) for r in _guest_policy().split(";"))
    assert rules["media-src"] == PAGES
    assert rules["img-src"] == f"'self' data: {PAGES}"
    others = [v for k, v in rules.items() if k not in ("media-src", "img-src")]
    assert not [v for v in others if "http" in v]


def test_an_invited_phone_sees_only_its_own_functions(browser: Browser) -> None:
    rosa = world.Phone(browser, active=True)
    try:
        rosa.open()
        page = rosa.page
        page.locator("#screen-main .event").first.wait_for(timeout=8000)
        assert page.evaluate("window.FHManual.sections()") == [
            "events", "repeats", "phone", "offline",
        ]  # fmt: skip
        page.locator("#add-button").click()
        button = page.locator("#sheet-title + .help-btn")
        expect(button).to_have_text("▶ Guarda come si fa")
        button.click()
        expect(page.locator("#help-title")).to_be_focused()
        expect(page.locator("#help-title")).to_be_in_viewport()
        page.keyboard.press("Escape")
        expect(page.locator("#help-overlay")).to_be_hidden()
        expect(page.locator("#sheet")).to_be_visible()
        page.keyboard.press("Escape")
        page.locator("#help-all").click()
        expect(page.locator("#help-body [data-section]")).to_have_count(4)
        page.locator("[data-section=phone]").click()
        shown = page.locator(".help-steps").inner_text()
        for step in _section("phone")["steps"]:
            assert (step["it"] in shown) is not bool(step.get("adult"))
        rosa.set_offline(True)
        expect(page.locator(".help-offline")).to_have_text("Serve internet per il video")
        for width in (320, 390, 1024):
            page.set_viewport_size({"width": width, "height": 720})
            assert page.evaluate("document.documentElement.scrollWidth") <= width
            assert page.locator(".help-box").evaluate("e => e.scrollWidth - e.clientWidth") <= 0
    finally:
        rosa.close()
