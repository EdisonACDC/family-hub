"""Household expenses in Home Assistant: where they are kept, the notices, the AI, the sensors.

The rules are in the ``expenses`` package. The data is in Home Assistant's storage and the
attachments in a private folder of its configuration (``family_hub/private``): both are in its
backups, neither is served to a browser. The log never has a name, a provider or an amount.
"""

from __future__ import annotations

import logging
from collections import Counter
from collections.abc import Callable, Coroutine
from datetime import date, datetime
from pathlib import Path
from typing import Any

from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import CONF_COUNTRY, CONF_LANGUAGE, DOMAIN, OPT_PERSONS, family_language
from .expenses import intake, sites, texts
from .expenses.book import ExpenseBook, ExpenseError
from .expenses.loads import LoadDesk
from .models import FamilyHubConfigEntry
from .notifier import Delivery, async_dismiss, async_send
from .shift_photo import ShiftPhotoError

LOGGER = logging.getLogger(__name__)

ACTION_PREFIX = "FHX_"
# The notices are given from this hour on, never in somebody's quiet hours.
NOTICE_HOUR = 9
EVERY = (0, 15, 30, 45)  # the minutes of the hour
AI_SECONDS = 180.0
TABLET, ALEXA = "@tablet", "@alexa"


class ExpensesManager(LoadDesk):
    def __init__(self, hass: HomeAssistant, entry: FamilyHubConfigEntry) -> None:
        super().__init__()
        self.hass = hass
        self.entry = entry
        self._store: Store[dict[str, Any]] = Store(
            hass, 1, f"{DOMAIN}.{entry.entry_id}.expenses", private=True
        )
        self._folder = Path(hass.config.path(DOMAIN, "private", entry.entry_id))
        self._own = Path(hass.config.path(DOMAIN))
        self._stop: CALLBACK_TYPE | None = None
        self._sites: dict[str, Any] = {}
        self._letters: dict[str, Any] = {}
        self._bad: list[str] = []
        self._listeners: list[Callable[[], None]] = []
        # Set by the sensor platform: makes or removes the sensors when the setting changes.
        self.sync_sensors: Callable[[], None] | None = None
        self._sending = False

    async def async_load(self) -> None:
        self.book = ExpenseBook(await self._store.async_load())
        self.book.prune_notices(self.today())
        # Read only for a family that uses the expenses: the others start as fast as before.
        if self.book.enabled:
            await self._load_own_files()
        self._follow()

    async def _load_own_files(self) -> None:
        """The comparison sites and the letters, with the family's changes on top."""

        def load() -> list[tuple[dict[str, Any], bool]]:
            return [
                sites.load(name, self._own / f"{name}.json")
                for name in ("compare_sites", "letters")
            ]

        (self._sites, one), (self._letters, two) = await self.hass.async_add_executor_job(load)
        names = (("compare_sites.json", one), ("letters.json", two))
        self._bad = [name for name, good in names if not good]
        for name in self._bad:
            LOGGER.warning("The file %s/%s cannot be used: it is left out", DOMAIN, name)

    def _follow(self) -> None:
        """Nothing runs for a family that does not use the expenses."""
        if self.book.enabled and self._stop is None:
            self._stop = async_track_time_change(self.hass, self.async_tick, minute=EVERY, second=0)
        elif not self.book.enabled and self._stop is not None:
            self._stop()
            self._stop = None

    def async_stop(self) -> None:
        if self._stop is not None:
            self._stop()
            self._stop = None

    def add_listener(self, listener: Callable[[], None]) -> CALLBACK_TYPE:
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    # ----- what the desk needs ---------------------------------------------------------------

    def today(self) -> date:
        return dt_util.now().date()

    def language(self) -> str:
        return family_language(self.entry.options.get(CONF_LANGUAGE), self.hass.config.language)

    def persons(self) -> dict[str, dict[str, Any]]:
        return {str(p["id"]): p for p in self.entry.options.get(OPT_PERSONS, [])}

    def country(self) -> str:
        written = str(self.entry.options.get(CONF_COUNTRY) or "")
        return sites.country_code(self._sites, written, self.hass.config.country)

    def compare_sites(self) -> dict[str, Any]:
        return self._sites

    def letter_templates(self) -> dict[str, Any]:
        return self._letters

    def own_files_bad(self) -> list[str]:
        return list(self._bad)

    def has_ai(self) -> bool:
        photos = self.entry.runtime_data.shift_photo
        return photos is not None and bool(photos.ai_entity())

    async def ask(
        self,
        instructions: str,
        structure: dict[str, Any],
        files: list[tuple[bytes, str]],
        task: str,
    ) -> Any:
        photos = self.entry.runtime_data.shift_photo
        if photos is None:
            raise ExpenseError("no_ai", 409)
        try:
            return await photos.async_ask(instructions, structure, files, AI_SECONDS, task)
        except ShiftPhotoError as err:
            failure = ExpenseError(err.code, err.status)
            failure.final = err.kind  # asking again would not help: a wrong key, an old model
            raise failure from None

    async def write_file(self, name: str, data: bytes) -> None:
        def write() -> None:
            self._folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            path = self._folder / name
            path.write_bytes(data)
            path.chmod(0o600)

        await self.hass.async_add_executor_job(write)

    async def read_file(self, name: str) -> bytes:
        return await self.hass.async_add_executor_job((self._folder / name).read_bytes)

    async def drop_file(self, name: str) -> None:
        def drop() -> None:
            (self._folder / name).unlink(missing_ok=True)

        await self.hass.async_add_executor_job(drop)

    async def changed(self) -> None:
        await self._store.async_save(self.book.data)
        for listener in list(self._listeners):
            listener()

    def secret_path(self, token: str) -> str:
        from .expenses_http import URL_BASE, ensure_expenses_url  # noqa: PLC0415 - import cycle

        ensure_expenses_url(self.hass, self)
        return f"{URL_BASE}/{token}"

    async def settings_changed(self) -> None:
        if self.book.enabled and not self._sites:
            await self._load_own_files()
        self._follow()
        if self.sync_sensors is not None:
            self.sync_sensors()

    def spawn(self, job: Coroutine[Any, Any, None]) -> None:
        self.entry.async_create_background_task(self.hass, job, "family_hub_expenses")

    # ----- notices ---------------------------------------------------------------------------

    async def async_tick(self, now: datetime | None = None) -> None:
        """Every quarter of an hour: the payments of today, what is over, and the notices."""
        if not self.book.enabled:
            return
        if self.book.tick(self.today()):
            await self.changed()
        await self.async_send_notices()
        await self.tell()

    async def price_rose(self) -> None:
        await self.async_send_notices(only="rise")

    def _recipients(self, item: dict[str, Any]) -> list[str]:
        """The adults chosen for the entry; all the adults when none is."""
        adults = self._adults()
        chosen = [p for p in item["notify"] if p in adults]
        return chosen or [p for p in self.persons() if p in adults]

    async def async_send_notices(self, only: str = "") -> None:
        if self._sending:
            return  # the round that is running does it
        self._sending = True
        try:
            for notice in self.book.due(self.today()):
                if only and notice["kind"] != only:
                    continue
                if notice["kind"] != "rise" and dt_util.now().hour < NOTICE_HOUR:
                    continue
                item = self.book.items.get(notice["item"])
                if item is None:
                    continue
                given = await self._give(notice, item)
                if given:
                    self.book.given(notice["key"], given)
                    await self.changed()
        finally:
            self._sending = False

    async def _give(self, notice: dict[str, Any], item: dict[str, Any]) -> list[str]:
        """Send one notice to whoever did not get it and is not in quiet hours."""
        reminders = self.entry.runtime_data.reminders
        settings = self.book.settings
        currency = settings["currency"]
        tag = self._tag(item["id"], notice["kind"])
        given: list[str] = []
        if "phone" in settings["channels"]:
            for person_id in self._recipients(item):
                if person_id in notice["given"]:
                    continue
                for target in reminders.targets_for([person_id]):
                    if target.quiet:
                        continue
                    language = await reminders.language_of(target)
                    sent = await self._deliver(
                        Delivery(
                            title=texts.words(language)["title"],
                            message=texts.notice(notice, item, currency, language, aloud=False),
                            notification_id=tag,
                            targets=[target],
                            channels=frozenset({"phone"}),
                            tts_entity=None,
                            tablet=False,
                            language=language,
                            actions=self._buttons(notice, item, language),
                            url=self._url(f"expense.{item['id']}"),
                        )
                    )
                    if sent:
                        given.append(person_id)
        for phone in self._phones(notice["given"]):
            key, language = f"@{phone['id']}", phone["language"]
            await self._push(
                phone,
                notice["kind"],
                texts.notice(notice, item, currency, language, aloud=False),
                tag,
                self._web_buttons(notice["kind"], item["id"], phone),
                f"{'letter' if notice['kind'] == 'chase' else 'expense'}.{item['id']}",
            )
            given.append(key)
        language = self.language()
        # The tablet and Alexa are for everybody at home: the family's quiet hours, no amounts.
        everyone = reminders.with_event_channels([], {"channels": ["tablet"]})[0]
        shared = Delivery(
            title=texts.words(language)["title"],
            message=texts.notice(notice, item, currency, language, aloud=True),
            notification_id=tag,
            targets=[],
            channels=frozenset({"tablet"}),
            tts_entity=None,
            tablet=True,
            language=language,
            uid=f"expense-{item['id']}",
        )
        tablet = "tablet" in settings["channels"] and TABLET not in notice["given"]
        if tablet and not everyone.quiet and await self._deliver(shared):
            given.append(TABLET)
        if "alexa" in settings["channels"] and item.get("alexa", True):
            # The Echo of each person who gets the notices of this entry, once; an Echo that two
            # of them share speaks once as well.
            people = {
                person_id: target
                for person_id in self._recipients(item)
                for target in reminders.targets_for([person_id])
            }
            waiting = {
                person_id: target
                for person_id, target in people.items()
                if f"{ALEXA}:{person_id}" not in notice["given"] and not target.quiet
            }
            spoken = {(t.alexa_notify, t.speaker) for t in waiting.values()}
            if waiting and await self._deliver(
                Delivery(
                    title=shared.title,
                    message=shared.message,
                    notification_id=tag,
                    targets=list(waiting.values()),
                    channels=frozenset({"speaker"}),
                    tts_entity=reminders.settings["tts_entity"],
                    tablet=False,
                    language=language,
                )
            ):
                given.extend(
                    f"{ALEXA}:{person_id}"
                    for person_id, t in people.items()
                    if (t.alexa_notify, t.speaker) in spoken
                )
        return given

    # ----- the web app of the phones that have the permission ----------------------------------

    def _phones(self, given: list[str]) -> list[dict[str, Any]]:
        guests = self.entry.runtime_data.guests
        phones = guests.expenses_phones() if guests is not None else []
        return [p for p in phones if f"@{p['id']}" not in given and not p["quiet"]]

    async def _push(
        self,
        phone: dict[str, Any],
        kind: str,
        text: str,
        tag: str,
        actions: list[dict[str, str]],
        opens: str,
    ) -> None:
        """Names and amounts only when that phone chose to show them: a notice is read on a
        locked screen by whoever picks the phone up."""
        guests = self.entry.runtime_data.guests
        if guests is None:
            return
        words = texts.words(phone["language"])
        plain = words["l_which"] if kind == "which" else words[f"push_{kind}"]
        await guests.async_push_expenses(
            phone["id"],
            {
                "title": "Family Hub",
                "body": text if phone["details"] else plain,
                "tag": tag,
                "expense": opens,
                "actions": actions,
            },
        )

    @staticmethod
    def _web_buttons(kind: str, key: str, phone: dict[str, Any]) -> list[dict[str, str]]:
        """At most two: what a phone shows. "do" is what the service worker asks for by itself
        ("later", "load_undo", "load_which"); "open" is what it opens."""
        words = texts.words(phone["language"])

        def button(action: str, title: str) -> dict[str, str]:
            return {"action": action, "title": words[title]}

        look = button("open", "btn_open")
        if phone["level"] != "edit":
            return [look]
        later = button(f"later.{kind}.{key}", "btn_later_web")
        if kind in ("cancel", "chase"):
            title = "btn_letter" if kind == "cancel" else "btn_chase"
            return [button(f"letter.{key}", title), later]
        if kind in ("review", "end"):
            return [look, later]
        if kind in ("saved", "updated", "bill"):
            return [look, button(f"undo.{key}", "btn_undo")]
        if kind == "which":
            return [
                button(f"document.{key}", "btn_document"),
                button(f"shifts.{key}", "btn_shifts"),
            ]
        return [look]

    async def to_shifts(self, load: dict[str, Any], files: list[tuple[bytes, str]]) -> bool:
        guests = self.entry.runtime_data.guests
        if guests is None:
            return False
        return await guests.async_shifts_from_expenses(load["device"], files)

    # ----- what was loaded ---------------------------------------------------------------------

    async def tell(self) -> None:
        """The messages about what was loaded, and the questions: at once, or after somebody's
        quiet hours. To the adults' phones, and to the phone that sent the document."""
        self.book.prune_messages(self.now())
        for message in list(self.book.messages):
            if message not in self.book.messages:
                continue  # answered while the one before was being sent
            load = next((x for x in self.loads if x["id"] == message["load"]), {})
            item = self.book.items.get(message["item"])
            what = message["what"]
            if (what == "question" and item is None) or (what != "question" and not load):
                self.book.messages.remove(message)
                continue
            if await self._tell_one(message, load, item):
                await self.changed()

    def _load_text(
        self,
        message: dict[str, Any],
        load: dict[str, Any],
        item: dict[str, Any] | None,
        language: str,
    ) -> str:
        currency = self.book.settings["currency"]
        if message["what"] == "question" and item is not None:
            return texts.question(message["field"], item, currency, language)
        view = self.book.view(item, self.today()) if item is not None else None
        return texts.loaded(message["what"], load, view, currency, language)

    async def _tell_one(
        self, message: dict[str, Any], load: dict[str, Any], item: dict[str, Any] | None
    ) -> bool:
        reminders = self.entry.runtime_data.reminders
        sent, waiting = False, False
        tag = self._load_tag(message)
        people = self._recipients(item or {"notify": []})
        for person_id in people if message["what"] != "which" else []:
            if person_id in message["given"]:
                continue
            for target in reminders.targets_for([person_id]):
                if target.quiet:
                    waiting = True
                    continue
                language = await reminders.language_of(target)
                opens = f"expense.{item['id']}" if item else f"load.{load['id']}"
                done = await self._deliver(
                    Delivery(
                        title=texts.words(language)["title"],
                        message=self._load_text(message, load, item, language),
                        notification_id=tag,
                        targets=[target],
                        channels=frozenset({"phone"}),
                        tts_entity=None,
                        tablet=False,
                        language=language,
                        actions=self._load_buttons(message, load, item, language),
                        url=self._url(opens),
                    )
                )
                if done:
                    message["given"].append(person_id)
                    sent = True
                else:
                    waiting = True
        # The phones that may change the expenses, first of all the one that sent the document.
        guests = self.entry.runtime_data.guests
        for phone in guests.expenses_phones() if guests is not None else []:
            key = f"@{phone['id']}"
            if phone["level"] != "edit" or key in message["given"]:
                continue
            if message["what"] == "which" and phone["id"] != load.get("device"):
                continue
            if phone["quiet"]:
                waiting = True
                continue
            message["given"].append(key)
            sent = True
            await self._push(
                phone,
                message["what"],
                self._load_text(message, load, item, phone["language"]),
                tag,
                self._web_buttons(message["what"], load.get("id", ""), phone),
                f"expense.{item['id']}" if item else f"load.{load['id']}",
            )
        if not waiting and message in self.book.messages:
            self.book.messages.remove(message)
            sent = True
        return sent

    @staticmethod
    def _load_tag(message: dict[str, Any]) -> str:
        if message["what"] == "question":
            return f"{DOMAIN}_expense_{message['item']}_question"
        return f"{DOMAIN}_expense_load_{message['load']}"

    def _load_buttons(
        self,
        message: dict[str, Any],
        load: dict[str, Any],
        item: dict[str, Any] | None,
        language: str,
    ) -> list[dict[str, str]]:
        words, what = texts.words(language), message["what"]
        opens = self._url(f"expense.{item['id']}" if item else f"load.{load.get('id', '')}")
        look = [{"action": "URI", "title": words["btn_open"], "uri": opens}] if opens else []
        if what == "question" and item is not None:
            field, currency = message["field"], self.book.settings["currency"]
            return [
                {
                    "action": f"{ACTION_PREFIX}Q_{field}_{item['id']}_{value}",
                    "title": texts.option(field, value, currency, language),
                }
                for value in intake.options(item, field)
            ] or look
        if what in ("saved", "updated", "bill"):
            undo = {"action": f"{ACTION_PREFIX}U_load_{load['id']}", "title": words["btn_undo"]}
            return [*look, undo]
        if what == "ask":
            found = [
                {
                    "action": f"{ACTION_PREFIX}B_{key}_{load['id']}",
                    "title": intake.label(self.book.items[key]),
                }
                for key in load["maybe_of"][:2]
                if key in self.book.items
            ]
            new = {"action": f"{ACTION_PREFIX}B_new_{load['id']}", "title": words["btn_new"]}
            return [*found, new]
        if what == "failed":
            again = {"action": f"{ACTION_PREFIX}T_load_{load['id']}", "title": words["btn_again"]}
            return [*look, again]
        return look

    async def silence(self, load: dict[str, Any] | None, item_id: str = "") -> None:
        adults: dict[str, Any] = {"notify": []}
        if load is not None:
            await self._clear(f"{DOMAIN}_expense_load_{load['id']}", adults)
        if item_id:
            await self._clear(f"{DOMAIN}_expense_{item_id}_question", adults)

    async def _clear(self, tag: str, item: dict[str, Any]) -> None:
        """A notice goes from every phone it may be on."""
        targets = self.entry.runtime_data.reminders.targets_for(self._recipients(item))
        for phone in sorted({t.phone_notify for t in targets if t.phone_notify}):
            if self.hass.services.has_service("notify", phone):
                await self.hass.services.async_call(
                    "notify",
                    phone,
                    {"message": "clear_notification", "data": {"tag": tag}},
                    blocking=False,
                )

    async def _deliver(self, delivery: Delivery) -> bool:
        """False when it could not be sent: the next round tries again."""
        try:
            await async_send(self.hass, delivery)
            return True
        except Exception as err:  # one phone must not stop the others
            LOGGER.warning("A notice about the expenses was not sent (%s)", type(err).__name__)
            return False

    @staticmethod
    def _tag(item_id: str, kind: str) -> str:
        return f"{DOMAIN}_expense_{item_id}_{kind}"

    def _url(self, what: str) -> str:
        guests = self.entry.runtime_data.guests
        return guests.open_url(what) if guests is not None else ""

    def _buttons(
        self, notice: dict[str, Any], item: dict[str, Any], language: str
    ) -> list[dict[str, str]]:
        """The buttons of a phone notice. An Android phone shows the first three; a tap on the
        notice opens the entry, where all of them are."""
        words, kind = texts.words(language), notice["kind"]

        def tap(command: str, title: str) -> dict[str, str]:
            return {
                "action": f"{ACTION_PREFIX}{command}_{kind}_{item['id']}",
                "title": words[title],
            }

        def link(url: str, title: str) -> list[dict[str, str]]:
            return [{"action": "URI", "title": words[title], "uri": url}] if url else []

        later = tap("L", "btn_later")
        write = self._url(f"letter.{item['id']}")
        if kind == "cancel":
            return [
                *link(write, "btn_letter"),
                later,
                tap("C", "btn_cancelled"),
                *([tap("R", "btn_renew")] if item["contract"]["renews"] else []),
            ]
        if kind == "review":
            return [*link(self.alternatives(item)[0]["url"], "btn_compare"), later]
        if kind == "chase":
            return [*link(write, "btn_chase"), tap("F", "btn_confirmed"), later]
        return [later] if kind == "end" else []

    async def noticed(self, item: dict[str, Any], kind: str = "") -> None:
        """Answered in one place: the notice goes from every phone and from the tablet."""
        kinds = [kind] if kind else ["cancel", "review", "chase", "end"]
        for one in kinds:
            tag = self._tag(item["id"], one)
            await self._clear(tag, item)
            if "tablet" in self.book.settings["channels"]:
                await async_dismiss(self.hass, tag, f"expense-{item['id']}")

    async def async_handle_action(self, action: str) -> None:
        """A button of a notice: FHX_<command>_<kind>_<entry>, FHX_Q_<field>_<entry>_<answer>,
        FHX_U_load_<load> (undo), FHX_T_load_<load> (try again), FHX_B_<entry or new>_<load>."""
        parts = action.removeprefix(ACTION_PREFIX).split("_")
        if len(parts) == 4 and parts[0] == "Q" and self.book.enabled:
            try:
                await self.run("answer", {"field": parts[1], "id": parts[2], "value": parts[3]})
            except ExpenseError:
                LOGGER.info("An answer about an expense was not valid any more")
            return
        if len(parts) != 3 or not self.book.enabled:
            return
        command, kind, item_id = parts
        try:
            if command == "C":
                await self.run("sent", {"id": item_id})
            elif command == "R":
                await self.run("renew", {"id": item_id})
            elif command == "F":
                await self.run("confirm", {"id": item_id})
            elif command == "L":
                await self.run("later", {"id": item_id, "kind": kind})
            elif command == "U":
                await self.run("load_undo", {"id": item_id})
            elif command == "T":
                await self.run("load_retry", {"id": item_id})
            elif command == "B":
                await self.run("load_assign", {"id": item_id, "item": kind})
        except ExpenseError:
            LOGGER.info("A button of an expense notice was not valid any more")

    def diagnostics(self) -> dict[str, Any]:
        """Counts only."""
        return {
            "items": len(self.book.items),
            "payments": len(self.book.payments),
            "loads": Counter(load["status"] for load in self.loads),
            "auto_save": self.book.settings["auto_save"],
            "sensors": self.book.settings["sensors"],
            "own_files_bad": self._bad,
        }
