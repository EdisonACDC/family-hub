"""End to end, 0.14.0b1: "Spese di casa" in the web app of a phone, against a real Home Assistant
and a Chromium phone. "Semplice" and "Completa" with the permission to change, to read, or none;
reading without internet; a new entry and a PDF that wait on the phone and leave it once sent;
"Condividi" with a PDF and several files; the buttons of a notification; and the copy that goes as
soon as the permission or the access is taken away. Every name is invented."""

from __future__ import annotations

import contextlib
import json
from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Any

import pytest
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.util import dt as dt_util
from test_expenses import (  # noqa: F401
    PDF,
    expected_lingering_timers,
    family,
    manager,
    phones,
)
from test_expenses_loads import AI, BILL, FULL
from test_guest_offline_e2e import ANDROID, _wait

from custom_components.family_hub.expenses_manager import ExpensesManager
from custom_components.family_hub.guests import RateLimiter, guest_hub

playwright_api = pytest.importorskip("playwright.async_api")

PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d4944415478da63"
    "64f8cf500f0003860180915a93d10000000049454e44ae426082"
)
NAME = "Palestra Finta 🏋️"
FITS = """() => {
  const shown = e => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1; };
  const all = s => [...document.querySelectorAll('.expenses ' + s)].filter(shown);
  return [all('button, a.btn, select').filter(e => e.offsetHeight < 44).map(e => e.textContent),
    document.documentElement.scrollWidth > window.innerWidth];
}"""
# A click on a notification, as the browser tells the service worker.
CLICK = """([action, expense]) => new Promise(done => {
  const event = new Event('notificationclick');
  event.notification = { close() {}, data: { expense } };
  event.action = action;
  event.waitUntil = work => work.then(() => done('ok'), err => done(String(err)));
  self.dispatchEvent(event);
})"""
PUSH = """data => new Promise(done => {
  let shown = null;
  const real = self.registration.showNotification;
  self.registration.showNotification = (title, options) => {
    shown = { title, ...options }; return Promise.resolve();
  };
  const event = new Event('push');
  event.data = { json: () => data };
  event.waitUntil = work => work.then(() => {
    self.registration.showNotification = real; done(shown);
  });
  self.dispatchEvent(event);
})"""
# The system posts what is shared to the worker; a page may not (form-action of the CSP).
SHARE = """async files => {
  const form = new FormData();
  for (const [name, type, bytes] of files) {
    form.append('photo', new File([new Uint8Array(bytes)], name, { type }));
  }
  const answer = await self.shared(new Request('/api/family_hub/guest/share',
    { method: 'POST', body: form }));
  return answer.headers.get('Location');
}"""


def _day(offset: int) -> str:
    return (dt_util.now().date() + timedelta(days=offset)).isoformat()


@pytest.fixture
def expected_lingering_tasks() -> bool:
    return True  # Playwright's own pipes


@pytest.fixture
async def ai(hass: HomeAssistant, manager: ExpensesManager) -> AI:  # noqa: F811
    fake = AI(hass)
    hass.services.async_register(
        "ai_task", "generate_data", fake.answers, supports_response=SupportsResponse.ONLY
    )
    await manager.entry.runtime_data.shift_photo.async_save_entity("ai_task.fake")
    return fake


class Phone:
    """A phone with the web app installed and confirmed."""

    def __init__(self, page: Any, context: Any, base: str, device: str) -> None:
        self.page, self.context, self.base, self.device = page, context, base, device
        self.problems: list[str] = []
        page.on("pageerror", lambda err: self.problems.append(str(err)))

    @property
    def worker(self) -> Any:
        return self.context.service_workers[0]

    async def expenses(self) -> None:
        """ "Spese di casa" from the menu of the app."""
        page = self.page
        if await page.locator("#tool-expenses").count():
            if not await page.locator("#tool-expenses").is_visible():
                await page.click("#tab-menu, #menu-button, #tab-more")
            await page.click("#tool-expenses")
            await page.wait_for_url("**/full.html*")
        else:
            await page.click("#menu-btn")
            await page.click("#menu-expenses")
        await page.wait_for_selector("#expenses-title:has-text('Spese di casa')")


@contextlib.asynccontextmanager
async def _phone(
    hass: HomeAssistant,
    manager: ExpensesManager,  # noqa: F811
    hass_client_no_auth: Any,
    mode: str,
    expenses: str,
) -> AsyncIterator[Phone]:
    guests = manager.entry.runtime_data.guests
    hub = guest_hub(hass)
    hub.read_limit = RateLimiter(10_000)
    hub.write_limit = RateLimiter(10_000)
    _, token = await guests.async_create_invite(
        {
            "name": "Zio Prova",
            "mode": mode,
            "persons": ["anna", "carla"],
            "categories": ["scuola"],
            "expenses": expenses,
        }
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
                viewport={"width": 390, "height": 844},
                user_agent=ANDROID,
                is_mobile=True,
                has_touch=True,
                locale="it-IT",
                timezone_id="Europe/Rome",
                accept_downloads=True,
            )
            page = await context.new_page()
            page.set_default_timeout(12_000)
            await page.goto(f"{base}#i={token}")
            await page.click("#install-continue")
            await page.wait_for_selector("text=In attesa della conferma della famiglia")
            device = next(iter(guests.devices))
            await guests.async_confirm(device, True)
            await hass.async_block_till_done()
            phone = Phone(page, context, base, device)
            if mode == "full":
                await page.wait_for_url("**/full.html")
                await page.wait_for_selector("#week")
            else:
                await page.wait_for_selector("#days")
            assert await _wait(
                lambda: page.evaluate("() => !!navigator.serviceWorker.controller"), 12
            )
            yield phone
            assert phone.problems == []
        finally:
            await browser.close()


async def _entry(manager: ExpensesManager, **more: Any) -> str:  # noqa: F811
    contract = {
        "end": _day(40),
        "renews": True,
        "renew_every": {"n": 1, "unit": "years"},
        "notice": {"n": 30, "unit": "days"},
    }
    raw = {"name": NAME, "provider": "Sport Esempio", "amount": 29.9, "contract": contract}
    return str((await manager.run("item_save", {**raw, **more}))["item"]["id"])


async def _kept_keys(page: Any) -> list[str]:
    return list(
        await page.evaluate(
            "async () => { const c = await FHOffline.get('reads'); return Object.keys(c || {}); }"
        )
    )


@pytest.mark.parametrize("expected_lingering_tasks", [True])
@pytest.mark.parametrize("mode", ["simple", "full"])
async def test_the_whole_module_on_a_phone(
    hass: HomeAssistant,
    manager: ExpensesManager,  # noqa: F811
    ai: AI,
    hass_client_no_auth: Any,
    socket_enabled: Any,
    mode: str,
) -> None:
    item = await _entry(
        manager, holder="anna", contract_number="V-1", cancel_address="Via Finta 9\n39100 Bolzano"
    )
    book = manager.book
    async with _phone(hass, manager, hass_client_no_auth, mode, "edit") as phone:
        page = phone.page
        await phone.expenses()
        card = page.locator(f"[data-item='{item}']").first
        await card.wait_for()
        assert "Disdetta entro 10 gg" in await card.inner_text()
        for width in (320, 360, 390, 430):
            await page.set_viewport_size({"width": width, "height": 844})
            assert await page.evaluate(FITS) == [[], False], width

        # The letter: downloaded on the phone, then marked as sent.
        await card.click()
        await page.get_by_role("button", name="Prepara la disdetta").click()
        await page.wait_for_selector("#exp-pdf")
        async with page.expect_download() as download:
            await page.click("#exp-pdf")
        path = await (await download.value).path()
        assert (await hass.async_add_executor_job(path.read_bytes)).startswith(b"%PDF-")

        # A contract, of two pages, saved by itself.
        await page.evaluate("() => window.FHExpenses.open()")
        await page.click("#exp-load")
        for sel in ("#exp-take", "#exp-gallery", "#exp-pick"):
            assert await page.locator(sel).is_visible()
        await page.locator("#exp-files").set_input_files(
            [
                {"name": "contratto.pdf", "mimeType": "application/pdf", "buffer": PDF},
                {"name": "agb.png", "mimeType": "image/png", "buffer": PNG},
            ]
        )
        await page.click("#exp-send")
        await page.wait_for_selector("#expenses-title:has-text('Internet')")
        assert len(book.items) == 2

        # ----- no internet: everything can still be read; new things wait -----
        assert await _wait(lambda: _has_history(page))
        await phone.context.set_offline(True)
        await page.reload()
        if mode == "full":
            await page.wait_for_selector("#week")
            await phone.expenses()
        await page.locator(f"[data-item='{item}']").first.click()
        await page.wait_for_selector("#expenses-title:has-text('Palestra Finta')")
        await page.click("#expenses-back")
        await page.get_by_role("button", name="+ Nuova voce").click()
        await page.fill("#exp-name", "Rivista senza rete")
        await page.fill("#exp-amount", "4,50")
        await page.click("#exp-save")
        assert await _wait(lambda: _queue(page, 1))
        ai.answer = dict(BILL)
        await page.evaluate("() => window.FHExpenses.open()")
        await page.wait_for_selector("text=Rivista senza rete")
        await page.click("#exp-load")
        await page.locator("#exp-files").set_input_files(
            [{"name": "bolletta.pdf", "mimeType": "application/pdf", "buffer": PDF}]
        )
        await page.click("#exp-send")
        assert await _wait(lambda: _queue(page, 2))
        assert len(book.items) == 2 and len(ai.calls) == 1

        # ----- it is back: sent by itself, once, and the PDF is no longer on the phone -----
        await phone.context.set_offline(False)
        await page.evaluate("() => window.dispatchEvent(new Event('online'))")
        assert await _wait(lambda: _queue(page, 0))
        await hass.async_block_till_done(wait_background_tasks=True)
        assert [i["name"] for i in book.items.values()].count("Rivista senza rete") == 1
        assert len(ai.calls) == 2
        # "Nuova spesa o è di …?": nothing was invented for a bill of nobody.
        assert not [i for i in book.items.values() if i["provider"] == BILL["provider"]]


async def _queue(page: Any, wanted: int) -> bool:
    return len(await page.evaluate("() => FHOffline.outbox().then(l => l.map(e => e.kind))")) == (
        wanted
    )


async def _has_history(page: Any) -> bool:
    return bool(await page.evaluate("() => FHOffline.kept('expenses/history').then(h => !!h)"))


@pytest.mark.parametrize("expected_lingering_tasks", [True])
@pytest.mark.parametrize("mode", ["simple", "full"])
async def test_reading_only_and_nothing(
    hass: HomeAssistant,
    manager: ExpensesManager,  # noqa: F811
    hass_client_no_auth: Any,
    socket_enabled: Any,
    mode: str,
) -> None:
    item = await _entry(manager)
    guests = manager.entry.runtime_data.guests
    async with _phone(hass, manager, hass_client_no_auth, mode, "view") as phone:
        page = phone.page
        await phone.expenses()
        await page.locator(f"[data-item='{item}']").first.click()
        await page.wait_for_selector(".exp-facts")
        for selector in ("#exp-load", "#exp-save"):
            assert await page.locator(selector).count() == 0
        for words in ("Modifica", "Elimina", "Prepara la disdetta", "Registra un pagamento"):
            assert await page.get_by_role("button", name=words, exact=False).count() == 0, words
        assert await _wait(lambda: _has_history(page))

        # The permission is taken away: the copy leaves the phone, and so does the menu.
        await guests.async_update_device(phone.device, {"expenses": "none"})
        await page.goto(phone.base + ("full.html" if mode == "full" else ""))
        await page.wait_for_selector("#week" if mode == "full" else "#days")

        async def clean() -> bool:
            everything = await page.evaluate(
                "async () => JSON.stringify([await FHOffline.kept('expenses/state'),"
                " await FHOffline.kept('expenses/history'),"
                " await FHOffline.kept('expenses/summary')])"
            )
            return not [x for x in json.loads(everything) if x]

        assert await _wait(clean)
        assert "Palestra Finta" not in await page.content()
        menu = page.locator("#menu-expenses" if mode == "full" else "#tool-expenses")
        assert not await menu.is_visible()
        assert await menu.get_attribute("hidden") is not None


@pytest.mark.parametrize("expected_lingering_tasks", [True])
async def test_a_revoked_phone_keeps_no_copy_and_no_document(
    hass: HomeAssistant,
    manager: ExpensesManager,  # noqa: F811
    ai: AI,
    hass_client_no_auth: Any,
    socket_enabled: Any,
) -> None:
    await _entry(manager)
    async with _phone(hass, manager, hass_client_no_auth, "full", "edit") as phone:
        page = phone.page
        await phone.expenses()
        assert await _wait(lambda: _has_history(page))
        await phone.context.set_offline(True)
        await page.click("#exp-load")
        await page.locator("#exp-files").set_input_files(
            [{"name": "contratto.pdf", "mimeType": "application/pdf", "buffer": PDF}]
        )
        await page.click("#exp-send")
        assert await _wait(lambda: _queue(page, 1))
        await manager.entry.runtime_data.guests.async_disable(phone.device)
        await phone.context.set_offline(False)
        with contextlib.suppress(playwright_api.Error):  # the page may be changing already
            await page.evaluate("() => window.dispatchEvent(new Event('online'))")

        async def empty() -> bool:
            with contextlib.suppress(playwright_api.Error):  # the page may be changing
                return await _queue(page, 0) and not await _has_history(page)
            return False

        assert await _wait(empty)
        assert len(manager.book.items) == 1


@pytest.mark.parametrize("expected_lingering_tasks", [True])
async def test_shared_files_and_the_buttons_of_a_notification(
    hass: HomeAssistant,
    manager: ExpensesManager,  # noqa: F811
    ai: AI,
    hass_client_no_auth: Any,
    socket_enabled: Any,
) -> None:
    async with _phone(hass, manager, hass_client_no_auth, "simple", "edit") as phone:
        page = phone.page
        manifest = await page.evaluate(
            "async () => (await fetch(document.querySelector('link[rel=manifest]').href)).json()"
        )
        accepted = manifest["share_target"]["params"]["files"][0]["accept"]
        assert "application/pdf" in accepted and any(a.startswith("image/") for a in accepted)

        # A PDF and a photo together: a contract, recognised and saved.
        where = await phone.worker.evaluate(
            SHARE,
            [
                ["contratto.pdf", "application/pdf", list(PDF)],
                ["agb.png", "image/png", list(PNG)],
            ],
        )
        await page.goto(where)
        await page.wait_for_selector("#expenses-title:has-text('Internet')")
        (item,) = manager.book.items.values()
        assert item["provider"] == FULL["provider"] and len(item["files"]) == 2
        (load,) = (await manager.run("state", {}))["loads"]
        load_id = load["id"]

        # The notification has its buttons, and no more than the browser shows.
        shown = await phone.worker.evaluate(
            PUSH,
            {
                "title": "Family Hub",
                "body": "Una disdetta scade presto",
                "expense": f"expense.{item['id']}",
                "actions": [
                    {"action": f"letter.{item['id']}", "title": "Prepara la disdetta"},
                    {"action": f"later.cancel.{item['id']}", "title": "Ricordamelo dopo"},
                ],
            },
        )
        assert [a["title"] for a in shown["actions"]] == ["Prepara la disdetta", "Ricordamelo dopo"]

        # "Prepara la disdetta" opens the letter in the page that is open.
        what = f"expense.{item['id']}"
        await phone.worker.evaluate(CLICK, [f"letter.{item['id']}", what])
        await page.wait_for_selector("#exp-l-body")
        # "Annulla" is answered without opening anything: the entry is gone.
        await phone.worker.evaluate(CLICK, [f"undo.{load_id}", f"load.{load_id}"])
        assert await _wait(lambda: not manager.book.items)
