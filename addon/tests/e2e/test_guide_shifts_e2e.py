"""Step 7 of the setup guide, "Turni e foto turni": shifts and the name in the table saved with the
family (also for a person just added), the AI's steps opened by themselves when there is none, and
nothing lost going to Home Assistant and back."""

from __future__ import annotations

import copy
import re
import time
from collections.abc import Callable, Iterator

import pytest
from playwright.sync_api import Page, expect

from tests.e2e.conftest import Stack
from tests.fake_ha import FakeHA


@pytest.fixture
def fake(stack_full: Stack) -> Iterator[FakeHA]:
    fake = stack_full.fake
    config, states = copy.deepcopy(fake.config), copy.deepcopy(fake.states)
    ai = (fake.photo_entities, fake.photo_entity)
    yield fake
    fake.config, fake.states = config, states
    fake.photo_entities, fake.photo_entity = ai
    fake.photo_persons = {}


def _step(page: Page, stack: Stack, count: int, new_person: str = "") -> None:
    page.goto(f"{stack.url}/?lang=it")
    expect(page.locator("body[data-ready='1']")).to_be_attached(timeout=5000)
    page.locator("#menu-btn").click()
    page.locator("#menu-wizard").click()
    expect(page.locator("#wizard-overlay")).to_be_visible()
    for step in range(1, count):
        if step == 2 and new_person:
            page.locator("#wizard-body").get_by_role("button", name="Aggiungi").click()
            page.get_by_label("Nome", exact=True).last.fill(new_person)
        page.locator("#wizard-next").click()
    expect(page.locator("#wizard-progress")).to_have_text(re.compile(rf"^\D+{count} \D+ 7$"))


def _until(page: Page, check: Callable[[], object]) -> None:
    deadline = time.monotonic() + 10
    while not check() and time.monotonic() < deadline:
        page.wait_for_timeout(100)
    assert check()


def test_a_new_person_gets_shifts_and_the_name_in_the_table(
    stack_full: Stack, fake: FakeHA, tablet: Page
) -> None:
    _step(tablet, stack_full, 7, "Marco Prova")
    tablet.locator("#turns-who").select_option(label="Marco Prova")
    tablet.get_by_role("button", name="Aggiungi mattina, pomeriggio e notte").click()
    tablet.locator("#turns-how button", has_text="Sì, leggi i turni da una foto").click()
    tablet.locator("#turns-name").fill("M. Prova")
    expect(tablet.locator("#ai-overlay")).to_be_hidden()  # there is an AI already
    tablet.locator("#wizard-next").click()
    expect(tablet.locator("#wizard-overlay")).to_be_hidden(timeout=5000)
    (marco,) = [p for p in fake.config["persons"] if p["name"] == "Marco Prova"]
    _until(tablet, lambda: fake.photo_persons.get(marco["id"], {}).get("name") == "M. Prova")
    shifts = fake.config["shifts"][marco["id"]]
    assert [(s["name"], s["start"], s["end"]) for s in shifts] == [
        ("Mattina", "06:00", "14:00"),
        ("Pomeriggio", "14:00", "22:00"),
        ("Notte", "22:00", "06:00"),
    ]
    ids = {c["id"] for c in fake.config["categories"]}
    assert all(s["category"] in ids for s in shifts)


def test_by_hand_or_nobody_touches_no_photo_setting(
    stack_full: Stack, fake: FakeHA, tablet: Page
) -> None:
    _step(tablet, stack_full, 7)
    tablet.locator("#wizard-next").click()
    expect(tablet.locator("#wizard-overlay")).to_be_hidden(timeout=5000)
    tablet.wait_for_timeout(500)
    assert not any(fake.config["shifts"].values()) and fake.photo_persons == {}
    _step(tablet, stack_full, 7)
    tablet.locator("#turns-who").select_option(label="Mamma")
    tablet.get_by_role("button", name="Aggiungi mattina, pomeriggio e notte").click()
    tablet.locator("#turns-how button", has_text="No, li inserisco a mano").click()
    tablet.locator("#wizard-next").click()
    _until(tablet, lambda: len(fake.config["shifts"].get("mamma", [])) == 3)
    assert fake.photo_persons == {}


def test_without_an_ai_its_steps_open_and_nothing_is_lost(
    stack_full: Stack, fake: FakeHA, tablet: Page
) -> None:
    fake.photo_entities, fake.photo_entity = [], ""
    _step(tablet, stack_full, 7, "Marco Prova")
    tablet.locator("#turns-who").select_option(label="Marco Prova")
    tablet.get_by_role("button", name="Aggiungi mattina, pomeriggio e notte").click()
    tablet.locator("#turns-how button", has_text="Sì, leggi i turni da una foto").click()
    expect(tablet.locator("#ai-overlay")).to_be_visible()
    tablet.wait_for_timeout(300)
    # To Home Assistant and back: the guide is where it was, with what was not saved.
    tablet.route("**/config/integrations/**", lambda r: r.fulfill(body="Home Assistant"))
    tablet.locator("#ai-add").click()
    tablet.wait_for_url(lambda url: "dashboard/add" in url)
    fake.photo_entities = [{"entity_id": "ai_task.new", "name": "Nuova AI"}]
    tablet.goto(f"{stack_full.url}/")
    expect(tablet.locator("#ai-overlay")).to_be_visible()
    tablet.locator("#ai-check").click()
    expect(tablet.locator("#ai-found")).to_have_text("Trovata e selezionata: Nuova AI ✓")
    tablet.locator("#ai-close").click()
    who = tablet.locator("#turns-who")
    expect(who.locator("option:checked")).to_have_text("Marco Prova")
    expect(tablet.locator("#turns-models").get_by_label("Nome", exact=True)).to_have_count(3)
    tablet.locator("#wizard-next").click()
    expect(tablet.locator("#wizard-overlay")).to_be_hidden(timeout=5000)
    _until(tablet, lambda: any(len(s) == 3 for s in fake.config["shifts"].values()))
