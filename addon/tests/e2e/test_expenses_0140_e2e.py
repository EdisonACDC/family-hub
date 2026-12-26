"""0.14.0b1: "Spese di casa" in the panel, with the integration's own code behind it: turned on from
the menu, an entry with its badges and its day in the calendar, the letter as a PDF, a contract that
is loaded and saved by itself (with "Annulla" and the question about what is missing), the CSV file,
the summary, and every page from 320 to 1920 px. Every name is invented."""

from __future__ import annotations

import re
import time
from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

import pytest
from playwright.sync_api import Browser, Page, expect

from tests.e2e.conftest import Stack, tablet_as
from tests.helpers import ADULT_USER, CHILD_USER, GUEST_USER

TODAY = date.today()
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d4944415478da63"
    "64f8cf500f0003860180915a93d10000000049454e44ae426082"
)
PDF = b"%PDF-1.4\n" + b"contratto finto " * 40
READ = {
    "is_document": True,
    "kind": "contract",
    "name": "Internet",
    "provider": "Telefoni Esempio GmbH",
    "category": "internet",
    "amount": 39.95,
    "frequency": "monthly",
    "contract_number": "V-100 200",
    "customer_number": "K77",
    "start": (TODAY - timedelta(days=100)).isoformat(),
    "minimum_months": 24,
    "renews": True,
    "renew_months": 12,
    "notice_count": 1,
    "notice_unit": "months",
}


@pytest.fixture
def stack() -> Iterator[Stack]:
    found = Stack(calendars=True)
    found.start()
    yield found
    found.stop()


def _run(stack: Stack, op: str, **data: Any) -> Any:
    assert stack.fake.expenses is not None
    return stack.run(stack.fake.expenses.run(op, data))


def _add(stack: Stack, **data: Any) -> str:
    return str(_run(stack, "item_save", **data)["item"]["id"])


def _contract(days: int = 40, **more: Any) -> dict[str, Any]:
    return {
        "end": (TODAY + timedelta(days=days)).isoformat(),
        "renews": True,
        "renew_every": {"n": 1, "unit": "years"},
        "notice": {"n": 30, "unit": "days"},
        **more,
    }


@pytest.fixture(autouse=True)
def soon(monkeypatch: pytest.MonkeyPatch, tablet: Page, admin_tablet: Page) -> None:
    for page in (tablet, admin_tablet):
        page.set_default_timeout(8000)


def _open(page: Page, stack: Stack, lang: str = "it") -> None:
    page.goto(f"{stack.url}/?lang={lang}")
    expect(page.locator("body[data-ready='1']")).to_be_attached(timeout=5000)


def _list(page: Page, stack: Stack, lang: str = "it") -> None:
    _open(page, stack, lang)
    page.locator("#menu-btn").click()
    page.locator("#menu-expenses").click()
    expect(page.locator("#exp-load")).to_be_visible()


def test_turned_on_an_entry_and_its_day_in_the_calendar(tablet: Page, stack: Stack) -> None:
    _open(tablet, stack)
    tablet.locator("#menu-btn").click()
    expect(tablet.locator("#menu-expenses")).to_be_hidden()
    tablet.locator("#menu-settings").click()
    tablet.locator("#expenses-body .switch-row", has_text="Usa").locator("input").check()
    tablet.locator("#expenses-foot .btn-primary").click()
    expect(tablet.locator("#expenses-note")).not_to_be_empty()
    tablet.locator("#expenses-foot .btn").first.click()
    tablet.locator("#menu-btn").click()
    tablet.locator("#menu-expenses").click()

    tablet.get_by_role("button", name="+ Nuova voce").click()
    tablet.locator("#exp-name").fill("Palestra Finta 🏋️")
    tablet.locator("#exp-amount").fill("29,90")
    tablet.locator("#exp-method").fill("IT60 X054 2811 1010 0000 0123 456")
    tablet.locator("#exp-end").fill((TODAY + timedelta(days=3)).isoformat())
    tablet.locator("#exp-save").click()
    # An account number is refused, and why is said.
    expect(tablet.locator("#expenses-error")).to_contain_text("IBAN")
    tablet.locator("#exp-method").fill("conto comune")
    tablet.locator("#exp-save").click()
    expect(tablet.locator("#expenses-title")).to_contain_text("Palestra Finta")
    expect(tablet.locator(".exp-badge")).to_have_text(["Scade tra 3 gg"])
    tablet.locator("#expenses-back").click()
    expect(tablet.locator("#exp-attention + .exp-grid .exp-card")).to_have_count(1)
    tablet.locator("#expenses-close").click()

    event = tablet.locator(".event", has_text="Palestra Finta").first
    event.click()
    expect(tablet.locator("#card-body")).to_contain_text("7 giorni prima")
    tablet.get_by_role("button", name="Apri in Spese di casa").click()
    expect(tablet.locator("#expenses-title")).to_contain_text("Palestra Finta")


@pytest.mark.parametrize("user", [CHILD_USER, GUEST_USER])
def test_a_child_and_a_guest_see_nothing(browser: Browser, stack: Stack, user: str) -> None:
    _run(stack, "settings", enabled=True)
    _add(stack, name="Polizza Riservata", amount=10, contract=_contract(33))
    with tablet_as(browser, user) as page:
        _open(page, stack)
        page.wait_for_timeout(500)
        expect(page.locator("#menu-expenses")).to_have_attribute("hidden", "")
        expect(page.locator("#menu-settings")).to_have_attribute("hidden", "")
        assert "Polizza Riservata" not in page.content()


def test_the_letter_is_a_pdf_and_the_entry_is_being_cancelled(tablet: Page, stack: Stack) -> None:
    _run(stack, "settings", enabled=True)
    item = _add(stack, name="Internet Finta", amount=30, contract=_contract())
    _list(tablet, stack)
    tablet.locator(f"[data-item='{item}']").click()
    tablet.get_by_role("button", name="Prepara la disdetta").click()
    # What is missing is said before the PDF.
    missing = tablet.locator("[data-missing]")
    expect(missing.first).to_be_visible()
    tablet.get_by_role("button", name="Completa la voce").click()
    tablet.locator("#exp-provider").fill("Telefoni Esempio")
    tablet.locator("#exp-contract-number").fill("V-1")
    tablet.locator("#exp-cancel-address").fill("Via Finta 9\n39100 Bolzano")
    tablet.locator("#exp-cancel-email").fill("disdette@example.com")
    tablet.locator("#exp-save").click()
    _run(stack, "settings", address="Via Esempio 1\n39100 Bolzano")
    tablet.get_by_role("button", name="Prepara la disdetta").click()
    body = tablet.locator("#exp-l-body")
    expect(body).to_have_value(re.compile("V-1"))
    expect(tablet.locator("[data-missing]")).to_have_count(0)
    body.fill("Testo scritto da me.\n\nDistinti saluti")
    body.blur()
    expect(tablet.locator("#exp-mail")).to_have_attribute(
        "href", re.compile(r"^mailto:disdette@example\.com\?.*Testo%20scritto%20da%20me")
    )
    with tablet.expect_download() as download:
        tablet.locator("#exp-pdf").click()
    data = download.value.path().read_bytes()
    assert data.startswith(b"%PDF-") and data.count(b"/Type /Page\n") <= 1
    tablet.locator("#exp-mark").click()
    tablet.locator("#exp-tracking").fill("RR123")
    tablet.locator("#exp-sent-save").click()
    expect(tablet.locator(".exp-badge").first).to_have_text("Disdetta in corso")
    # The letter that was sent is among the files.
    expect(tablet.locator(".exp-row", has_text=".pdf")).to_have_count(1)


def _load(page: Page, *files: tuple[str, str, bytes]) -> None:
    page.locator("#exp-load").click()
    page.locator("#exp-files").set_input_files(
        [{"name": n, "mimeType": m, "buffer": b} for n, m, b in files]
    )
    expect(page.locator("[data-page-file]")).to_have_count(len(files))
    page.locator("#exp-send").click()


def test_a_contract_is_saved_by_itself_and_can_be_undone(tablet: Page, stack: Stack) -> None:
    fake = stack.fake.expenses
    assert fake is not None
    fake.ai = dict(READ)
    _run(stack, "settings", enabled=True)
    _list(tablet, stack)
    _load(tablet, ("contratto.pdf", "application/pdf", PDF), ("agb.png", "image/png", PNG))
    expect(tablet.locator("#expenses-title")).to_contain_text("Internet", timeout=8000)
    expect(tablet.locator("#expenses-note")).to_contain_text("39,95")
    assert len(fake.book.items) == 1
    assert len(next(iter(fake.book.items.values()))["files"]) == 2
    tablet.locator("#expenses-note .btn").click()
    tablet.locator("#confirm-yes").click()
    expect(tablet.locator("[data-status='undone']")).to_have_count(1)
    assert not fake.book.items and not fake.files


def test_what_is_missing_is_asked_never_invented(tablet: Page, stack: Stack) -> None:
    fake = stack.fake.expenses
    assert fake is not None
    fake.ai = {k: v for k, v in READ.items() if not k.startswith("notice")}
    _run(stack, "settings", enabled=True)
    _list(tablet, stack)
    _load(tablet, ("contratto.pdf", "application/pdf", PDF))
    question = tablet.locator(".exp-question")
    expect(question).to_contain_text("preavviso", timeout=8000)
    expect(tablet.locator(".exp-badge").first).to_have_text("Da completare")
    item = next(iter(fake.book.items.values()))
    assert item["contract"]["notice"] is None
    question.locator(".btn").first.click()
    expect(question).to_have_count(0)
    assert item["contract"]["notice"] is not None


def test_with_the_option_off_it_is_checked_first(tablet: Page, stack: Stack) -> None:
    fake = stack.fake.expenses
    assert fake is not None
    fake.ai = dict(READ)
    _run(stack, "settings", enabled=True, auto_save=False)
    _list(tablet, stack)
    _load(tablet, ("contratto.pdf", "application/pdf", PDF))
    expect(tablet.locator("#exp-provider")).to_have_value("Telefoni Esempio GmbH", timeout=8000)
    assert not fake.book.items
    tablet.locator("#exp-save").click()
    expect(tablet.locator(".exp-facts")).to_be_visible()
    assert len(fake.book.items) == 1


def test_the_csv_goes_out_and_comes_back(tablet: Page, stack: Stack) -> None:
    _run(stack, "settings", enabled=True)
    item = _add(stack, name="Luce Finta", frequency="variable")
    _run(stack, "payment_save", item=item, amount=88.4, date=TODAY.isoformat())
    _list(tablet, stack)
    tablet.get_by_role("button", name="CSV").click()
    with tablet.expect_download() as download:
        tablet.get_by_role("button", name=str(TODAY.year), exact=True).click()
    text = download.value.path().read_text("utf-8-sig")
    assert "Luce Finta" in text and "88,40" in text
    tablet.locator("#exp-csv-file").set_input_files(
        {
            "name": "conto.csv",
            "mimeType": "text/csv",
            "buffer": b"Data;Descrizione;Importo\n03/02/2026;Negozio Finto;-12,50\n",
        }
    )
    expect(tablet.locator(".exp-scroll")).to_contain_text("Negozio Finto")
    tablet.locator("#exp-csv-go").click()
    expect(tablet.locator("#exp-csv-done")).to_contain_text("1")
    assert stack.fake.expenses is not None
    assert len(stack.fake.expenses.book.payments) == 2


def test_the_guide_keeps_the_address_and_the_module(admin_tablet: Page, stack: Stack) -> None:
    _open(admin_tablet, stack)
    admin_tablet.locator("#menu-btn").click()
    admin_tablet.locator("#menu-wizard").click()
    admin_tablet.locator("#wizard-address").fill("Via Esempio 1\n39100 Bolzano")
    admin_tablet.locator("#wizard-expenses-on").check()
    for _ in range(12):
        if admin_tablet.locator("#wizard-overlay").is_hidden():
            break
        admin_tablet.locator("#wizard-next").click()
        admin_tablet.wait_for_timeout(100)
    assert stack.fake.expenses is not None
    settings = stack.fake.expenses.book.settings
    for _ in range(60):
        if stack.fake.expenses.book.settings["enabled"]:
            break
        time.sleep(0.1)
    settings = stack.fake.expenses.book.settings
    assert settings["enabled"] and settings["address"] == "Via Esempio 1\n39100 Bolzano"


FITS = """() => {
  const body = document.querySelector('.expenses .dialog-body');
  const edge = body.getBoundingClientRect().right + 1;
  const shown = e => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1; };
  const out = [...body.querySelectorAll('*')].filter(e => shown(e) && !e.closest('.exp-scroll')
    && e.getBoundingClientRect().right > edge).map(e => e.className || e.tagName);
  const low = [...document.querySelectorAll('.expenses button, .expenses a.btn, .expenses select')]
    .filter(e => shown(e) && e.offsetHeight < 44).map(e => e.textContent);
  return [out.slice(0, 5), low.slice(0, 5),
    document.documentElement.scrollWidth > window.innerWidth];
}"""


@pytest.mark.parametrize("lang", ["it", "de", "en"])
def test_every_page_fits_from_320_to_1920(browser: Browser, stack: Stack, lang: str) -> None:
    assert stack.fake.expenses is not None
    stack.fake.expenses.lang = lang
    stack.fake.config["family"] = {**stack.fake.config.get("family", {}), "language": lang}
    _run(stack, "settings", enabled=True, address="Via Esempio 1\n39100 Bolzano")
    start = TODAY.replace(month=1, day=5).isoformat()
    item = _add(
        stack,
        name="Assicurazione della casa di campagna con un nome lunghissimo à la carte 🏡",
        provider="Versicherungsgesellschaftsbeispiel",
        amount=1234.5,
        charge_from=start,
        backfill=True,
        contract=_contract(),
        cancel_email="unaindirizzomoltolungosenzaspazi@fornitoreesempiolunghissimo.example.com",
        cancel_address="Hauptstraße 1\n10115 Berlin",
        contract_number="V-1",
    )
    with tablet_as(browser, ADULT_USER) as page:
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        _open(page, stack, lang)

        def check(what: str) -> None:
            for width in (320, 360, 390, 430, 768, 1024, 1366, 1920):
                page.set_viewport_size({"width": width, "height": 800})
                assert page.evaluate(FITS) == [[], [], False], (what, width)

        page.evaluate("() => { window.FHExpenses.open(); }")
        expect(page.locator(".exp-card")).to_have_count(1)
        check("list")
        page.locator("#exp-load").click()
        expect(page.locator("#exp-pages")).to_be_visible()
        check("load")
        for what, ready in (("", ".exp-facts"), ("letter", "#exp-pdf")):
            page.evaluate("([id, what]) => window.FHExpenses.openAt(id, what)", [item, what])
            expect(page.locator(ready)).to_be_visible()
            check(what or "detail")
        page.locator("#exp-mark").click()
        expect(page.locator("#exp-sent-save")).to_be_visible()
        check("sent")
        for button, ready in ((0, "#exp-name"), (2, ".exp-months"), (3, "#expenses-back")):
            page.evaluate("() => window.FHExpenses.open()")
            expect(page.locator(".exp-card")).to_have_count(1)
            page.locator("#expenses-body .exp-tools .btn").nth(button).click()
            expect(page.locator(ready)).to_be_visible()
            check(f"button {button}")
        page.evaluate("() => { window.FHExpenses.settings(); }")
        expect(page.locator(".exp-category").first).to_be_visible()
        check("settings")
        assert errors == []


def test_the_permission_of_a_phone(tablet: Page, stack: Stack) -> None:
    _open(tablet, stack)
    tablet.locator("#menu-btn").click()
    tablet.locator("#menu-share").click()
    choice = tablet.locator("#share-new [data-field='expenses']")
    expect(choice).to_have_value("none")
    tablet.locator("[data-template='adult']").click()
    expect(choice).to_have_value("edit")
    expect(tablet.locator("#share-new [data-field='mode']")).to_have_value("full")
    tablet.locator("[data-template='babysitter']").click()
    expect(choice).to_be_disabled()
    expect(choice).to_have_value("none")
    # A phone of one's own that sees only a child is a child's phone.
    tablet.locator("[data-template='custom']").click()
    expect(choice).to_be_enabled()
    tablet.locator("#share-new [data-field='persons'] .check", has_text="Sofia").click()
    expect(choice).to_be_disabled()
    tablet.locator("#share-new [data-field='persons'] .check", has_text="Mamma").click()
    expect(choice).to_be_enabled()
