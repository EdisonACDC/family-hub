"""0.14.1b1: every drop-down list can be read when it is open ("Si ripete" and "Fine" of the event
window were black on black). For each list of the panel the text has at least 4.5:1 contrast with
what is behind it, with Family Hub's light and dark theme on a light and on a dark system, in Edge,
Chrome and Chromium. Every name is invented."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Browser, Page, expect, sync_playwright

from tests.e2e.conftest import Stack, tablet_as
from tests.e2e.test_layout_071_e2e import _menu, _open, _screens
from tests.helpers import ADULT_USER

LISTS_JS = (Path(__file__).parents[3] / "tests/select_contrast.js").read_text("utf-8")
# Where a list can be: also the windows that need a photo, a bill or a calendar to show theirs.
PLACES = """() => {
  const event = document.querySelector('#event-form');
  const made = ['', 'dialog', 'dialog expenses', 'month-head', 'photo-question', 'repeat-fieldset'];
  const homes = made.map(name => {
    const box = document.createElement('div'); box.className = name;
    document.body.append(box); return box;
  });
  homes.push(event, event.querySelector('.repeat-fieldset'), ...['#shifts-photo', '#wizard-body']
    .map(s => document.querySelector(s)));
  homes.forEach((home, n) => {
    home.insertAdjacentHTML('beforeend', `<select id="made-${n}"><option>Uno</option>
      <optgroup label="Gruppo"><option>Due</option></optgroup></select>`);
  });
  return homes.length;
}"""


@pytest.fixture(scope="module", params=["msedge", "chrome", "chromium"])
def each_browser(request: pytest.FixtureRequest) -> Iterator[Browser]:
    with sync_playwright() as p:
        try:
            channel = None if request.param == "chromium" else request.param
            browser = p.chromium.launch(channel=channel, headless=True)
        except Exception as err:  # not on this computer
            pytest.skip(f"{request.param} is not installed: {str(err)[:80]}")
        yield browser
        browser.close()


def _check(page: Page, what: str, problems: list[str]) -> None:
    seen = 0
    for system in ("light", "dark"):
        page.emulate_media(color_scheme=system)  # type: ignore[arg-type]
        for theme in ("light", "dark"):
            seen, wrong = page.evaluate(LISTS_JS, theme)
            problems += [f"{what}, {theme} on a {system} system: {item}" for item in wrong]
    if not seen:
        problems.append(f"{what}: no list was found")


def test_every_list_of_the_panel(stack_full: Stack, each_browser: Browser) -> None:
    problems: list[str] = []
    screens = dict(_screens(stack_full))
    names = ["nuovo-in-alto", "turni-modelli", "turni-calendario", "calendari-esterni"]
    names += [f"wizard-passo-{n}" for n in (1, 2, 5, 6)]
    with tablet_as(each_browser, ADULT_USER) as page:
        page.set_default_timeout(8000)
        for name in names:
            _open(page, stack_full)
            screens[name](page)
            _check(page, name, problems)
        _open(page, stack_full)
        _menu(page, "#menu-share")
        expect(page.locator("#share-new [data-field='expenses']")).to_be_attached()
        _check(page, "condivisione", problems)
        _open(page, stack_full)
        _menu(page, "#menu-settings")
        expect(page.locator("#expenses-body .switch-row").first).to_be_visible()
        page.evaluate(PLACES)
        _check(page, "ovunque", problems)
    assert not problems, "\n".join(problems)


def test_every_list_of_the_expenses(each_browser: Browser) -> None:
    problems: list[str] = []
    stack = Stack(calendars=True)
    stack.start()
    try:
        assert stack.fake.expenses is not None

        def run(op: str, **data: Any) -> Any:
            return stack.run(stack.fake.expenses.run(op, data))  # type: ignore[union-attr]

        run("settings", enabled=True, address="Via Esempio 1\n39100 Bolzano")
        contract = {
            "end": (date.today() + timedelta(days=40)).isoformat(),
            "renews": True,
            "renew_every": {"n": 1, "unit": "years"},
            "notice": {"n": 30, "unit": "days"},
        }
        item = run("item_save", name="Palestra Finta", amount=30, contract=contract)["item"]["id"]
        with tablet_as(each_browser, ADULT_USER) as page:
            page.set_default_timeout(8000)
            _open(page, stack)

            def at(what: str) -> Callable[[], None]:
                return lambda: page.evaluate(
                    "([id, what]) => window.FHExpenses.openAt(id, what)", [item, what]
                )

            def new() -> None:
                page.evaluate("() => { window.FHExpenses.open(); }")
                page.get_by_role("button", name="+ Nuova voce").click()

            def settings() -> None:
                page.evaluate("() => { window.FHExpenses.settings(); }")

            pages = [
                ("voce", at(""), ".exp-facts"),
                ("disdetta", at("letter"), "#exp-variant"),
                ("nuova voce", new, "#exp-name"),
                ("impostazioni", settings, ".exp-category"),
            ]
            for what, go, ready in pages:
                go()
                expect(page.locator(ready).first).to_be_visible()
                _check(page, what, problems)
    finally:
        stack.stop()
    assert not problems, "\n".join(problems)


def test_an_open_list_looks_like_its_window_and_closes_alone(
    stack_full: Stack, each_browser: Browser
) -> None:
    """The list has the window's colour and round corners; Escape and a tap outside close the list
    and not the window, and a choice is taken."""
    with tablet_as(each_browser, ADULT_USER) as page:
        page.set_default_timeout(8000)
        _open(page, stack_full)
        if not page.evaluate("CSS.supports('appearance: base-select')"):
            pytest.skip("this browser draws the list by itself")
        dict(_screens(stack_full))["nuovo-in-alto"](page)
        kind = page.locator("#repeat-kind")
        opened = page.locator("select:open")
        window = page.locator("#event-overlay")
        for theme, colour in (("light", "rgb(92, 76, 62)"), ("dark", "rgb(17, 26, 46)")):
            page.evaluate("t => document.documentElement.setAttribute('data-theme', t)", theme)
            kind.click()
            expect(opened).to_have_count(1)
            look = page.evaluate(
                "() => { const s = getComputedStyle(document.querySelector('#repeat-kind'),"
                " '::picker(select)'); return [s.backgroundColor, s.borderTopLeftRadius]; }"
            )
            assert look == [colour, "18px"], theme
            page.keyboard.press("Escape")
            expect(opened).to_have_count(0)
            expect(window).to_be_visible()
        kind.click()
        expect(opened).to_have_count(1)
        page.mouse.click(4, 4)  # the veil, outside the window
        expect(opened).to_have_count(0)
        expect(window).to_be_visible()
        kind.click()
        kind.locator("option[value='weekly']").click()
        expect(opened).to_have_count(0)
        expect(kind).to_have_value("weekly")
        expect(page.locator(".repeat-day").first).to_be_visible()
        # With no list open, Escape closes the window as before.
        page.keyboard.press("Escape")
        expect(window).to_be_hidden()


def test_the_two_style_sheets_say_the_same() -> None:
    root = Path(__file__).parents[3]
    for sheet in ("addon/app/static/app.css", "custom_components/family_hub/guest_www/panel.css"):
        text = (root / sheet).read_text("utf-8")
        assert not re.search(r"repeat-fieldset select option[^{}]*\{[^}]*#111827", text), sheet
        assert "#event-form select option" in text, sheet
