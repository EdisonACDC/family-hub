""" "Come attivo l'AI in Home Assistant?": the four steps, the new AI selected by itself, the trial
and what it says, the way back from Home Assistant, and every width."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from playwright.sync_api import Page, expect

from tests.e2e.conftest import Stack
from tests.e2e.test_shift_photo_0130b2_e2e import WIDTHS, _open
from tests.fake_ha import FakeHA

ADD = "/config/integrations/dashboard/add?domain=google_generative_ai_conversation"
GEMINI = {"entity_id": "ai_task.new", "name": "Google $& AI"}
OLD = {"entity_id": "ai_task.old", "name": "Old AI"}
OTHER = {"entity_id": "ai_task.other", "name": "Other AI"}


@pytest.fixture
def fake(stack_full: Stack) -> Iterator[FakeHA]:
    fake = stack_full.fake
    spoken = fake.config.get("family", {})
    kept = (fake.photo_entities, fake.photo_entity)
    fake.photo_entities, fake.photo_entity = [], ""
    yield fake
    fake.photo_entities, fake.photo_entity = kept
    fake.photo_default, fake.photo_test = None, []
    fake.config["family"] = spoken


def _guide(page: Page, stack: Stack, lang: str = "it") -> None:
    stack.fake.config["family"] = {**stack.fake.config.get("family", {}), "language": lang}
    _open(page, stack, lang)
    before = len(stack.fake.photo_calls)
    page.locator("#shifts-photo button", has_text="Home Assistant?").click()
    expect(page.locator("#ai-overlay")).to_be_visible()
    for _ in range(100):  # what there was before is known
        if len(stack.fake.photo_calls) > before:
            break
        page.wait_for_timeout(50)
    page.wait_for_timeout(100)


@pytest.mark.parametrize(
    ("lang", "first", "anchor"),
    [
        ("it", "Crea la chiave gratuita di Google", "README.it.md#turni-da-foto-ai"),
        ("en", "Create Google's free key", "README.md#shift-photos-ai"),
        ("de", "Kostenlosen Google-Schlüssel erstellen", "README.de.md#schichten-vom-foto-ki"),
    ],
)
def test_four_steps_each_with_its_button(
    stack_full: Stack, fake: FakeHA, tablet: Page, lang: str, first: str, anchor: str
) -> None:
    _guide(tablet, stack_full, lang)
    steps = tablet.locator("#ai-body li")
    expect(steps).to_have_count(4)
    expect(steps.first).to_contain_text(first)
    key = tablet.locator("#ai-key")
    expect(key).to_have_attribute("href", "https://aistudio.google.com/apikey")
    expect(key).to_have_attribute("target", "_blank")
    add = tablet.locator("#ai-add")
    expect(add).to_have_attribute("href", ADD)
    expect(add).to_have_attribute("target", "_top")
    expect(tablet.locator("#ai-body .photo-guide")).to_have_attribute(
        "href", f"https://github.com/EdisonACDC/family-hub/blob/main/{anchor}"
    )
    for name in ("OpenAI", "Anthropic", "Ollama"):
        expect(tablet.locator("#ai-body")).to_contain_text(name)
    expect(tablet.locator("#ai-privacy")).to_contain_text("Google")
    size = tablet.viewport_size
    assert size
    for width in WIDTHS:
        tablet.set_viewport_size({"width": width, "height": 800})
        for button in ("#ai-key", "#ai-add", "#ai-check", "#ai-try", "#ai-close"):
            tablet.locator(button).scroll_into_view_if_needed()
            box = tablet.locator(button).bounding_box()
            assert box and box["height"] >= 44, (width, button, box)
            assert box["x"] >= 0 and box["x"] + box["width"] <= width, (width, button, box)
        wide = "e => e.scrollWidth - e.clientWidth"
        assert tablet.locator("#ai-overlay .dialog-body").evaluate(wide) <= 0, width
    tablet.set_viewport_size(size)
    # Escape closes the guide, not the shifts under it.
    tablet.keyboard.press("Escape")
    expect(tablet.locator("#ai-overlay")).to_be_hidden()
    expect(tablet.locator("#shifts-overlay")).to_be_visible()


def test_the_new_ai_is_found_selected_and_tried(
    stack_full: Stack, fake: FakeHA, tablet: Page
) -> None:
    fake.photo_entities, fake.photo_entity = [OLD], "ai_task.old"
    _guide(tablet, stack_full)
    found, result = tablet.locator("#ai-found"), tablet.locator("#ai-result")
    tablet.locator("#ai-check").click()
    expect(found).to_have_text("Family Hub usa già questa AI: Old AI ✓")
    assert fake.photo_entity == "ai_task.old"
    fake.photo_entities = [GEMINI, OLD]
    tablet.locator("#ai-check").click()
    expect(found).to_have_text("Trovata e selezionata: Google $& AI ✓")
    assert fake.photo_entity == "ai_task.new"
    for status, text in (
        ("ok", "Funziona ✓"),
        ("key", "La chiave non è valida"),
        ("permission", "ha rifiutato"),
        ("model", "Il modello dell'AI non è disponibile"),
        ("vision", "un modello che legge le immagini"),
        ("no_ai", "fai prima il passo 3"),
        ("failed", "Riprova tra qualche minuto"),
    ):
        fake.photo_test = ["running", status]
        tablet.locator("#ai-try").click()
        expect(result).to_contain_text("Provo l'AI")
        expect(result).to_contain_text(text)
        expect(tablet.locator("#ai-try")).to_be_enabled()


def test_none_yet_or_more_than_one(stack_full: Stack, fake: FakeHA, tablet: Page) -> None:
    _guide(tablet, stack_full)
    tablet.locator("#ai-check").click()
    expect(tablet.locator("#ai-found")).to_contain_text("Non trovo ancora")
    fake.photo_entities = [OLD, OTHER]
    tablet.locator("#ai-check").click()
    expect(tablet.locator("#ai-found")).to_contain_text("Scegli quale usare")
    assert fake.photo_entity == ""  # nobody chooses for the person
    tablet.locator("#ai-found button", has_text="Other AI").click()
    expect(tablet.locator("#ai-found")).to_have_text("Trovata e selezionata: Other AI ✓")
    assert fake.photo_entity == "ai_task.other"
    tablet.locator("#ai-close").click()
    expect(tablet.locator("#photo-entity")).to_have_value("ai_task.other")


def test_coming_back_from_home_assistant_the_guide_is_there(
    stack_full: Stack, fake: FakeHA, tablet: Page
) -> None:
    fake.photo_entities, fake.photo_entity = [OLD], "ai_task.old"
    _guide(tablet, stack_full)
    tablet.route("**/config/integrations/**", lambda r: r.fulfill(body="Home Assistant"))
    tablet.locator("#ai-add").click()
    tablet.wait_for_url(lambda url: url.endswith(ADD))
    fake.photo_entities = [GEMINI, OLD]
    tablet.goto(f"{stack_full.url}/")
    expect(tablet.locator("#ai-overlay")).to_be_visible()
    tablet.locator("#ai-check").click()
    expect(tablet.locator("#ai-found")).to_contain_text("Google $& AI")
    # Only once: the next opening is an ordinary one.
    tablet.reload()
    expect(tablet.locator("body[data-ready='1']")).to_be_attached(timeout=5000)
    expect(tablet.locator("#ai-overlay")).to_be_hidden()
