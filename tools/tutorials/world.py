"""The invented family the videos show: "Famiglia Rossi", its Home Assistant and its phone.

Nothing here comes from a real home. The panel is the add-on's real server talking to the fake
Home Assistant of the tests; the phone is the real web app, with its answers written here.
"""

from __future__ import annotations

import contextlib
import copy
import json
import mimetypes
import sys
import uuid
from collections.abc import Iterator
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, BrowserContext, Page, Route, expect

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "addon"))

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
ECHOS = ["media_player.cucina", "media_player.soggiorno"]


def day(offset: int) -> date:
    return date.today() + timedelta(days=offset)


def at(offset: int, hour: int, minute: int = 0) -> str:
    return datetime.combine(day(offset), time(hour, minute)).astimezone().isoformat()


def next_tuesday() -> date:
    return day((1 - date.today().weekday()) % 7 or 7)


class RossiHome(fake_ha.FakeHA):
    """The fake Home Assistant of the tests, with the Rossi family in it."""

    def __init__(self) -> None:
        super().__init__(calendars=True)
        self.manual = {"rules": [], "extra": [], "skip": [], "moves": []}
        self.saved_manual = []
        self.echos = list(ECHOS)
        self.notify_services = ["mobile_app_giulia", "mobile_app_marco", "alexa_media"]
        self.config["family"].update(family_name="Famiglia Rossi", language="it")
        self.config["screen"] = {"theme": "light"}
        self.config["persons"] = copy.deepcopy(PEOPLE)
        self.config["persons"][0].update(phone_notify="mobile_app_giulia", alexa_notify="")
        for state in self.states:
            if "persons" in state["attributes"]:
                state["attributes"]["persons"] = copy.deepcopy(PEOPLE)
        family, school = self.events[fake_ha.FAMILY], self.events[fake_ha.SCHOOL]

        def add(where: list[dict[str, Any]], title: str, start: str, end: str, who: str) -> None:
            where.append(fake_ha.stored_event(title, start, end, who))

        add(family, "Dentista", at(0, 15), at(0, 16), "marco")
        add(family, "Spesa grande", at(1, 10), at(1, 11, 30), "giulia,marco")
        add(family, "Cena dai nonni", at(2, 19), at(2, 21, 30), "giulia,marco,sofia,luca")
        add(family, "Calcio", at(3, 16), at(3, 17, 30), "luca")
        add(family, "Danza", at(4, 16, 30), at(4, 17, 30), "sofia")
        add(school, "Verifica di storia", at(1, 8), at(1, 9), "sofia")
        add(school, "Gita al museo", at(3, 8), at(3, 13), "luca")
        self.events[fake_ha.WASTE] = [
            fake_ha.stored_event(title, day(n).isoformat(), day(n + 1).isoformat())
            for title, n in (("Ritiro carta", 1), ("Ritiro organico", 3), ("Ritiro plastica", 5))
        ]
        self.config["sources"]["calendar_styles"] = {
            fake_ha.WASTE: {"color": "#64748B", "type": "rifiuti"}
        }
        self.todo_items = {
            fake_ha.SHOP: [
                {"uid": "latte", "summary": "Latte", "status": "needs_action"},
                {"uid": "pane", "summary": "Pane", "status": "needs_action"},
                {"uid": "mele", "summary": "Mele", "status": "completed"},
            ]
        }

    async def _ics(self, ws: Any, msg: dict[str, Any]) -> None:
        await super()._ics(ws, msg)
        if msg["type"] != "family_hub/ics/add":
            return
        for source, calendar in self.ics.items():
            calendar.update(updated=at(0, 8), source="link")
            self.events[f"calendar.family_hub_ext_{source}"] = [
                fake_ha.stored_event("Vacanze scolastiche", day(2).isoformat(), day(5).isoformat())
            ]


@contextlib.contextmanager
def panel(browser: Browser, shape: str = "panel") -> Iterator[tuple[RossiHome, Page, Stack]]:
    """The panel of the Rossi family, open and ready."""
    users, fake_ha.USERS = fake_ha.USERS, USERS
    stack = Stack(calendars=True)
    stack.fake = home = RossiHome()
    stack.start()
    context = _context(browser, shape)
    context.set_extra_http_headers({"X-Remote-User-Id": "u-mamma"})
    # Links out of the panel (Google, Home Assistant) are never followed while filming.
    context.route(lambda url: "127.0.0.1" not in url, lambda route: route.abort())
    page = context.new_page()
    try:
        page.goto(f"{stack.url}/?lang=it")
        expect(page.locator("body[data-ready='1']")).to_be_attached(timeout=10000)
        page.wait_for_timeout(700)
        yield home, page, stack
    finally:
        context.close()
        stack.stop()
        fake_ha.USERS = users


def _context(browser: Browser, shape: str) -> BrowserContext:
    size = SHAPES[shape]
    context = browser.new_context(
        viewport={"width": size.css[0], "height": size.css[1]},
        device_scale_factor=size.dpr,
        locale="it-IT",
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


class Phone:
    """The web app on grandma Rosa's phone. ``active``: an adult confirmed it already."""

    def __init__(self, browser: Browser, active: bool) -> None:
        self.active = active
        self.offline = False
        self.push = active
        self.events: list[dict[str, Any]] = [
            self.event("Danza", 1, 16, 17, "sofia"),
            self.event("Compleanno di Luca", 2, 16, 19, "luca"),
            self.event("Calcio", 4, 16, 18, "luca"),
        ]
        self.context = _context(browser, "phone")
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
            "name": "Nonna Rosa",
            "permission": "add",
            "approval": "direct",
            "notify": True,
            "push": self.push,
            "vapid": "B" + "A" * 86,
            "mode": "simple",
            "lists": [],
            "features": {"calendar": True, "reminders": True},
            "externals": [],
            "language": "it",
            "theme": "light",
            "first_weekday": "monday",
            "time_format": "24h",
            "week_from_today": True,
            "has_shifts": False,
            "persons": [p for p in PEOPLE if p["role"] == "child"],
            "categories": [{"id": "famiglia", "name": "Famiglia", "color": "#3B82F6"}],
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
