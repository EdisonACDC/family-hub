"""A small stand-in for Home Assistant's WebSocket API, for tests.

It implements only what the add-on uses: the auth handshake, get_states, subscribe_events,
subscribe_entities, calendar/event/subscribe, unsubscribe_events and call_service for
family_hub actions. Calls are recorded so tests can check what the add-on asked for.
"""

from __future__ import annotations

import copy
import time
import uuid
from typing import Any

from aiohttp import WSMsgType, web
from app.waste import default_waste_types

from tests.fake_expenses import ExpenseError, FakeExpenses

TOKEN = "test-token"
# The config entry of the fake Family Hub: its calendars' unique ids start with it, as the
# integration's do ("<entry>_<category>" and "<entry>_ext_<source>").
ENTRY_ID = "fake-entry"

# Who is who in the fake family. ``ha_user_id`` links a Home Assistant user to a person.
PERSONS = [
    {"id": "sofia", "name": "Sofia", "role": "child", "ha_user_id": "u-sofia", "color": "#E91E63"},
    {"id": "mamma", "name": "Mamma", "role": "adult", "ha_user_id": "u-mamma", "color": "#2563EB"},
    {
        "id": "ospite",
        "name": "Ospite",
        "role": "guest",
        "ha_user_id": "u-guest",
        "color": "#607D8B",
    },
]

FAMILY = "calendar.family_hub_famiglia"
SCHOOL = "calendar.family_hub_scuola"


def calendar_state(entity_id: str, name: str, category_id: str) -> dict[str, Any]:
    return {
        "entity_id": entity_id,
        "state": "off",
        "attributes": {
            "friendly_name": name,
            "category_id": category_id,
            "persons": copy.deepcopy(PERSONS),
        },
    }


def notify_text(data: dict[str, Any]) -> str:
    """As the integration shows an event's own channels: "phone,alexa|all|80", or ""."""
    channels = data.get("channels")
    if channels is None:
        return ""
    volume = data.get("alexa_volume")
    return "|".join(
        [
            ",".join(channels),
            str(data.get("alexa_target") or ""),
            "" if volume is None else str(volume),
            str(data.get("phone_sound") or ""),
        ]
    )


def ha_serialized(event: dict[str, Any]) -> dict[str, Any]:
    """An event as Home Assistant sends it on the calendar subscription. Its serializer
    (event_dict_factory) writes every value that is not a date as text, so a boolean arrives as
    "True" or "False", and a None is left out. Only all_day stays a real boolean."""
    out: dict[str, Any] = {}
    for key, value in event.items():
        if value is None:
            continue
        if key == "all_day" or isinstance(value, str):
            out[key] = value
        else:
            out[key] = str(value)
    return out


def stored_event(
    summary: str, start: str, end: str, person_ids: str = "", record_id: str | None = None
) -> dict[str, Any]:
    return {
        "summary": summary,
        "start": start,
        "end": end,
        "description": "",
        "location": "",
        "person_ids": person_ids,
        "record_id": record_id or uuid.uuid4().hex,
        # What the appointment is now: a change sends back the one it read (as the integration).
        "version": uuid.uuid4().hex[:12],
        "shift_id": "",
        "notify": "",
        # The integration always sends these (as False or "" when they are not set).
        "private": False,
        "chosen": False,
        "series": "",
    }


ADMIN_USER = "u-admin"
USERS = [
    {"id": "u-mamma", "name": "Mamma", "group_ids": ["system-users"]},
    {"id": "u-sofia", "name": "Sofia", "group_ids": ["system-users"]},
    {"id": "u-guest", "name": "Ospite", "group_ids": ["system-users"]},
    {"id": "u-stranger", "name": "Altro", "group_ids": ["system-users"]},
    {"id": ADMIN_USER, "name": "Admin", "group_ids": ["system-admin"]},
]


SHOP = "todo.spesa"
WASTE = "calendar.rifiuti"
WEATHER = "weather.home"


def weather_forecast() -> list[dict[str, Any]]:
    """Daily forecast: today and the next four days (today has the high and low)."""
    from datetime import date, timedelta

    today = date.today()
    return [
        {
            "datetime": f"{(today + timedelta(days=i)).isoformat()}T12:00:00+01:00",
            "condition": "cloudy" if i == 0 else "sunny",
            "temperature": 8.0 - i,
            "templow": 2.0 - i,
        }
        for i in range(5)
    ]


def external_states() -> list[dict[str, Any]]:
    return [
        {
            "entity_id": WEATHER,
            "state": "cloudy",
            "attributes": {"friendly_name": "Casa", "temperature": 5, "temperature_unit": "°C"},
        },
        {"entity_id": SHOP, "state": "2", "attributes": {"friendly_name": "Spesa"}},
        {"entity_id": WASTE, "state": "off", "attributes": {"friendly_name": "Rifiuti"}},
    ]


def default_config(configured: bool) -> dict[str, Any]:
    """What family_hub/config/get returns. A new install has no persons, as in the integration."""
    return {
        "configured": configured,
        "family": {
            "family_name": "Esempio",
            "language": "it",
            "first_weekday": "monday",
            "time_format": "24h",
            "country": "",
            "region": "",
        },
        "screen": {"theme": "auto"},
        "shifts": {},
        "sources": {
            "todo": [SHOP] if configured else [],
            "calendars": [WASTE] if configured else [],
            "weather": [WEATHER] if configured else [],
        },
        "persons": [
            {
                "id": p["id"],
                "name": p["name"],
                "color": "#2563EB",
                "role": p["role"],
                "ha_user_id": p["ha_user_id"],
            }
            for p in (PERSONS if configured else [])
        ],
        "categories": [
            {"id": "famiglia", "name": "Famiglia", "color": "#3B82F6"},
            {"id": "scuola", "name": "Scuola", "color": "#10B981"},
        ],
        "reminders": {
            "offsets": [30, 10],
            "channels": ["phone", "tablet"],
            "quiet_start": "22:00",
            "quiet_end": "07:00",
            "snooze_minutes": 10,
            "tts_entity": None,
            "morning_summary": "07:00",
            "evening_summary": "20:00",
            "all_day_reminder": "19:00",
        },
    }


# Notification services in the fake: phones, and the Alexa Media announcement service.
NOTIFY_SERVICES = ["mobile_app_sofia", "mobile_app_mamma", "alexa_media"]
# Echo speakers: media players of the alexa_media platform, as the entity registry lists them.
ECHO_SPEAKERS = ["media_player.kueche", "media_player.wohnzimmer"]


WASTE_KINDS = {
    "restmuell": {"label": "Indifferenziato", "icon": "trash", "color": "#374151"},
    "bio": {"label": "Bio", "icon": "leaf", "color": "#8B5A2B"},
    "papier": {"label": "Papier", "icon": "paper", "color": "#2563EB"},
    "gelb": {"label": "Gelber Sack", "icon": "bag", "color": "#EAB308"},
    "glas": {"label": "Glas", "icon": "bottle", "color": "#16A34A"},
}


class FakeHA:
    # The integration version the fake answers with; a test changes it to make a mismatch.
    integration_version = "0.14.0b1"
    ha_language = "it"
    # Set to False to act as if the integration is not installed (the command is unknown).
    integration_installed = True
    config_refused_until: float = 0.0
    manual: dict = {"rules": [], "extra": [], "skip": [], "moves": []}
    saved_manual: list = []
    configured = True

    def __init__(self, calendars: bool = True) -> None:
        self.calls: list[dict[str, Any]] = []
        self.photo_calls: list[dict[str, Any]] = []
        # "Spese di casa": the integration's own code. None: an integration without it.
        self.expenses: FakeExpenses | None = FakeExpenses(lambda: self.config["persons"])
        self.photo_history: list[dict[str, Any]] = []
        self.photo_entities = [{"entity_id": "ai_task.x", "name": "X"}]
        self.photo_entity = "ai_task.x"
        self.photo_persons: dict[str, dict[str, Any]] = {}
        self.photo_default: dict[str, str] | None = None
        self.photo_test: list[str] = []  # what the state says, one after the other
        self.notify_saves: list[dict[str, Any]] = []
        self.notify_tests: list[dict[str, Any]] = []
        # External calendars (ICS): id -> the calendar as the integration keeps it.
        self.ics: dict[str, dict[str, Any]] = {}
        self.waste_types: list[dict[str, str]] = [dict(t) for t in default_waste_types("it")]
        self.waste_styles: dict[str, str] = {t["id"]: t["color"] for t in self.waste_types}
        # Dashboards (url_path -> configuration); None is the default dashboard.
        self.dashboards: dict[str | None, dict[str, Any]] = {None: {"views": []}}
        self.notify_services: list[str] = list(NOTIFY_SERVICES)
        self.echos: list[str] = list(ECHO_SPEAKERS)
        self.config: dict[str, Any] = default_config(configured=calendars)
        self.states: list[dict[str, Any]] = [
            {"entity_id": "light.kitchen", "state": "on", "attributes": {"friendly_name": "Luce"}},
            *external_states(),
        ]
        self.todo_items: dict[str, list[dict[str, Any]]] = {
            SHOP: [
                {"uid": "latte", "summary": "Latte", "status": "needs_action"},
                {"uid": "pane", "summary": "Pane", "status": "completed"},
            ]
        }
        self.saved_configs: list[dict[str, Any]] = []
        self.shift_saves: list[dict[str, Any]] = []
        self.events: dict[str, list[dict[str, Any]]] = {}
        if calendars:
            self.states += [
                calendar_state(FAMILY, "Famiglia", "famiglia"),
                calendar_state(SCHOOL, "Scuola", "scuola"),
            ]
            self.events = {FAMILY: [], SCHOOL: []}
        self.events[WASTE] = [
            stored_event(
                "Ritiro indifferenziato", "2027-01-11T07:00:00+01:00", "2027-01-11T08:00:00+01:00"
            )
        ]
        # subscription id -> (socket, kind, filter)
        self._subs: dict[int, tuple[web.WebSocketResponse, str, Any]] = {}
        self._sockets: set[web.WebSocketResponse] = set()
        # Invites for the grandparents ("Condivisione"), as the integration describes them.
        self.guest: dict[str, Any] = {
            "invites": [],
            "devices": [],
            "pending": [],
            "log": [],
            "external_url": True,
            "has_url": True,
            "recipients": {"mode": "adults", "persons": []},
        }
        self.guest_calls: list[dict[str, Any]] = []
        self.app = web.Application()
        self.app.router.add_get("/api/websocket", self._handle)

    # ---- test helpers (call them on the fake's own loop) ----

    async def push_event(self, event_type: str, data: dict[str, Any]) -> None:
        for sub_id, (ws, kind, wanted) in list(self._subs.items()):
            if kind == "events" and wanted == event_type:
                await self._send_event(ws, sub_id, {"event_type": event_type, "data": data})

    async def push_entity_change(self, entity_id: str) -> None:
        change = {"c": {entity_id: {"+": {"s": "off", "a": {}}}}}
        for sub_id, (ws, kind, _) in list(self._subs.items()):
            if kind == "entities":
                await self._send_event(ws, sub_id, change)

    def _delete_scope(self, data: dict[str, Any]) -> None:
        """Delete one event; for a series of dates the range says which: "ALL" the whole series,
        "THISANDFUTURE" this date and the ones after it, as the integration does."""
        scope = data.get("recurrence_range") or ""
        target = next(
            (e for events in self.events.values() for e in events if e["record_id"] == data["uid"]),
            None,
        )
        gone = {data["uid"]}
        if target is not None and target.get("series") and scope in ("ALL", "THISANDFUTURE"):
            for events in self.events.values():
                for e in events:
                    if e.get("series") != target["series"]:
                        continue
                    if scope == "ALL" or e["start"] >= target["start"]:
                        gone.add(e["record_id"])
        for events in self.events.values():
            events[:] = [e for e in events if e["record_id"] not in gone]

    def _replace_series_dates(self, data: dict[str, Any]) -> None:
        """Chosen dates changed for "all": the dates given replace the ones of the series (each
        with its own start and end), as the integration does."""
        for events in self.events.values():
            anchor = next((e for e in events if e["record_id"] == data["uid"]), None)
            if anchor is None or not anchor.get("series"):
                continue
            series = anchor["series"]
            events[:] = [e for e in events if e.get("series") != series]
            for slot in data["dates"]:
                record = copy.deepcopy(anchor)
                record.update(
                    record_id=uuid.uuid4().hex,
                    version=uuid.uuid4().hex[:12],
                    summary=data.get("summary", anchor["summary"]),
                    start=slot["start"],
                    end=slot.get("end", slot["start"]),
                )
                events.append(record)
            return

    async def add_event(
        self, entity_id: str, summary: str, start: str, end: str, person_ids: str = ""
    ) -> None:
        """Add an event as if another device had created it, then announce the change."""
        self.events[entity_id].append(stored_event(summary, start, end, person_ids))
        await self.push_entity_change(entity_id)

    async def guest_changed(self) -> None:
        await self.push_event("family_hub_guest_changed", {"entry_id": "fake"})

    async def _guest(self, ws: web.WebSocketResponse, msg: dict[str, Any]) -> None:
        """family_hub/guest/*: a small model of invites, devices and the approval queue."""
        command = msg["type"].rsplit("/", 1)[1]
        self.guest_calls.append(copy.deepcopy(msg))
        guest = self.guest
        if command == "invite_create":
            invite = msg["invite"]
            if not invite.get("persons") or not invite.get("categories"):
                await self._reply(ws, msg["id"], False, None, "invalid_persons", "invalid_persons")
                return
            item = {
                "id": uuid.uuid4().hex,
                "status": "open",
                "device_id": None,
                "created_at": "2026-11-15T09:00:00+00:00",
                "expires_at": "2026-11-22T09:00:00+00:00",
                "permission": "view",
                "approval": "approve",
                "notify": True,
                **invite,
            }
            guest["invites"].insert(0, item)
            guest["log"].insert(
                0,
                {
                    "at": item["created_at"],
                    "kind": "invite_created",
                    "name": item["name"],
                    "detail": "",
                },
            )
            await self._reply(
                ws,
                msg["id"],
                True,
                {
                    "id": item["id"],
                    "link": "https://casa.example.org/api/family_hub/guest/#i=" + "T" * 43,
                    "external_url": guest["external_url"],
                },
            )
            await self.guest_changed()
            return
        if command == "invite_revoke":
            for invite in guest["invites"]:
                if invite["id"] == msg["invite_id"]:
                    invite["status"] = "revoked"
        elif command == "device_confirm":
            for device in guest["devices"]:
                if device["id"] == msg["device_id"]:
                    device["status"] = "active" if msg["accept"] else "rejected"
        elif command == "device_update":
            for device in guest["devices"]:
                if device["id"] == msg["device_id"]:
                    device.update(msg["changes"])
        elif command == "device_disable":
            for device in guest["devices"]:
                if device["id"] == msg["device_id"]:
                    device["status"] = "disabled"
        elif command == "device_remove":
            gone = next((d for d in guest["devices"] if d["id"] == msg["device_id"]), None)
            guest["devices"] = [d for d in guest["devices"] if d["id"] != msg["device_id"]]
            if gone is not None:
                guest["invites"] = [i for i in guest["invites"] if i.get("device_id") != gone["id"]]
        elif command == "invite_delete":
            guest["invites"] = [i for i in guest["invites"] if i["id"] != msg["invite_id"]]
        elif command == "invite_cleanup":
            guest["invites"] = [
                i for i in guest["invites"] if i["status"] == "open" or i.get("in_use")
            ]
        elif command == "device_test_push":
            pass  # recorded in guest_calls
        elif command == "recipients_save":
            guest["recipients"] = dict(msg["recipients"])
        elif command == "device_replace":
            old = next(d for d in guest["devices"] if d["id"] == msg["device_id"])
            old["status"] = "disabled"
            item = {
                "id": uuid.uuid4().hex,
                "status": "open",
                "device_id": None,
                "created_at": "2026-11-15T10:00:00+00:00",
                "expires_at": "2026-11-22T10:00:00+00:00",
                "name": old["name"],
                "persons": old["persons"],
                "categories": old["categories"],
                "permission": old["permission"],
                "approval": old["approval"],
                "notify": old["notify"],
                "replaces": old["id"],
            }
            guest["invites"].insert(0, item)
            await self._reply(
                ws,
                msg["id"],
                True,
                {
                    **self._guest_view(),
                    "id": item["id"],
                    "link": "https://casa.example.org/api/family_hub/guest/#i=" + "R" * 43,
                    "external_url": True,
                },
            )
            await self.guest_changed()
            return
        elif command == "pending_decide":
            item = next((p for p in guest["pending"] if p["id"] == msg["pending_id"]), None)
            guest["pending"] = [p for p in guest["pending"] if p["id"] != msg["pending_id"]]
            if item is not None and msg["accept"]:
                changes = msg.get("changes") or {}
                day = changes.get("date", item["start"][:10])
                start = f"{day}T{changes.get('start', '16:00')}:00+01:00"
                end = f"{day}T{changes.get('end', '17:00')}:00+01:00"
                event = stored_event(changes.get("title", item["title"]), start, end, "sofia")
                event["added_by"] = item["device"]
                self.events[SCHOOL].append(event)
                await self.push_entity_change(SCHOOL)
        elif command != "list":
            await self._reply(ws, msg["id"], False, None, "unknown command")
            return
        await self._reply(ws, msg["id"], True, self._guest_view())
        if command != "list":
            await self.guest_changed()

    def _guest_view(self) -> dict[str, Any]:
        view = copy.deepcopy(self.guest)
        if any(d["status"] == "pending" for d in view["devices"]):
            view["attention"] = "devices"
        elif view["pending"]:
            view["attention"] = "approvals"
        else:
            view["attention"] = ""
        return view

    async def drop_connections(self) -> None:
        for ws in list(self._sockets):
            await ws.close()

    # ---- protocol ----

    async def _handle(self, request: web.Request) -> web.WebSocketResponse:
        ws = web.WebSocketResponse(heartbeat=30)
        await ws.prepare(request)
        self._sockets.add(ws)
        try:
            await ws.send_json({"type": "auth_required", "ha_version": "2026.11.0"})
            auth = await ws.receive_json()
            if auth.get("access_token") != TOKEN:
                await ws.send_json({"type": "auth_invalid", "message": "Invalid access token"})
                return ws
            await ws.send_json({"type": "auth_ok", "ha_version": "2026.11.0"})
            async for msg in ws:
                if msg.type != WSMsgType.TEXT:
                    break
                await self._command(ws, msg.json())
        finally:
            for sub_id in [s for s, (w, _, _) in self._subs.items() if w is ws]:
                del self._subs[sub_id]
            self._sockets.discard(ws)
        return ws

    async def _command(self, ws: web.WebSocketResponse, msg: dict[str, Any]) -> None:
        kind = msg["type"]
        msg_id = msg["id"]
        if kind == "subscribe_events":
            self._subs[msg_id] = (ws, "events", msg.get("event_type"))
            await self._reply(ws, msg_id, True, None)
        elif kind == "subscribe_entities":
            self._subs[msg_id] = (ws, "entities", msg.get("entity_ids", []))
            await self._reply(ws, msg_id, True, None)
            initial = {"a": {e: {"s": "off", "a": {}} for e in msg.get("entity_ids", [])}}
            await self._send_event(ws, msg_id, initial)
        elif kind == "weather/subscribe_forecast":
            self._subs[msg_id] = (ws, "forecast", msg["entity_id"])
            await self._reply(ws, msg_id, True, None)
            await self._send_event(ws, msg_id, {"forecast": weather_forecast()})
        elif kind == "calendar/event/subscribe":
            self._subs[msg_id] = (ws, "calendar", msg["entity_id"])
            await self._reply(ws, msg_id, True, None)
            # Like Home Assistant: only events that start within the requested days.
            first, last = msg["start"][:10], msg["end"][:10]
            events = [
                ha_serialized(e)
                for e in self.events.get(msg["entity_id"], [])
                if first <= e["start"][:10] < last
            ]
            await self._send_event(ws, msg_id, {"events": events})
        elif kind == "unsubscribe_events":
            self._subs.pop(msg["subscription"], None)
            await self._reply(ws, msg_id, True, None)
        elif kind == "family_hub/shifts/save":
            self.shift_saves.append(copy.deepcopy(msg))
            shifts = []
            for item in msg["shifts"]:
                shifts.append({**item, "id": item.get("id") or uuid.uuid4().hex[:8]})
            self.config["shifts"][msg["person"]] = shifts
            await self._reply(ws, msg_id, True, {"saved": True, "updated": 0})
        elif kind == "todo/item/list":
            await self._reply(
                ws,
                msg_id,
                True,
                {"items": copy.deepcopy(self.todo_items.get(msg["entity_id"], []))},
            )
        elif kind == "config/auth/list":
            await self._reply(ws, msg_id, True, copy.deepcopy(USERS))
        elif kind == "get_services":
            notify = {name: {} for name in self.notify_services}
            await self._reply(ws, msg_id, True, {"notify": notify})
        elif kind == "family_hub/manual_waste/get":
            await self._reply(
                ws,
                msg_id,
                True,
                {
                    "schedule": self.manual,
                    "types": [
                        {"id": "bio", "label": "Organico"},
                        {"id": "restmuell", "label": "Indifferenziato"},
                    ],
                },
            )
        elif kind == "family_hub/manual_waste/save":
            rules = msg.get("schedule", {}).get("rules", [])
            if any(rule.get("weekday") and rule.get("weekday") != "tue" for rule in rules):
                await self._reply(
                    ws, msg_id, False, None, error="weekday_mismatch", code="invalid_config"
                )
            else:
                self.manual = msg.get("schedule")
                self.saved_manual.append(self.manual)
                self._write_manual_pickups()
                await self._reply(ws, msg_id, True, {"schedule": self.manual})
        elif kind == "family_hub/info" and self.integration_installed:
            await self._reply(
                ws,
                msg_id,
                True,
                {
                    "version": self.integration_version,
                    "configured": self.configured,
                    "language": self.ha_language,
                },
            )
        elif kind == "family_hub/config/get":
            if time.monotonic() < self.config_refused_until:
                await self._reply(ws, msg_id, False, None, "not ready", "not_ready")
            else:
                await self._reply(ws, msg_id, True, copy.deepcopy(self.config))
        elif kind == "family_hub/shift_photo":
            self.photo_calls.append({k: v for k, v in msg.items() if k not in ("id", "type")})
            if msg.get("op") == "save" and "entity" in msg:
                self.photo_entity = msg["entity"]
            if msg.get("op") == "save" and msg.get("person") and "name" in msg:
                self.photo_persons[msg["person"]] = {"name": msg["name"], "ready": ""}
            await self._reply(
                ws,
                msg_id,
                True,
                {
                    "entity": self.photo_entity,
                    "default": copy.deepcopy(self.photo_default),
                    "test": {
                        "status": self.photo_test.pop(0)
                        if self.photo_test and msg.get("op") == "state"
                        else ""
                    },
                    "entities": copy.deepcopy(self.photo_entities),
                    "persons": copy.deepcopy(self.photo_persons),
                    "history": copy.deepcopy(self.photo_history),
                    "questions": [],
                },
            )
        elif kind == "family_hub/expenses" and self.expenses is not None:
            try:
                found = await self.expenses.run(msg["op"], msg.get("data"))
            except ExpenseError as err:
                await self._reply(ws, msg_id, False, None, err.code, err.code)
            else:
                await self._reply(ws, msg_id, True, copy.deepcopy(found))
        elif kind == "family_hub/config/save":
            await self._save_config(ws, msg)
        elif kind == "family_hub/notify/save":
            await self._save_notify(ws, msg)
        elif kind == "family_hub/shared/save":
            linked = {p.get("ha_user_id") for p in self.config["persons"]}
            self.config["shared_users"] = [u for u in msg["users"] if u not in linked]
            # Like the integration's reload: the calendars carry the shared users.
            for state in self.states:
                if state["entity_id"].startswith(CALENDAR_PREFIX):
                    state["attributes"]["shared_users"] = list(self.config["shared_users"])
            await self._reply(
                ws, msg_id, True, {"saved": True, "users": self.config["shared_users"]}
            )
        elif kind in (
            "family_hub/ics/list",
            "family_hub/ics/add",
            "family_hub/ics/update",
            "family_hub/ics/refresh",
            "family_hub/ics/replace",
            "family_hub/ics/remove",
            "family_hub/ics/styles",
            "family_hub/ics/waste_types",
        ):
            await self._ics(ws, msg)
        elif kind == "lovelace/dashboards/list":
            listed = [{"url_path": p, "mode": "storage"} for p in self.dashboards if p]
            await self._reply(ws, msg_id, True, listed)
        elif kind == "lovelace/config":
            config = self.dashboards.get(msg.get("url_path"))
            if config is None:
                await self._reply(ws, msg_id, False, None, "No config found.", "config_not_found")
            else:
                await self._reply(ws, msg_id, True, copy.deepcopy(config))
        elif kind == "family_hub/notify/test":
            await self._notify_test(ws, msg)
        elif kind == "config/entity_registry/list":
            entries = [
                {"entity_id": e, "platform": "alexa_media", "name": e.split(".")[1].title()}
                for e in self.echos
            ]
            entries.append({"entity_id": "light.kitchen", "platform": "hue", "name": None})
            entries.extend(self.hub_registry())
            await self._reply(ws, msg_id, True, entries)
        elif kind == "get_states":
            await self._reply(ws, msg_id, True, copy.deepcopy(self.states))
        elif kind == "call_service":
            await self._call_service(ws, msg)
        elif kind.startswith("family_hub/guest/"):
            await self._guest(ws, msg)
        else:
            await self._reply(ws, msg_id, False, None, "unknown command")

    async def _todo(self, data: dict[str, Any]) -> None:
        items = self.todo_items.setdefault(data["entity_id"], [])
        if self.calls[-1]["service"] == "add_item":
            items.append(
                {"uid": uuid.uuid4().hex[:8], "summary": data["item"], "status": "needs_action"}
            )
        elif self.calls[-1]["service"] == "update_item":
            for item in items:
                if item["uid"] == data["item"]:
                    item["status"] = data["status"]
        elif self.calls[-1]["service"] == "remove_item":
            items[:] = [i for i in items if i["uid"] not in data["item"]]

    async def _save_config(self, ws: web.WebSocketResponse, msg: dict[str, Any]) -> None:
        config = copy.deepcopy(msg["config"])
        if not config.get("family", {}).get("family_name"):
            await self._reply(ws, msg["id"], False, None, "family_name: required", "invalid_config")
            return
        # New categories get their id from the name, as the integration does.
        for category in config["categories"]:
            category.setdefault("id", category["name"].lower())
        for person in config["persons"]:
            person.setdefault("id", uuid.uuid4().hex[:8])
        shifts = config.get("shifts", self.config.get("shifts", {}))
        self.config = {**config, "shifts": shifts, "configured": True}
        self.saved_configs.append(copy.deepcopy(self.config))
        # Like the integration: calendars follow the categories, and persons go on each one.
        self.states = [s for s in self.states if not s["entity_id"].startswith(CALENDAR_PREFIX)]
        for category in config["categories"]:
            entity = f"calendar.family_hub_{category['name'].lower()}"
            self.states.append(
                {
                    "entity_id": entity,
                    "state": "off",
                    "attributes": {
                        "friendly_name": category["name"],
                        "category_name": category["name"],
                        "category_id": category["id"],
                        "persons": copy.deepcopy(config["persons"]),
                        "shared_users": list(config.get("shared_users", [])),
                    },
                }
            )
            self.events.setdefault(entity, [])
        await self._reply(ws, msg["id"], True, {"saved": True})

    async def _save_notify(self, ws: web.WebSocketResponse, msg: dict[str, Any]) -> None:
        """Like the integration: services must exist, and only the notification fields change."""
        self.notify_saves.append(copy.deepcopy(msg))
        persons = {p["id"]: p for p in self.config["persons"]}
        for person_id, changes in msg["persons"].items():
            if person_id not in persons:
                await self._reply(ws, msg["id"], False, None, "Unknown person", "not_found")
                return
            for key in ("phone_notify", "alexa_notify"):
                service = changes.get(key)
                if key == "phone_notify" and service and service not in self.notify_services:
                    await self._reply(ws, msg["id"], False, None, service, "unknown_service")
                    return
                if (
                    key == "alexa_notify"
                    and service not in (None, "", "all")
                    and service not in self.echos
                ):
                    await self._reply(ws, msg["id"], False, None, service, "unknown_service")
                    return
        for person_id, changes in msg["persons"].items():
            for key in (
                "phone_notify",
                "alexa_notify",
                "alexa_volume",
                "phone_sound",
                "channels",
                "quiet_start",
                "quiet_end",
                "ha_user_id",
            ):
                if key in changes and changes[key] not in (None, ""):
                    persons[person_id][key] = changes[key]
                elif key in changes:
                    persons[person_id].pop(key, None)
        await self._reply(ws, msg["id"], True, {"saved": True})

    def _write_manual_pickups(self) -> None:
        """The pickups made by hand become the calendar's events, as Home Assistant writes them: one
        all-day event per pickup, for the next year, titled with the type's label."""
        import datetime as _dt

        labels = {t["id"]: t["label"] for t in self.waste_types}
        step = {"weekly": 7, "biweekly": 14, "four_weeks": 28}
        pickups: list[tuple[str, _dt.date]] = []
        for rule in self.manual.get("rules", []):
            first = _dt.date.fromisoformat(rule["first"])
            days = step.get(rule["frequency"], 0)
            day = first
            while day <= first + _dt.timedelta(days=365):
                pickups.append((rule["type"], day))
                if days:
                    day += _dt.timedelta(days=days)
                else:
                    month = day.month % 12 + 1
                    year = day.year + (1 if day.month == 12 else 0)
                    day = day.replace(year=year, month=month, day=min(first.day, 28))
        entity = "calendar.family_hub_ext_manualwaste"
        self.states = [s for s in self.states if s["entity_id"] != entity]
        self.states.append(
            {
                "entity_id": entity,
                "state": "off",
                "attributes": {"friendly_name": "Ritiri a mano", "source_id": "manualwaste"},
            }
        )
        self.events[entity] = [
            stored_event(
                labels.get(kind, kind), day.isoformat(), (day + _dt.timedelta(days=1)).isoformat()
            )
            for kind, day in sorted(pickups, key=lambda item: item[1])
        ]

    async def _ics(self, ws: web.WebSocketResponse, msg: dict[str, Any]) -> None:
        """Like the integration's external calendar commands, for the add-on's tests."""
        kind, msg_id = msg["type"], msg["id"]
        if kind == "family_hub/ics/list":
            calendars = [dict(v, id=k) for k, v in self.ics.items()]
            if self.manual.get("rules") or self.manual.get("extra"):
                # The pickups made by hand, listed as the integration lists them.
                calendars.append(
                    {
                        "id": "manualwaste",
                        "name": "Ritiri a mano",
                        "type": "rifiuti",
                        "color": "#64748B",
                        "icon": "trash",
                        "persons": [],
                        "remind_at": "",
                        "morning_at": "",
                        "return_notice": False,
                        "source": "manual",
                        "url": "",
                        "updated": None,
                        "error": None,
                    }
                )
            await self._reply(
                ws,
                msg_id,
                True,
                {
                    "calendars": copy.deepcopy(calendars),
                    "waste_styles": dict(self.waste_styles),
                    "waste_types": copy.deepcopy(self.waste_types),
                    "waste_kinds": {
                        t["id"]: {"label": t["label"], "icon": t["icon"]} for t in self.waste_types
                    },
                },
            )
            return
        if kind == "family_hub/ics/styles":
            self.waste_styles.update(msg["styles"])
            await self._reply(ws, msg_id, True, {"saved": True})
            return
        if kind == "family_hub/ics/waste_types":
            types = msg["types"]
            if not types or any(not t.get("label") for t in types):
                await self._reply(ws, msg_id, False, None, "types[0].label: 1 to 30", "bad_type")
                return
            self.waste_types = [
                {**t, "id": t.get("id") or t["label"].lower()} for t in copy.deepcopy(types)
            ]
            self.waste_styles = {t["id"]: t["color"] for t in self.waste_types}
            await self._reply(ws, msg_id, True, {"saved": True, "types": self.waste_types})
            return
        if kind == "family_hub/ics/add":
            content = msg.get("content")
            if content is not None and "BEGIN:VCALENDAR" not in content:
                await self._reply(ws, msg_id, False, None, "invalid", "invalid_ics")
                return
            source_id = uuid.uuid4().hex[:8]
            calendar = dict(msg["calendar"])
            self.ics[source_id] = {**calendar, "url": msg.get("url", ""), "content": content or ""}
            entity = f"calendar.family_hub_ext_{source_id}"
            self.states.append(
                {
                    "entity_id": entity,
                    "state": "off",
                    "attributes": {"friendly_name": calendar["name"], "source_id": source_id},
                }
            )
            self.events[entity] = [
                stored_event(calendar["name"], "2026-11-09T00:00:00", "2026-11-10T00:00:00")
            ]
            await self._reply(ws, msg_id, True, {"id": source_id})
            return
        source_id = str(msg["calendar_id"])
        if source_id not in self.ics:
            await self._reply(ws, msg_id, False, None, "Unknown calendar", "not_found")
            return
        if kind == "family_hub/ics/remove":
            del self.ics[source_id]
            self.states = [
                s for s in self.states if s["entity_id"] != f"calendar.family_hub_ext_{source_id}"
            ]
            await self._reply(ws, msg_id, True, {"removed": True})
        elif kind == "family_hub/ics/update":
            self.ics[source_id].update(msg["calendar"])
            await self._reply(ws, msg_id, True, {"saved": True})
        elif kind == "family_hub/ics/refresh":
            await self._reply(ws, msg_id, True, {"id": source_id, "error": None})
        else:
            self.ics[source_id]["content"] = msg["content"]
            await self._reply(ws, msg_id, True, {"saved": True})

    def hub_registry(self) -> list[dict[str, Any]]:
        """The entity registry entries of Family Hub's calendars, as Home Assistant lists them:
        the platform and the unique id, whatever the entity id is."""
        found = []
        for state in self.states:
            attributes = state.get("attributes", {})
            if "category_id" in attributes:
                unique = f"{ENTRY_ID}_{attributes['category_id']}"
            elif "source_id" in attributes:
                unique = f"{ENTRY_ID}_ext_{attributes['source_id']}"
            else:
                continue
            found.append(
                {
                    "entity_id": state["entity_id"],
                    "platform": DOMAIN,
                    "unique_id": unique,
                    "config_entry_id": ENTRY_ID,
                }
            )
        return found

    def rename_calendar(self, old: str, new: str) -> None:
        """What a family does by hand: the entity id changes, the calendar stays the same."""
        for state in self.states:
            if state["entity_id"] == old:
                state["entity_id"] = new
        if old in self.events:
            self.events[new] = self.events.pop(old)

    async def _notify_test(self, ws: web.WebSocketResponse, msg: dict[str, Any]) -> None:
        """Like the integration's test message: the person's chosen service only."""
        self.notify_tests.append(copy.deepcopy(msg))
        person = next((p for p in self.config["persons"] if p["id"] == msg["person"]), None)
        if person is None:
            await self._reply(ws, msg["id"], False, None, "Unknown person", "not_found")
            return
        if msg["kind"] == "phone":
            chosen = [person.get("phone_notify")] if person.get("phone_notify") else []
            chosen = [s for s in chosen if s in self.notify_services]
        else:
            # The speaker on the screen when one is sent, else the saved one (as the integration).
            choice = msg["alexa_notify"] if "alexa_notify" in msg else person.get("alexa_notify")
            choice = choice or ""
            speakers = self.echos if choice == "all" else [choice]
            chosen = [s for s in speakers if s in self.echos] if choice else []
        if not chosen:
            await self._reply(ws, msg["id"], False, None, "No service chosen", "no_service")
            return
        self.calls.append({"domain": "notify", "service": msg["kind"], "data": {"to": chosen}})
        await self._reply(ws, msg["id"], True, {"sent": len(chosen)})

    async def _call_service(self, ws: web.WebSocketResponse, msg: dict[str, Any]) -> None:
        domain, service = msg["domain"], msg["service"]
        data = msg.get("service_data", {})
        if domain == "notify" and service not in self.notify_services:
            await self._reply(ws, msg["id"], False, None, "Service not found", "not_found")
            return
        self.calls.append({"domain": domain, "service": service, "data": data})
        if domain == DOMAIN and service == "add_event":
            # The calendar of the category, found by its id (its entity id may be renamed).
            entity = next(
                (
                    s["entity_id"]
                    for s in self.states
                    if s.get("attributes", {}).get("category_id") == data["category"]
                ),
                f"calendar.family_hub_{data['category']}",
            )
            person_ids = ",".join(data.get("persons", []))
            shift_id = data.get("shift_id", "")
            extra = {"shift_id": shift_id, "notify": notify_text(data)}
            # Chosen dates (0.11.0b1): one event per date, each with its own start and end.
            for slot in data.get("dates") or [
                {"start": data["start"], "end": data.get("end", data["start"])}
            ]:
                self.events.setdefault(entity, []).append(
                    stored_event(
                        data["summary"], slot["start"], slot.get("end", slot["start"]), person_ids
                    )
                    | extra
                )
            await self.push_entity_change(entity)
        if domain == DOMAIN and service in ("update_event", "delete_event") and "version" in data:
            current = next(
                (
                    e
                    for events in self.events.values()
                    for e in events
                    if e["record_id"] == data["uid"]
                ),
                None,
            )
            if current is not None and current.get("version") != data["version"]:
                await self._reply(
                    ws,
                    msg["id"],
                    False,
                    None,
                    "Validation error: event_changed: this appointment was changed by someone else",
                    "service_validation_error",
                )
                return
        if domain == DOMAIN and service == "update_event" and "dates" in data:
            self._replace_series_dates(data)
        if domain == DOMAIN and service == "update_event":
            for events in self.events.values():
                for event in events:
                    if event["record_id"] == data["uid"]:
                        event["version"] = uuid.uuid4().hex[:12]
                        for key in ("summary", "start", "end"):
                            if key in data:
                                event[key] = data[key]
                        if "channels" in data:
                            event["notify"] = notify_text(data)
        if domain == "todo":
            await self._todo(data)
        if domain == DOMAIN and service == "delete_event":
            self._delete_scope(data)
            await self.push_entity_change(FAMILY)
        await self._reply(ws, msg["id"], True, {"context": {}, "response": None})

    async def _send_event(
        self, ws: web.WebSocketResponse, sub_id: int, event: dict[str, Any]
    ) -> None:
        await ws.send_json({"id": sub_id, "type": "event", "event": event})

    async def _reply(
        self,
        ws: web.WebSocketResponse,
        msg_id: int,
        success: bool,
        result: Any,
        error: str | None = None,
        code: str = "unknown_command",
    ) -> None:
        payload: dict[str, Any] = {"id": msg_id, "type": "result", "success": success}
        if success:
            payload["result"] = result
        else:
            payload["error"] = {"code": code, "message": error}
        await ws.send_json(payload)


DOMAIN = "family_hub"
CALENDAR_PREFIX = "calendar.family_hub_"
