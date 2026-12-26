"""The invented family the videos show: "Famiglia Rossi", its Home Assistant and its phone.

Nothing here comes from a real home. Each film has its own language: the page's words, the family's
appointments (``WORDS``), the browser's dates and the time of Rome. The panel is the add-on's real
server talking to the fake Home Assistant of the tests; the phone is the real web app, with its
answers written here.
"""

from __future__ import annotations

import contextlib
import copy
import json
import mimetypes
import os
import sys
import time as clock
import uuid
from collections.abc import Iterator
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, BrowserContext, Page, Route, expect

# The films show the time of Rome wherever they are made (a server of GitHub's is on UTC).
ZONE = "Europe/Rome"
if hasattr(clock, "tzset"):
    os.environ["TZ"] = ZONE
    clock.tzset()

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "addon"))

from app.waste import default_waste_types  # noqa: E402
from tests.e2e.conftest import Stack  # noqa: E402

from tests import fake_ha  # noqa: E402

from .studio import SHAPES  # noqa: E402

GUEST_WWW = ROOT / "custom_components" / "family_hub" / "guest_www"
PHONE_HOST = "https://casa.example.org"
GUEST = "/api/family_hub/guest/"
ANDROID = (
    "Mozilla/5.0 (Linux; Android 14; Phone) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Mobile Safari/537.36"
)

PEOPLE = [
    {
        "id": "giulia",
        "name": "Giulia",
        "role": "adult",
        "ha_user_id": "u-mamma",
        "color": "#2563EB",
    },
    {"id": "marco", "name": "Marco", "role": "adult", "ha_user_id": "u-marco", "color": "#16A34A"},
    {"id": "sofia", "name": "Sofia", "role": "child", "ha_user_id": "u-sofia", "color": "#E91E63"},
    {"id": "luca", "name": "Luca", "role": "child", "ha_user_id": "", "color": "#F97316"},
]
USERS = [
    {"id": "u-mamma", "name": "Giulia", "group_ids": ["system-users"]},
    {"id": "u-marco", "name": "Marco", "group_ids": ["system-users"]},
    {"id": "u-sofia", "name": "Sofia", "group_ids": ["system-users"]},
    {"id": "u-rosa", "name": "Rosa", "group_ids": ["system-users"]},
]
LOCALES = {"it": "it-IT", "de": "de-DE", "en": "en-GB"}
# What the family wrote, in the language of the film (Italian -> German, English).
WORDS = {
    "Famiglia Rossi": ("Familie Rossi", "The Rossi family"),
    "Famiglia": ("Familie", "Family"),
    "Scuola": ("Schule", "School"),
    "Casa": ("Zuhause", "Home"),
    "Spesa": ("Einkauf", "Shopping"),
    "Rifiuti": ("Müll", "Rubbish"),
    "Dentista": ("Zahnarzt", "Dentist"),
    "Spesa grande": ("Großeinkauf", "Big shop"),
    "Cena dai nonni": ("Essen bei Oma", "Dinner at Grandma's"),
    "Calcio": ("Fußball", "Football"),
    "Danza": ("Tanzen", "Dance"),
    "Verifica di storia": ("Geschichtstest", "History test"),
    "Gita al museo": ("Museumsausflug", "Museum trip"),
    "Ritiro carta": ("Papier", "Paper"),
    "Ritiro organico": ("Biomüll", "Food waste"),
    "Ritiro plastica": ("Gelbe Tonne", "Recycling"),
    "Organico": ("Biomüll", "Food waste"),
    "Indifferenziato": ("Restmüll", "General waste"),
    "Latte": ("Milch", "Milk"),
    "Pane": ("Brot", "Bread"),
    "Mele": ("Äpfel", "Apples"),
    "Uova": ("Eier", "Eggs"),
    "Vacanze scolastiche": ("Schulferien", "School holidays"),
    "Compleanno di Luca": ("Lucas Geburtstag", "Luca's birthday"),
    "Merenda con Sofia": ("Kuchen mit Sofia", "Snack with Sofia"),
    "Nonna Rosa": ("Oma Rosa", "Grandma Rosa"),
    "Pediatra": ("Kinderarzt", "Doctor"),
    "Nuoto": ("Schwimmen", "Swimming"),
    "Riunione a scuola": ("Elternabend", "Parents' evening"),
    "Mattina": ("Frühschicht", "Early shift"),
    "Notte": ("Nachtschicht", "Night shift"),
    "cucina": ("kueche", "kitchen"),
    "soggiorno": ("wohnzimmer", "living_room"),
    "Turni": ("Schichtplan", "Shift table"),
    "Palestra": ("Fitnessstudio", "Gym"),
    "Assicurazione casa": ("Hausratversicherung", "Home insurance"),
    "Telefoni Esempio": ("Telefon Beispiel", "Example Phones"),
    "Via Esempio 1\n39100 Bolzano": ("Musterweg 1\n10115 Berlin", "1 Example Road\nLondon"),
    "Via Prova 9\n20100 Milano": ("Beispielallee 9\n80331 München", "9 Sample Street\nLeeds"),
}


def say(text: str, lang: str) -> str:
    return text if lang == "it" else WORDS[text][0 if lang == "de" else 1]


def strange(lang: str) -> list[str]:
    """The family's Italian words, that a film in another language must not show."""
    return [text for text in WORDS if say(text, lang) != text]


_ui: dict[str, dict[str, list[str]]] = {}


def ui_words(browser: Browser, lang: str) -> dict[str, list[str]]:
    """The panel's Italian texts -> the same ones in a language (one text may have two)."""
    if lang not in _ui:
        page = browser.new_page()
        for script in ("i18n.js", "expenses.js"):
            page.add_script_tag(path=ROOT / "addon" / "app" / "static" / script)
        pairs = page.evaluate(
            """lang => { const I = window.FH_I18N, all = [];
                for (const [table, read] of [['ui', I.t], ['form', I.f]]) {
                  I.setLang('it');
                  const keys = I.keys(table), from = keys.map(read);
                  I.setLang(lang);
                  keys.forEach((key, i) => all.push([from[i], read(key)]));
                }
                const at = ['it', 'de', 'en'].indexOf(lang);
                Object.values(FHExpenses.words()).forEach(w => all.push([w[0], w[at]]));
                return all.filter(p => p.every(t => typeof t === 'string')); }""",
            lang,
        )
        page.close()
        found: dict[str, list[str]] = {}
        for italian, text in pairs:
            if text not in found.setdefault(italian, []):
                found[italian].append(text)
        _ui[lang] = found
    return _ui[lang]


# What the photo of the shift table says: the days of this month, the hour it starts, the shift.
SHIFTS = [(n, 6, "Mattina") for n in (1, 2, 3, 11, 12, 13, 21, 22, 23)] + [
    (n, 22, "Notte") for n in (6, 7, 8, 16, 17, 18, 26, 27)
]


def day(offset: int) -> date:
    return date.today() + timedelta(days=offset)


def at(offset: int, hour: int, minute: int = 0) -> str:
    return datetime.combine(day(offset), time(hour, minute)).astimezone().isoformat()


def next_tuesday() -> date:
    return day((1 - date.today().weekday()) % 7 or 7)


class RossiHome(fake_ha.FakeHA):
    """The fake Home Assistant of the tests, with the Rossi family in it."""

    def __init__(self, lang: str = "it") -> None:
        super().__init__(calendars=True)
        self.lang = self.ha_language = lang

        def w(text: str) -> str:
            return say(text, lang)

        assert self.expenses is not None
        self.expenses.lang = lang
        self.expenses.land = {"it": "IT", "de": "DE", "en": "GB"}[lang]
        self.manual = {"rules": [], "extra": [], "skip": [], "moves": []}
        self.saved_manual = []
        self.echos = [f"media_player.{w('cucina')}", f"media_player.{w('soggiorno')}"]
        self.waste_types = [dict(t) for t in default_waste_types(lang)]
        self.waste_styles = {t["id"]: t["color"] for t in self.waste_types}
        self.notify_services = ["mobile_app_giulia", "mobile_app_marco", "alexa_media"]
        self.config["family"].update(family_name=w("Famiglia Rossi"), language=lang)
        for category in self.config["categories"]:
            category["name"] = w(category["name"])
        self.config["screen"] = {"theme": "light"}
        self.config["persons"] = copy.deepcopy(PEOPLE)
        self.config["persons"][0].update(phone_notify="mobile_app_giulia", alexa_notify="")
        for state in self.states:
            name = state["attributes"]["friendly_name"]
            state["attributes"]["friendly_name"] = w(name) if name in WORDS else name
            if "persons" in state["attributes"]:
                state["attributes"]["persons"] = copy.deepcopy(PEOPLE)
        family, school = self.events[fake_ha.FAMILY], self.events[fake_ha.SCHOOL]

        def add(where: list[dict[str, Any]], title: str, start: str, end: str, who: str) -> None:
            where.append(fake_ha.stored_event(w(title), start, end, who))

        add(family, "Dentista", at(0, 15), at(0, 16), "marco")
        add(family, "Spesa grande", at(1, 10), at(1, 11, 30), "giulia,marco")
        add(family, "Cena dai nonni", at(2, 19), at(2, 21, 30), "giulia,marco,sofia,luca")
        add(family, "Calcio", at(3, 16), at(3, 17, 30), "luca")
        add(family, "Danza", at(4, 16, 30), at(4, 17, 30), "sofia")
        add(school, "Verifica di storia", at(1, 8), at(1, 9), "sofia")
        add(school, "Gita al museo", at(3, 8), at(3, 13), "luca")
        self.events[fake_ha.WASTE] = [
            fake_ha.stored_event(w(title), day(n).isoformat(), day(n + 1).isoformat())
            for title, n in (("Ritiro carta", 1), ("Ritiro organico", 3), ("Ritiro plastica", 5))
        ]
        self.config["sources"]["calendar_styles"] = {
            fake_ha.WASTE: {"color": "#64748B", "type": "rifiuti"}
        }
        self.todo_items = {
            fake_ha.SHOP: [
                {"uid": "latte", "summary": w("Latte"), "status": "needs_action"},
                {"uid": "pane", "summary": w("Pane"), "status": "needs_action"},
                {"uid": "mele", "summary": w("Mele"), "status": "completed"},
            ]
        }

    def shift_types(self) -> list[dict[str, str]]:
        return [
            {
                "id": name.lower(),
                "name": say(name, self.lang),
                "start": start,
                "end": end,
                "category": "famiglia",
            }
            for name, start, end in (("Mattina", "06:00", "14:00"), ("Notte", "22:00", "06:00"))
        ]

    async def _save_config(self, ws: Any, msg: dict[str, Any]) -> None:
        await super()._save_config(ws, msg)
        # The calendars keep their entities whatever their name is, as in Home Assistant.
        for state in self.states:
            kept = {"famiglia": fake_ha.FAMILY, "scuola": fake_ha.SCHOOL}.get(
                state["attributes"].get("category_id", "")
            )
            if kept is not None and state["entity_id"] != kept:
                self.events.pop(state["entity_id"], None)
                state["entity_id"] = kept

    async def _reply(self, ws: Any, msg_id: int, success: bool, result: Any, *rest: Any) -> None:
        # The table was photographed: Marco's shifts are read, and are in his calendar.
        if (
            self.photo_calls
            and self.photo_calls[-1].get("op") == "import"
            and not self.photo_history
        ):
            self.photo_history = [
                {
                    "id": "1",
                    "at": at(0, 9),
                    "status": "done",
                    "person": "marco",
                    "months": [date.today().strftime("%Y-%m")],
                    "days": len(SHIFTS),
                    "doubts": 0,
                }
            ]
            for number, hour, name in SHIFTS:
                start = datetime.combine(date.today().replace(day=number), time(hour)).astimezone()
                end = start + timedelta(hours=8)
                event = fake_ha.stored_event(
                    say(name, self.lang), start.isoformat(), end.isoformat(), "marco"
                )
                self.events[fake_ha.FAMILY].append(event | {"shift_id": name.lower()})
        if isinstance(result, dict) and {"schedule", "types"} <= set(
            result
        ):  # the pickups made by hand
            types = [t | {"label": say(t["label"], self.lang)} for t in result["types"]]
            result = result | {"types": types}
        await super()._reply(ws, msg_id, success, result, *rest)

    async def _ics(self, ws: Any, msg: dict[str, Any]) -> None:
        await super()._ics(ws, msg)
        if msg["type"] != "family_hub/ics/add":
            return
        for source, calendar in self.ics.items():
            calendar.update(updated=at(0, 8), source="link")
            self.events[f"calendar.family_hub_ext_{source}"] = [
                fake_ha.stored_event(
                    say("Vacanze scolastiche", self.lang), day(2).isoformat(), day(5).isoformat()
                )
            ]


@contextlib.contextmanager
def panel(
    browser: Browser, shape: str = "panel", lang: str = "it"
) -> Iterator[tuple[RossiHome, Page, Stack]]:
    """The panel of the Rossi family, open and ready."""
    users, fake_ha.USERS = fake_ha.USERS, USERS
    stack = Stack(calendars=True)
    stack.fake = home = RossiHome(lang)
    stack.start()
    context = _context(browser, shape, lang)
    context.set_extra_http_headers({"X-Remote-User-Id": "u-mamma"})
    # Links out of the panel (Google, Home Assistant) are never followed while filming.
    context.route(lambda url: "127.0.0.1" not in url, lambda route: route.abort())
    page = context.new_page()
    try:
        page.goto(f"{stack.url}/?lang={lang}")
        expect(page.locator("body[data-ready='1']")).to_be_attached(timeout=10000)
        page.wait_for_timeout(700)
        yield home, page, stack
    finally:
        context.close()
        stack.stop()
        fake_ha.USERS = users


def _context(browser: Browser, shape: str, lang: str) -> BrowserContext:
    size = SHAPES[shape]
    context = browser.new_context(
        viewport={"width": size.css[0], "height": size.css[1]},
        device_scale_factor=size.dpr,
        locale=LOCALES[lang],
        timezone_id=ZONE,
        color_scheme="light",
        reduced_motion="reduce",
        has_touch=True,
        user_agent=ANDROID if shape == "phone" else None,
        service_workers="block",
    )
    morning = datetime.combine(date.today(), time(9, 5)).astimezone()
    context.clock.install(time=morning)
    context.clock.resume()
    return context


# Turning notifications on needs the browser's own service, which does not exist here.
PUSH = """
const registration = { pushManager: {
  subscribe: () => Promise.resolve({ toJSON: () => ({ endpoint: 'https://push.example.org/1' }) }),
  getSubscription: () => Promise.resolve(null) } };
Object.defineProperty(navigator, 'serviceWorker', { value: {
  ready: Promise.resolve(registration), register: () => Promise.resolve(registration),
  getRegistration: () => Promise.resolve(registration),
  addEventListener() {}, controller: null } });
// The headless Chromium of the workflow refuses notifications whatever the context grants.
let allowed = 'default';
Object.defineProperty(window.Notification, 'permission', { get: () => allowed });
window.Notification.requestPermission = () => Promise.resolve(allowed = 'granted');
"""


# "Scatta foto" on a PC opens the webcam: here it looks at a printed shift table. Invented names.
WEBCAM = """
([title, month, rows]) => {
  const table = document.createElement('canvas'); table.width = 1280; table.height = 720;
  const pen = table.getContext('2d');
  const draw = () => {
    pen.fillStyle = '#7c6a58'; pen.fillRect(0, 0, 1280, 720);
    pen.save(); pen.translate(640, 360); pen.rotate(-0.018); pen.translate(-640, -360);
    pen.fillStyle = '#fbfbf7'; pen.fillRect(60, 40, 1160, 640);
    pen.fillStyle = '#111827'; pen.textBaseline = 'middle';
    pen.font = '700 38px sans-serif'; pen.textAlign = 'left';
    pen.fillText(title + ' · ' + month, 100, 95);
    pen.textAlign = 'center'; pen.strokeStyle = '#64748b'; pen.lineWidth = 2;
    rows.forEach((row, r) => row.forEach((cell, c) => {
      const x = c ? 330 + (c - 1) * 61 : 100, y = 150 + r * 84, w = c ? 61 : 230;
      pen.fillStyle = r === 2 ? '#fef3c7' : r ? '#ffffff' : '#e2e8f0';
      pen.fillRect(x, y, w, 84); pen.strokeRect(x, y, w, 84);
      pen.fillStyle = '#111827'; pen.font = (r && c ? '' : '700 ') + '28px sans-serif';
      pen.fillText(cell, x + w / 2, y + 44); }));
    pen.restore(); };
  draw(); setInterval(draw, 200);
  Object.defineProperty(navigator, 'mediaDevices', { value: {
    enumerateDevices: () => Promise.resolve([{ kind: 'videoinput' }]),
    getUserMedia: () => Promise.resolve(table.captureStream(5)) } });
}
"""


def set_webcam(page: Page, lang: str) -> None:
    letters = {"it": "MN", "de": "FN", "en": "EN"}[lang]
    marks = {n: letters[0 if name == "Mattina" else 1] for n, _hour, name in SHIFTS}
    days = range(1, 15)
    rows = [["", *(str(n) for n in days)]]
    for move, name in ((4, "L. Verdi"), (0, "M. Rossi"), (7, "A. Bianchi"), (2, "P. Neri")):
        rows.append([name, *(marks.get((n + move - 1) % 27 + 1, "–") for n in days)])
    page.evaluate(WEBCAM, [say("Turni", lang), date.today().strftime("%m/%Y"), rows])


class Phone:
    """The web app on grandma Rosa's phone. ``active``: an adult confirmed it already."""

    def __init__(self, browser: Browser, active: bool, lang: str = "it") -> None:
        self.lang = lang
        self.active = active
        self.offline = False
        self.push = active
        self.events: list[dict[str, Any]] = [
            self.event(say("Danza", lang), 1, 16, 17, "sofia"),
            self.event(say("Compleanno di Luca", lang), 2, 16, 19, "luca"),
            self.event(say("Calcio", lang), 4, 16, 18, "luca"),
        ]
        self.context = _context(browser, "phone", lang)
        self.context.add_init_script(PUSH)
        self.context.route("**/*", self._answer)
        self.page = self.context.new_page()

    @staticmethod
    def event(title: str, offset: int, start: int, end: int, person: str) -> dict[str, Any]:
        return {
            "id": uuid.uuid4().hex,
            "title": title,
            "start": at(offset, start),
            "end": at(offset, end),
            "all_day": False,
            "persons": [person],
            "category": "famiglia",
            "location": "",
            "note": "",
            "mine": False,
        }

    def open(self) -> None:
        self.page.goto(f"{PHONE_HOST}{GUEST}#i={'R' * 43}")
        self.page.wait_for_timeout(500)
        if self.active:
            self.page.locator("#install-continue").click()

    def set_offline(self, offline: bool) -> None:
        self.offline = offline
        self.context.set_offline(offline)

    def me(self) -> dict[str, Any]:
        if not self.active:
            return {"status": "pending"}
        return {
            "status": "active",
            "name": say("Nonna Rosa", self.lang),
            "permission": "add",
            "approval": "direct",
            "notify": True,
            "push": self.push,
            "vapid": "B" + "A" * 86,
            "mode": "simple",
            "lists": [],
            "features": {"calendar": True, "reminders": True},
            "externals": [],
            "language": self.lang,
            "theme": "light",
            "first_weekday": "monday",
            "time_format": "24h",
            "week_from_today": True,
            "has_shifts": False,
            "persons": [p for p in PEOPLE if p["role"] == "child"],
            "categories": [
                {"id": "famiglia", "name": say("Famiglia", self.lang), "color": "#3B82F6"}
            ],
        }

    def _answer(self, route: Route) -> None:
        url, method = route.request.url.split("#")[0], route.request.method
        if self.offline or not url.startswith(PHONE_HOST + GUEST):
            route.abort()
            return
        path = url[len(PHONE_HOST + GUEST) :].split("?")[0]
        if not path.startswith("api/"):
            file = GUEST_WWW / (path or "index.html")
            kind = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
            if file.suffix == ".js":
                kind = "text/javascript"
            route.fulfill(body=file.read_bytes(), content_type=kind)
            return
        answer: dict[str, Any] = {}
        if path == "api/activate":
            answer = {"token": "x" * 43, "status": "pending"}
        elif path == "api/me":
            answer = self.me()
        elif path == "api/push":
            self.push = True
            answer = {"push": True}
        elif path == "api/events" and method == "GET":
            answer = {"events": self.events}
        elif path == "api/events":
            sent = json.loads(route.request.post_data or "{}")
            item = self.event(sent["title"], 0, 9, 10, sent["person"])
            for key in ("start", "end"):
                moment = datetime.fromisoformat(f"{sent['date']}T{sent[key]}").astimezone()
                item[key] = moment.isoformat()
            item["mine"] = True
            self.events.append(item)
            answer = {"event": item}
        route.fulfill(status=200, body=json.dumps(answer), content_type="application/json")

    def close(self) -> None:
        self.context.close()
