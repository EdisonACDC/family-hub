"""Family Hub tablet UI: web server behind Ingress, relaying to Home Assistant.

Browser --(Ingress, WebSocket /ws)--> this server --(WebSocket, supervisor token)--> Home Assistant

- Only requests coming from the Ingress proxy are answered (anything else gets 403).
- The user is read from X-Remote-User-Id (set by Ingress) and mapped to a person's role.
- Only the calendars Family Hub made (found in the entity registry, whatever their entity ids are)
  and the sources the guide chose are subscribed to, and only family_hub actions are forwarded.
  Nothing is stored here.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
from collections.abc import Awaitable, Callable
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout, WSMsgType, web

from . import importer
from .access import (
    ADULT,
    CHILD,
    GUEST,
    PENDING_IDENTITY,
    Identity,
    can_change,
    can_see,
    can_write,
    identify,
)
from .ha_link import HAClient, HAError
from .notify import echo_speakers, phone_services, settings_of
from .version import ADDON_VERSION, same_version
from .waste import default_waste_types, type_of, types_from_trashcard

LOGGER = logging.getLogger(__name__)

# The languages the page has text for; anything else falls back to English.
SUPPORTED_LANGUAGES = ("it", "de", "en")

STATIC_DIR = Path(__file__).parent / "static"
MAX_ICS_BYTES = 5 * 1024 * 1024
SUMMARY_KEYS = (
    "morning_summary",
    "morning_summary_on",
    "evening_summary",
    "evening_summary_on",
    "summary_channels",
)
DOMAIN = "family_hub"
INGRESS_PEER_DEFAULT = "172.30.32.2"
USER_HEADER = "X-Remote-User-Id"
USER_COOKIE = "fh_user"
# The only actions the browser may call. Anything else is refused.
ALLOWED_SERVICES = frozenset(
    {"add_event", "update_event", "delete_event", "move_event", "snooze_reminder", "stop_reminder"}
)
# Actions that act on one existing event, so the event must belong to the user (children).
EVENT_SERVICES = frozenset(
    {"update_event", "delete_event", "move_event", "snooze_reminder", "stop_reminder"}
)
REMINDER_EVENTS = ("family_hub_reminder", "family_hub_reminder_closed")
# Fired by the integration when invites, devices or appointments waiting for approval change.
GUEST_EVENT = "family_hub_guest_changed"
# "Condivisione" (adults only): page op -> (integration command, fields and their types).
SHARE_OPS: dict[str, tuple[str, dict[str, type]]] = {
    "share_get": ("list", {}),
    "share_invite_create": ("invite_create", {"invite": dict}),
    "share_invite_revoke": ("invite_revoke", {"invite_id": str}),
    "share_device_confirm": ("device_confirm", {"device_id": str, "accept": bool}),
    "share_device_update": ("device_update", {"device_id": str, "changes": dict}),
    "share_device_disable": ("device_disable", {"device_id": str}),
    "share_device_remove": ("device_remove", {"device_id": str}),
    "share_pending_decide": ("pending_decide", {"pending_id": str, "accept": bool}),
    "share_invite_delete": ("invite_delete", {"invite_id": str}),
    "share_invite_cleanup": ("invite_cleanup", {}),
    "share_device_replace": ("device_replace", {"device_id": str}),
    "share_recipients_save": ("recipients_save", {"recipients": dict}),
    "share_device_test_push": ("device_test_push", {"device_id": str}),
}
SUPERVISOR_SELF = "http://supervisor/addons/self/info"
SYNC_SECONDS = 30
# The calendar of "Spese di casa", which only this page has.
EXPENSES_CALENDAR = "family_hub_expenses"
LOOKUP_YEARS = 3
# Shifts from a photo: what the screen may ask. The picture comes made smaller by the page, and
# Home Assistant's websocket takes 4 MB at most: this is about 3 MB of picture.
SHIFT_PHOTO_OPS = (
    "shift_photo_state",
    "shift_photo_save",
    "shift_photo_token",
    "shift_photo_import",
    "shift_photo_undo",
    "shift_photo_confirm",
    "shift_photo_answer",
    "shift_photo_test",
)
MAX_PHOTO_B64 = 3_800_000

Handler = Callable[[web.Request], Awaitable[web.StreamResponse]]


class Hub:
    settings_pending: bool = False
    """Connects browsers (sockets) to Home Assistant (one HAClient)."""

    def __init__(self, ha: HAClient) -> None:
        self.ha = ha
        self.browsers: dict[web.WebSocketResponse, str | None] = {}
        self._entity_sub: int | None = None
        self._entity_ids: frozenset[str] = frozenset()
        self._tasks: set[asyncio.Task[None]] = set()
        # Invites for the grandparents: their event is followed only once a family uses them,
        # so without invites the add-on talks to Home Assistant exactly as before.
        self._guest_sub: int | None = None
        self._guests_in_use = False
        ha.on_connection = self.on_ha_connection

    # ---- connection and subscriptions ----

    async def on_ha_connection(self, connected: bool) -> None:
        self._entity_sub = None
        self._entity_ids = frozenset()
        if connected:
            for event_type in REMINDER_EVENTS:
                await self.ha.subscribe("subscribe_events", self.on_reminder, event_type=event_type)
            self._guest_sub = None
            if self._guests_in_use:
                await self.follow_guests()
            await self.sync_entities()
        await self.broadcast({"type": "connection", "connected": connected})
        if connected:
            await self.broadcast_settings()
        # Who each browser is depends on Home Assistant: tell every browser again.
        for ws, user in list(self.browsers.items()):
            await self.send_identity(ws, user)

    def schedule_resync(self) -> None:
        """Calendars created by the guide appear after the entry reloads: subscribe to them soon."""
        task = asyncio.create_task(self._resync_soon())
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _resync_soon(self) -> None:
        await asyncio.sleep(2)
        with contextlib.suppress(HAError):
            await self.sync_entities()

    async def sync_entities(self) -> None:
        """Subscribe to the family calendars and the external sources the guide chose, and
        nothing else. The list is kept current."""
        ids = frozenset(await self.watched_ids())
        if ids == self._entity_ids and self._entity_sub is not None:
            return
        if self._entity_sub is not None:
            await self.ha.unsubscribe(self._entity_sub)
            self._entity_sub = None
        if ids:
            self._entity_sub = await self.ha.subscribe(
                "subscribe_entities", self.on_entities, entity_ids=sorted(ids)
            )
        self._entity_ids = ids

    async def on_entities(self, event: dict[str, Any]) -> None:
        changed = [*event.get("c", {}), *event.get("r", [])]
        for entity_id in changed:
            if entity_id in self._entity_ids:
                await self.broadcast({"type": "state_changed", "entity_id": entity_id})

    async def on_reminder(self, event: dict[str, Any]) -> None:
        event_type = event.get("event_type")
        if event_type not in REMINDER_EVENTS:
            return
        data = event.get("data", {})
        message = {"type": "event", "event_type": event_type, "data": data}
        for ws, user in list(self.browsers.items()):
            identity = await self.identity_for(user)
            if identity.role == CHILD:
                owners = await self.owner_ids(str(data.get("uid", "")))
                if owners is None or not can_see(identity, owners):
                    continue
            elif identity.role not in ("adult", "shared"):
                continue  # guests get no popups: they cannot act on them
            await self._send(ws, message)

    async def on_guest_change(self, event: dict[str, Any]) -> None:
        """Invites, devices or waiting appointments changed: adults' pages read them again."""
        if event.get("event_type") != GUEST_EVENT:
            return
        for ws, user in list(self.browsers.items()):
            if (await self.identity_for(user)).role == ADULT:
                await self._send(ws, {"type": "guest_changed"})

    async def follow_guests(self) -> None:
        """Follow the integration's guest event (once per connection)."""
        self._guests_in_use = True
        if self._guest_sub is None and self.ha.connected:
            self._guest_sub = await self.ha.subscribe(
                "subscribe_events", self.on_guest_change, event_type=GUEST_EVENT
            )
            # A tapped notification on an adult's phone opens Family Hub: tell the integration
            # where this app is in Home Assistant.
            panel = await own_panel()
            if panel:
                with contextlib.suppress(HAError):
                    await self.ha.call("family_hub/guest/panel", path=panel)

    async def share_op(self, identity: Identity, op: str, request: dict[str, Any]) -> Any:
        """Invites for the grandparents. Adults only; the integration checks everything again."""
        if identity.role != ADULT:
            raise PermissionError(op)
        command, fields = SHARE_OPS[op]
        payload: dict[str, Any] = {}
        for name, kind in fields.items():
            value = request.get(name)
            # A missing field is a bad request (not "not found"); bool is not taken for int.
            if not isinstance(value, kind):
                raise TypeError(name)
            payload[name] = value
        if op == "share_device_remove" and isinstance(request.get("keep_shifts"), bool):
            payload["keep_shifts"] = request["keep_shifts"]
        if op == "share_pending_decide" and request.get("changes") is not None:
            if not isinstance(request["changes"], dict):
                raise TypeError("changes")
            payload["changes"] = request["changes"]
        result = await self.ha.call(f"family_hub/guest/{command}", **payload)
        if op != "share_get" or (
            isinstance(result, dict) and (result.get("invites") or result.get("devices"))
        ):
            await self.follow_guests()
        return result

    async def broadcast(self, message: dict[str, Any]) -> None:
        for ws in list(self.browsers):
            await self._send(ws, message)

    async def _send(self, ws: web.WebSocketResponse, message: dict[str, Any]) -> None:
        try:
            await ws.send_json(message)
        except ConnectionError:
            self.browsers.pop(ws, None)

    # ---- Home Assistant reads ----

    async def _states(self) -> list[dict[str, Any]]:
        return list(await self.ha.call("get_states"))

    async def status(self) -> dict[str, Any]:
        """What is missing or out of date, so the page can say it. ``problem`` is None when all is
        well; "not_installed" (no integration answers), "not_configured" (no family yet), or
        "version" (the integration and the add-on are different versions)."""
        try:
            info = await self.ha.call("family_hub/info")
        except HAError:
            return {"addon": ADDON_VERSION, "integration": None, "problem": "not_installed"}
        integration = str(info.get("version") or "")
        problem: str | None = None
        if not info.get("configured"):
            problem = "not_configured"
        elif not same_version(integration, ADDON_VERSION):
            problem = "version"
        return {"addon": ADDON_VERSION, "integration": integration, "problem": problem}

    async def hub_calendars(self) -> dict[str, dict[str, str]]:
        """The calendars Family Hub made, by entity id, read from the entity registry.

        A calendar is recognised by its registry entry (the platform, and the unique id that starts
        with the entry's id), never by its entity id: Home Assistant may put the area or the device
        in front of it, and the family may rename it. ``kind`` is "category" (a family calendar) or
        "external" (an ICS file or link); ``source_id`` is the category's or the source's id.
        Raises HAError when Home Assistant cannot be asked."""
        entries = await self.ha.call("config/entity_registry/list")
        found: dict[str, dict[str, str]] = {}
        for entry in entries:
            entity_id = str(entry.get("entity_id", ""))
            if entry.get("platform") != "family_hub" or not entity_id.startswith("calendar."):
                continue
            owner = str(entry.get("config_entry_id") or "")
            unique = str(entry.get("unique_id") or "")
            if not owner or not unique.startswith(f"{owner}_"):
                continue
            rest = unique[len(owner) + 1 :]
            if rest.startswith("ext_"):
                found[entity_id] = {"kind": "external", "source_id": rest[len("ext_") :]}
            else:
                found[entity_id] = {"kind": "category", "source_id": rest}
        return found

    async def calendar_styles(self) -> dict[str, dict[str, str]]:
        """Name, type and colour the family gave the calendars of Home Assistant."""
        try:
            config = await self.ha.call("family_hub/config/get")
        except HAError:
            return {}
        return dict(config.get("sources", {}).get("calendar_styles", {}))

    async def sources(self) -> dict[str, list[str]]:
        """The external entities the guide chose: {"todo": [...], "calendars": [...]}."""
        try:
            config = await self.ha.call("family_hub/config/get")
        except HAError:
            return {"todo": [], "calendars": [], "weather": []}
        chosen = config.get("sources", {})
        return {
            "todo": list(chosen.get("todo", [])),
            "calendars": list(chosen.get("calendars", [])),
            "weather": list(chosen.get("weather", [])),
        }

    async def watched_ids(self) -> list[str]:
        sources = await self.sources()
        family = [c["entity_id"] for c in await self.family_calendars()]
        hub = await self.hub_calendars()
        ext = [entity_id for entity_id, item in hub.items() if item["kind"] == "external"]
        return sorted({*family, *sources["todo"], *sources["calendars"], *sources["weather"], *ext})

    async def family_calendars(self) -> list[dict[str, Any]]:
        hub = await self.hub_calendars()
        found = []
        for state in await self._states():
            entity_id = state["entity_id"]
            if hub.get(entity_id, {}).get("kind") != "category":
                continue
            attributes = state.get("attributes", {})
            found.append(
                {
                    "entity_id": entity_id,
                    # The family's own name for the category: Home Assistant's friendly name
                    # may carry the device's name too.
                    "name": attributes.get("category_name")
                    or attributes.get("friendly_name", entity_id),
                    "category_id": attributes.get("category_id", ""),
                    "external": False,
                    "persons": list(attributes.get("persons", [])),
                    "shared_users": list(attributes.get("shared_users", [])),
                }
            )
        return found

    async def calendars(self) -> list[dict[str, Any]]:
        """Family calendars, then the external calendars the guide chose (read only)."""
        found = await self.family_calendars()
        external = (await self.sources())["calendars"]
        styles = await self.calendar_styles()
        # The colours of the rubbish kinds apply to every rubbish calendar: ICS and Home Assistant.
        info = await self.ics_info()
        names = {
            s["entity_id"]: s.get("attributes", {}).get("friendly_name")
            for s in await self._states()
        }
        for entity_id in external:
            style = styles.get(entity_id, {})
            # The name the family chose, else the friendly name, else the entity id made readable.
            name = style.get("name") or names.get(entity_id) or readable_name(entity_id)
            found.append(
                {
                    "entity_id": entity_id,
                    "name": name,
                    "category_id": "",
                    "external": True,
                    "type": style.get("type", "altro"),
                    "color": style.get("color", "#64748B"),
                    "persons": [str(p) for p in style.get("persons", [])],
                    "waste_colors": info["waste_styles"],
                    "waste_types": info["waste_types"],
                }
            )
        # Calendars from ICS files or links (read only), recognised by the registry.
        hub = await self.hub_calendars()
        ics = {str(entry["id"]): entry for entry in info["calendars"]}
        for entity_id, item in hub.items():
            entry = ics.get(item["source_id"])
            if item["kind"] != "external" or entry is None or entity_id not in names:
                continue
            found.append(
                {
                    "entity_id": entity_id,
                    "name": entry["name"],
                    "category_id": "",
                    "external": True,
                    "type": entry.get("type", "altro"),
                    "color": entry.get("color", "#64748B"),
                    "persons": [str(p) for p in entry.get("persons", [])],
                    "waste_colors": info["waste_styles"],
                    "waste_types": info["waste_types"],
                }
            )
        return found

    async def ics_info(self) -> dict[str, Any]:
        """The external calendars Family Hub keeps, and the colour of each rubbish kind.
        Empty if Home Assistant cannot say."""
        # Without Home Assistant the defaults are English; with it, the integration answers.
        defaults = default_waste_types("en")
        try:
            result = await self.ha.call("family_hub/ics/list")
        except HAError:
            return {
                "calendars": [],
                "waste_styles": {t["id"]: t["color"] for t in defaults},
                "waste_types": defaults,
            }
        types = [dict(t) for t in result.get("waste_types") or defaults]
        styles = {t["id"]: t["color"] for t in types}
        styles.update({str(k): str(v) for k, v in dict(result.get("waste_styles", {})).items()})
        return {
            "calendars": list(result.get("calendars", [])),
            "waste_styles": styles,
            "waste_types": types,
        }

    # ---- external calendars (ICS): adults only ----

    async def ics_op(self, identity: Identity, op: str, request: dict[str, Any]) -> Any:
        """Add, change, refresh, replace and remove external calendars. Only adults; the
        integration checks the file and the link, and keeps nothing that is not valid."""
        if identity.role != ADULT:
            raise PermissionError(op)
        if op == "ics_list":
            return await self.ha.call("family_hub/ics/list")
        if op == "ics_styles":
            return await self.ha.call("family_hub/ics/styles", styles=dict(request["styles"]))
        if op == "ics_waste_types":
            types = request["types"]
            if not isinstance(types, list):
                raise TypeError("types must be a list")
            return await self.ha.call("family_hub/ics/waste_types", types=types)
        if op == "trashcard_import":
            return {"types": await self.trashcard_types()}
        if op == "ics_remove":
            result = await self.ha.call(
                "family_hub/ics/remove", calendar_id=str(request["calendar_id"])
            )
        elif op == "ics_refresh":
            result = await self.ha.call(
                "family_hub/ics/refresh", calendar_id=str(request["calendar_id"])
            )
        else:
            if (
                op in ("ics_add", "ics_replace")
                and "content" in request
                and (len(str(request["content"]).encode("utf-8")) > MAX_ICS_BYTES)
            ):
                raise HAError("too large", "too_large")
            if op == "ics_add":
                payload: dict[str, Any] = {"calendar": dict(request["calendar"])}
                if "url" in request:
                    payload["url"] = str(request["url"])
                if "content" in request:
                    payload["content"] = str(request["content"])
                result = await self.ha.call("family_hub/ics/add", **payload)
            elif op == "ics_update":
                result = await self.ha.call(
                    "family_hub/ics/update",
                    calendar_id=str(request["calendar_id"]),
                    calendar=dict(request["calendar"]),
                )
            else:
                result = await self.ha.call(
                    "family_hub/ics/replace",
                    calendar_id=str(request["calendar_id"]),
                    content=str(request["content"]),
                )
        self.schedule_resync()
        return result

    async def trashcard_types(self) -> list[dict[str, str]]:
        """The rubbish types of a TrashCard on one of the dashboards, to propose them."""
        configs: list[Any] = []
        paths: list[str | None] = [None]
        try:
            dashboards = await self.ha.call("lovelace/dashboards/list")
            paths += [d.get("url_path") for d in dashboards if d.get("url_path")]
        except HAError:
            pass
        for path in paths:
            try:
                if path is None:
                    configs.append(await self.ha.call("lovelace/config"))
                else:
                    configs.append(await self.ha.call("lovelace/config", url_path=path))
            except HAError:
                continue  # a dashboard in YAML mode or without a configuration
        return types_from_trashcard(configs)

    async def candidate_entities(self) -> list[dict[str, str]]:
        """To-do lists and calendars (not Family Hub's own) that the guide may offer."""
        found = []
        hub = await self.hub_calendars()
        for state in await self._states():
            entity_id = state["entity_id"]
            domain = entity_id.split(".", 1)[0]
            if domain not in ("todo", "calendar", "weather") or entity_id in hub:
                continue
            found.append(
                {
                    "entity_id": entity_id,
                    "name": state.get("attributes", {}).get("friendly_name")
                    or readable_name(entity_id),
                    "domain": domain,
                }
            )
        return found

    # ---- shifts ----

    async def shifts_op(self, identity: Identity, op: str, request: dict[str, Any]) -> Any:
        """Shift models and the shift calendar. Adults handle everyone's shifts; a child only
        their own; a guest nothing."""
        if identity.role == GUEST:
            raise PermissionError(op)
        if op == "shifts":
            config = await self.ha.call("family_hub/config/get")
            shifts = config.get("shifts", {})
            persons = config.get("persons", [])
            if identity.role == CHILD:
                shifts = {k: v for k, v in shifts.items() if k == identity.person_id}
                persons = [p for p in persons if p["id"] == identity.person_id]
            return {
                "shifts": shifts,
                "categories": config.get("categories", []),
                "persons": [{"id": p["id"], "name": p["name"]} for p in persons],
                "time_format": config.get("family", {}).get("time_format", "24h"),
            }
        person = str(request["person"])
        if identity.role == CHILD and identity.person_id != person:
            raise PermissionError(op)
        if op == "shifts_save":
            return await self.save_shifts(request, person)
        return await self.apply_shift(identity, request, person)

    # ---- shifts from a photo ----

    async def shift_photo_op(self, identity: Identity, op: str, request: dict[str, Any]) -> Any:
        """Shifts read from a photo. Adults handle everyone's settings and the AI; a child only
        their own person's; a guest nothing. The secret address of a person is for adults."""
        if identity.role == GUEST or identity.role not in (ADULT, CHILD):
            raise PermissionError(op)
        child = identity.role == CHILD
        person = str(request["person"]) if request.get("person") else None
        if child:
            if identity.person_id is None or person not in (None, identity.person_id):
                raise PermissionError(op)
            person = identity.person_id
        payload: dict[str, Any] = {"op": op.removeprefix("shift_photo_")}
        if person is not None:
            payload["person"] = person
        kind = payload["op"]
        if kind == "state":
            result = await self.ha.call("family_hub/shift_photo", **payload)
            if child:
                for key in ("entity", "entities", "default", "test"):
                    result.pop(key, None)
            return result
        if kind == "test" and child:
            raise PermissionError(op)
        if kind == "test":
            return await self.ha.call("family_hub/shift_photo", **payload)
        if kind == "token":
            if child:
                raise PermissionError(op)
            payload["remove"] = bool(request.get("remove"))
        elif kind == "save":
            if "entity" in request:
                if child:
                    raise PermissionError(op)
                payload["entity"] = request["entity"]
            for key in ("name", "aliases", "auto"):
                if key in request:
                    payload[key] = request[key]
        elif kind == "import":
            image = request["image"]
            if not isinstance(image, str) or len(image) > MAX_PHOTO_B64:
                raise ValueError("image")
            payload.update(image=image, background=True, who=await self.person_name(person))
            for key in ("month", "year"):
                if request.get(key) is not None:
                    payload[key] = int(request[key])
        elif kind in ("undo", "confirm"):
            payload["item"] = str(request["item"])
        elif kind == "answer":
            payload.update(item=str(request["item"]), choice=str(request["choice"]))
        else:
            raise ValueError(op)
        return await self.ha.call("family_hub/shift_photo", **payload)

    async def person_name(self, person_id: str | None) -> str:
        config = await self.ha.call("family_hub/config/get")
        for person in config.get("persons", []):
            if person["id"] == person_id:
                return str(person["name"])
        return ""

    async def save_shifts(self, request: dict[str, Any], person: str) -> dict[str, Any]:
        """Save the models. When a time changed and events exist from tomorrow on, the first
        call answers with how many, so the tablet can ask; the second call says yes or no."""
        shifts = request["shifts"]
        if not isinstance(shifts, list):
            raise TypeError("shifts must be a list")
        apply_future = request.get("apply_future")
        config = await self.ha.call("family_hub/config/get")
        old = {s["id"]: s for s in config.get("shifts", {}).get(person, [])}
        changed = [
            s["id"]
            for s in shifts
            if isinstance(s, dict)
            and s.get("id") in old
            and _shift_fields(s) != _shift_fields(old[s["id"]])
        ]
        if changed and apply_future is None:
            count = len(await self.future_shift_events(person, changed))
            if count:
                return {"confirm": count}
        await self.ha.call(
            "family_hub/shifts/save",
            person=person,
            shifts=shifts,
            apply_future=bool(apply_future),
        )
        return {"saved": True}

    async def future_shift_events(self, person: str, shift_ids: list[str]) -> list[dict[str, Any]]:
        """Events from tomorrow on, made from the given models, for this person."""
        now = datetime.now()
        start = (now + timedelta(days=1)).strftime("%Y-%m-%d 00:00:00")
        end = (now + timedelta(days=365 * LOOKUP_YEARS)).strftime("%Y-%m-%d 00:00:00")
        found = []
        for calendar in await self.family_calendars():
            for raw in await self._events_of(calendar["entity_id"], start, end):
                if raw.get("shift_id") in shift_ids and person in _owners(raw):
                    found.append(raw)
        return found

    async def shift_events_on(self, person: str, day: str) -> list[dict[str, Any]]:
        """This person's shift events on one day."""
        start = f"{day} 00:00:00"
        end = (date.fromisoformat(day) + timedelta(days=1)).isoformat() + " 00:00:00"
        found = []
        for calendar in await self.family_calendars():
            for raw in await self._events_of(calendar["entity_id"], start, end):
                if raw.get("shift_id") and person in _owners(raw):
                    found.append(raw)
        return found

    async def apply_shift(
        self, identity: Identity, request: dict[str, Any], person: str
    ) -> dict[str, int]:
        """Put a shift on the chosen days (replacing this person's shift on each day), or
        take it off when no shift is given."""
        days = request["days"]
        if not isinstance(days, list) or not 1 <= len(days) <= 62:
            raise ValueError("days")
        days = sorted({str(d) for d in days})
        for day in days:
            date.fromisoformat(day)  # ValueError if not a date
        shift_id = str(request.get("shift_id") or "")
        shift = None
        if shift_id:
            config = await self.ha.call("family_hub/config/get")
            shift = next(
                (s for s in config.get("shifts", {}).get(person, []) if s["id"] == shift_id),
                None,
            )
            if shift is None:
                raise LookupError(shift_id)
        removed = inserted = 0
        for day in days:
            for raw in await self.shift_events_on(person, day):
                await self.ha.call(
                    "call_service",
                    domain=DOMAIN,
                    service="delete_event",
                    service_data={"uid": raw["record_id"]},
                )
                removed += 1
            if shift is not None:
                end_day = day
                if shift["end"] < shift["start"]:
                    end_day = (date.fromisoformat(day) + timedelta(days=1)).isoformat()
                await self.ha.call(
                    "call_service",
                    domain=DOMAIN,
                    service="add_event",
                    service_data={
                        "category": shift["category"],
                        "summary": shift["name"],
                        "start": f"{day} {shift['start']}:00",
                        "end": f"{end_day} {shift['end']}:00",
                        "persons": [person],
                        "shift_id": shift["id"],
                    },
                )
                inserted += 1
        return {"removed": removed, "inserted": inserted}

    async def todo_lists(self) -> list[dict[str, str]]:
        """The to-do lists the guide chose, with their names."""
        names = {
            s["entity_id"]: s.get("attributes", {}).get("friendly_name")
            for s in await self._states()
        }
        return [
            {"entity_id": entity_id, "name": names.get(entity_id) or readable_name(entity_id)}
            for entity_id in (await self.sources())["todo"]
        ]

    async def check_source(self, kind: str, entity_id: str) -> None:
        """Only the entities the guide chose may be read or changed from the tablet."""
        if entity_id not in (await self.sources())[kind]:
            raise PermissionError(entity_id)

    async def persons(self) -> list[dict[str, Any]]:
        calendars = await self.family_calendars()
        return list(calendars[0]["persons"]) if calendars else []

    async def settings_message(self, user_id: str | None = None) -> dict[str, Any] | None:
        """The page's settings from Home Assistant: theme, language, clock, first day of the week.
        The language is the family's, or for "Come Home Assistant" the language of the user who
        opened this page (their Home Assistant profile, else Home Assistant's).
        None while Home Assistant does not answer: the page keeps what it has, not a guess."""
        try:
            config = await self.ha.call("family_hub/config/get")
        except HAError:
            return None
        family = config.get("family") or {}
        screen = config.get("screen") or {}
        language = str(family.get("language") or "").lower()
        if language not in SUPPORTED_LANGUAGES:
            try:
                payload = {"user_id": user_id} if user_id else {}
                info = await self.ha.call("family_hub/info", **payload)
            except HAError:
                return None
            home = str(info.get("language") or "").split("-")[0].lower()
            language = home if home in SUPPORTED_LANGUAGES else "en"
        clock = str(family.get("time_format", "24h"))
        first = str(family.get("first_weekday", "monday"))
        week = screen.get("week_from_today", True)
        return {
            "type": "theme",
            "theme": str(screen.get("theme", "auto")),
            "language": language,
            "time_format": clock if clock in ("24h", "12h") else "24h",
            "first_weekday": first if first in ("monday", "sunday") else "monday",
            "week_from_today": week if isinstance(week, bool) else True,
        }

    async def broadcast_settings(self) -> None:
        """Send every browser its settings. While Home Assistant does not answer, nothing is sent;
        the retry loop keeps asking, so a wall tablet is put right without a reload."""
        # Each browser gets the language of the user in front of it, so a wall tablet and a phone
        # can show different languages when "Come Home Assistant" is chosen.
        pending = False
        for ws, user_id in list(self.browsers.items()):
            message = await self.settings_message(user_id)
            if message is None:
                pending = True
            else:
                await self._send(ws, message)
        self.settings_pending = pending

    async def admin_ids(self) -> set[str]:
        """Home Assistant users in the system-admin group."""
        users = await self.ha.call("config/auth/list")
        return {
            u["id"] for u in users if "system-admin" in u.get("group_ids", []) or u.get("is_owner")
        }

    async def user_name(self, user_id: str | None) -> str:
        """The name of the Home Assistant user in front of the screen, for the guest notice."""
        if not user_id or not self.ha.connected:
            return ""
        try:
            users = await self.ha.call("config/auth/list")
        except HAError:
            return ""
        for user in users:
            if user["id"] == user_id:
                return str(user.get("name") or "")
        return ""

    async def identity_for(self, user_id: str | None) -> Identity:
        """Who is in front of the screen.

        A person's Home Assistant user gives that person's role. A shared screen (a user listed
        as shared in the settings) acts as an adult for events and lists. Any other
        administrator of Home Assistant is an adult, linked to a person or not (so the family's
        own tablet, logged in as the admin, is never a guest). Everyone else is a guest."""
        if not self.ha.connected:
            return PENDING_IDENTITY
        try:
            calendars = await self.family_calendars()
            calendar = calendars[0] if calendars else {}
            persons = list(calendar.get("persons", []))
            shared = list(calendar.get("shared_users", []))
            linked = identify(user_id, persons, shared)
            if linked.role == ADULT:
                return linked
            # An administrator of Home Assistant always has an adult's permissions here (the
            # menu with Condivisione, the guide, the external calendars), whether or not it is
            # linked to a person, and whatever role that person has.
            if user_id and user_id in await self.admin_ids():
                return Identity(ADULT, linked.person_id)
            return linked
        except HAError:
            return PENDING_IDENTITY

    async def send_identity(self, ws: web.WebSocketResponse, user_id: str | None) -> None:
        """Tell one browser who it is. Sent on connect, and again when Home Assistant
        (re)connects or drops, so a tablet that started early is not left as a guest."""
        identity = await self.identity_for(user_id)
        await self._send(
            ws,
            {"type": "identity", **identity.as_dict(), "user_name": await self.user_name(user_id)},
        )

    async def weather(self) -> dict[str, Any] | None:
        """The weather entity the guide chose: its state now and the daily forecast.

        Read only, and everyone may read it (like the to-do lists the guide chose). The entity
        must be the one in the guide's sources; anything else is never read."""
        chosen = (await self.sources())["weather"]
        if not chosen:
            return None
        entity_id = chosen[0]
        state = next((s for s in await self._states() if s["entity_id"] == entity_id), None)
        if state is None:
            return None
        attributes = state.get("attributes", {})
        return {
            "entity_id": entity_id,
            "condition": str(state.get("state", "")),
            "temperature": attributes.get("temperature"),
            "unit": str(attributes.get("temperature_unit", "°C")),
            "forecast": await self._forecast_of(entity_id),
        }

    async def _forecast_of(self, entity_id: str) -> list[dict[str, Any]]:
        """The daily forecast, with a short subscription. Missing forecasts give an empty list."""
        future: asyncio.Future[list[dict[str, Any]]] = asyncio.get_running_loop().create_future()

        async def handler(event: dict[str, Any]) -> None:
            if not future.done():
                future.set_result(list(event.get("forecast", [])))

        try:
            sub = await self.ha.subscribe(
                "weather/subscribe_forecast", handler, entity_id=entity_id, forecast_type="daily"
            )
        except HAError:
            return []
        try:
            return await asyncio.wait_for(future, timeout=15)
        except TimeoutError:
            return []
        finally:
            await self.ha.unsubscribe(sub)

    async def _events_of(self, entity_id: str, start: str, end: str) -> list[dict[str, Any]]:
        """Read one calendar's events for a window with a short subscription."""
        future: asyncio.Future[list[dict[str, Any]]] = asyncio.get_running_loop().create_future()

        async def handler(event: dict[str, Any]) -> None:
            if not future.done():
                future.set_result(event.get("events", []))

        sub = await self.ha.subscribe(
            "calendar/event/subscribe", handler, entity_id=entity_id, start=start, end=end
        )
        try:
            return await asyncio.wait_for(future, timeout=15)
        finally:
            await self.ha.unsubscribe(sub)

    async def events(
        self, start: str, end: str, identity: Identity
    ) -> dict[str, list[dict[str, Any]]]:
        result: dict[str, list[dict[str, Any]]] = {}
        for calendar in await self.calendars():
            entity_id = calendar["entity_id"]
            try:
                result[entity_id] = await self._calendar_events(calendar, start, end, identity)
            except (HAError, KeyError, TypeError, ValueError, TimeoutError) as err:
                # One calendar that cannot be read must not empty the whole week.
                LOGGER.warning("Could not read the events of %s: %r", entity_id, err)
                result[entity_id] = []
        return result

    async def _expenses(self, identity: Identity, start: str, end: str) -> dict[str, Any] | None:
        """The dates of "Spese di casa", for an adult; None when the module is off or missing."""
        if identity.role != ADULT:
            return None
        try:
            found: dict[str, Any] = await self.ha.call(
                "family_hub/expenses", op="events", data={"start": start[:10], "end": end[:10]}
            )
        except HAError:
            return None
        return found

    async def expense_calendar(self, identity: Identity) -> list[dict[str, Any]]:
        """The calendar of the expenses: made here for the adults, never an entity of Home
        Assistant (which every user of it could read)."""
        today = datetime.now().strftime("%Y-%m-%d")
        found = await self._expenses(identity, today, today)
        if found is None:
            return []
        return [
            {
                "entity_id": EXPENSES_CALENDAR,
                "name": found["name"],
                "category_id": "",
                "external": True,
                "type": "spese",
                "persons": [],
                "shared_users": [],
            }
        ]

    async def expense_events(
        self, identity: Identity, start: str, end: str
    ) -> dict[str, list[dict[str, Any]]]:
        found = await self._expenses(identity, start, end)
        if found is None:
            return {}
        rows = []
        for row in found["events"]:
            day = datetime.strptime(row["date"], "%Y-%m-%d")
            rows.append(
                {
                    "summary": row["title"],
                    "start": row["date"],
                    "end": (day + timedelta(days=1)).strftime("%Y-%m-%d"),
                    "location": "",
                    "record_id": "",
                    "person_ids": [],
                    "external": True,
                    "calendar": found["name"],
                    "expense": row["item"],
                    "expense_kind": row["kind"],
                    "reminders": row.get("reminders", ""),
                }
            )
        return {EXPENSES_CALENDAR: rows}

    async def _calendar_events(
        self, calendar: dict[str, Any], start: str, end: str, identity: Identity
    ) -> list[dict[str, Any]]:
        """The events of one calendar that this person may see."""
        entity_id = calendar["entity_id"]
        visible: list[dict[str, Any]] = []
        if calendar["external"]:
            # External calendars are shown to everyone and never changed from here.
            # Rubbish pickups carry their kind, label, icon and colour, read from the title.
            for raw in await self._events_of(entity_id, start, end):
                item: dict[str, Any] = {
                    "summary": raw.get("summary", ""),
                    "start": raw.get("start", ""),
                    "end": raw.get("end", ""),
                    "location": raw.get("location", ""),
                    "record_id": "",
                    # The persons the calendar belongs to (calendar.mamma -> Mamma).
                    "person_ids": list(calendar.get("persons", [])),
                    "external": True,
                }
                if calendar.get("type") == "rifiuti":
                    # Shown as the type's label and icon ("Organico" with a flower).
                    types = calendar.get("waste_types") or default_waste_types("en")
                    kind = type_of(str(raw.get("summary", "")), types)
                    if kind is not None:
                        item["waste"] = kind["id"]
                        item["waste_label"] = kind["label"]
                        item["waste_icon"] = kind["icon"]
                        item["waste_color"] = calendar.get("waste_colors", {}).get(
                            kind["id"], kind["color"]
                        )
                visible.append(item)
            return visible
        for raw in await self._events_of(entity_id, start, end):
            owners = _owners(raw)
            if not can_see(identity, owners):
                continue
            visible.append(
                {
                    "summary": raw.get("summary", ""),
                    "start": raw.get("start", ""),
                    "end": raw.get("end", ""),
                    "location": raw.get("location", ""),
                    "record_id": raw.get("record_id", ""),
                    # What the appointment was when read: sent back with a change or a delete.
                    "version": raw.get("version") or "",
                    "person_ids": owners,
                    "shift_id": raw.get("shift_id", ""),
                    "description": raw.get("description") or "",
                    "reminder_offsets": raw.get("reminder_offsets", "default"),
                    # "Avvisa su": the event's own channels as text, "" for the persons' own.
                    "notify": raw.get("notify") or "",
                    # The repeat rule (RRULE); "" for an event that does not repeat.
                    "rrule": raw.get("rrule") or "",
                    # One of the chosen dates of an appointment (see chosen_dates).
                    "chosen": _flag(raw.get("chosen")),
                    "category_id": calendar.get("category_id", ""),
                    "calendar": calendar.get("name", ""),
                    # The guest who added it from the web app ("Nonna"), or "".
                    "added_by": raw.get("added_by") or "",
                    # Never shown to guests.
                    "private": _flag(raw.get("private")),
                }
            )
        return visible

    async def chosen_dates(self, identity: Identity, uid: str) -> list[dict[str, Any]]:
        """Every date of the series of chosen dates this event belongs to (for an edit of all)."""
        now = datetime.now()
        start = (now - timedelta(days=365 * LOOKUP_YEARS)).strftime("%Y-%m-%d 00:00:00")
        end = (now + timedelta(days=365 * LOOKUP_YEARS)).strftime("%Y-%m-%d 00:00:00")
        for calendar in await self.family_calendars():
            raws = await self._events_of(calendar["entity_id"], start, end)
            mine = next((raw for raw in raws if raw.get("record_id") == uid), None)
            if mine is None:
                continue
            if not _flag(mine.get("chosen")):
                raise ValueError("not_chosen_dates")
            if not can_change(identity, _owners(mine)):
                raise PermissionError("chosen_dates")
            return [
                {
                    "record_id": raw.get("record_id", ""),
                    "start": raw.get("start", ""),
                    "end": raw.get("end", ""),
                }
                for raw in raws
                if _flag(raw.get("chosen")) and raw.get("series") == mine.get("series")
            ]
        raise LookupError(uid)

    async def owner_ids(self, uid: str) -> list[str] | None:
        """The persons of one event, or None if the event does not exist."""
        if not uid:
            return None
        now = datetime.now()
        start = (now - timedelta(days=365 * LOOKUP_YEARS)).strftime("%Y-%m-%d 00:00:00")
        end = (now + timedelta(days=365 * LOOKUP_YEARS)).strftime("%Y-%m-%d 00:00:00")
        for calendar in await self.family_calendars():
            for raw in await self._events_of(calendar["entity_id"], start, end):
                if raw.get("record_id") == uid:
                    return _owners(raw)
        return None

    # ---- requests from browsers ----

    async def handle(self, request: dict[str, Any], user_id: str | None) -> dict[str, Any]:
        """Answer one request from a browser. Errors are returned, not raised."""
        op = request.get("op")
        identity = await self.identity_for(user_id)
        try:
            if op == "identity":
                return {"ok": True, "result": identity.as_dict()}
            if op == "calendars":
                found = await self.calendars()
                return {"ok": True, "result": [*found, *await self.expense_calendar(identity)]}
            if op == "status":
                return {"ok": True, "result": await self.status()}
            if op == "chosen_dates":
                uid = str(request.get("uid") or "")
                return {"ok": True, "result": await self.chosen_dates(identity, uid)}
            if op == "events":
                start, end = str(request["start"]), str(request["end"])
                events = await self.events(start, end, identity)
                return {
                    "ok": True,
                    "result": events | await self.expense_events(identity, start, end),
                }
            if op in ("manual_get", "manual_save"):
                identity = await self.identity_for(user_id)
                if identity.role != ADULT:
                    raise PermissionError(op)
                if op == "manual_get":
                    return {"ok": True, "result": await self.ha.call("family_hub/manual_waste/get")}
                schedule = request.get("schedule")
                if not isinstance(schedule, dict):
                    raise TypeError("schedule must be an object")
                # Home Assistant checks the pickups and refuses a schedule that cannot be used.
                result = await self.ha.call("family_hub/manual_waste/save", schedule=schedule)
                self.schedule_resync()
                return {"ok": True, "result": result}
            if op in ("config_get", "config_save"):
                identity = await self.identity_for(user_id)
                if identity.role != ADULT:
                    raise PermissionError(op)
                if op == "config_get":
                    return {"ok": True, "result": await self.ha.call("family_hub/config/get")}
                config = request.get("config")
                if not isinstance(config, dict):
                    raise TypeError("config must be an object")
                await self.ha.call("family_hub/config/save", config=config)
                self.schedule_resync()
                await self.broadcast_settings()
                return {"ok": True}
            if op == "expenses":
                # "Spese di casa": the adults only. Home Assistant checks every value.
                if identity.role != ADULT:
                    raise PermissionError(op)
                result = await self.ha.call(
                    "family_hub/expenses", op=str(request["do"]), data=dict(request["data"])
                )
                return {"ok": True, "result": result}
            if op == "service":
                await self.service(identity, str(request["service"]), request.get("data", {}))
                return {"ok": True}
            if op in ("shifts", "shifts_save", "shifts_apply"):
                return {"ok": True, "result": await self.shifts_op(identity, op, request)}
            if op in SHIFT_PHOTO_OPS:
                return {"ok": True, "result": await self.shift_photo_op(identity, op, request)}
            if op in (
                "ics_list",
                "ics_add",
                "ics_update",
                "ics_refresh",
                "ics_replace",
                "ics_remove",
                "ics_styles",
                "ics_waste_types",
                "trashcard_import",
            ):
                return {"ok": True, "result": await self.ics_op(identity, op, request)}
            if op in ("notify_get", "notify_save", "notify_test", "shared_save", "summary_save"):
                return {"ok": True, "result": await self.notify_op(identity, op, request)}
            if op in SHARE_OPS:
                return {"ok": True, "result": await self.share_op(identity, op, request)}
            if op == "weather":
                # Read only, for everyone: the screen shows the weather to guests too.
                return {"ok": True, "result": await self.weather()}
            if op == "todo_lists":
                return {"ok": True, "result": await self.todo_lists()}
            if op == "entities":
                if identity.role != ADULT:
                    raise PermissionError(op)
                return {"ok": True, "result": await self.candidate_entities()}
            if op in ("todo_items", "todo_add", "todo_update", "todo_remove"):
                return {"ok": True, "result": await self.todo(identity, op, request)}
            if op in ("import_sources", "import_preview", "import_run"):
                return {"ok": True, "result": await self.import_op(identity, op, request)}
            return {"ok": False, "error": "bad_request"}
        except PermissionError:
            return {"ok": False, "error": "forbidden"}
        except LookupError:
            return {"ok": False, "error": "not_found"}
        except HAError as err:
            # "error" is a code the guide translates; "detail" is HA's text, for logs.
            return {"ok": False, "error": err.code, "detail": str(err)}
        except (KeyError, ValueError, TypeError):
            return {"ok": False, "error": "bad_request"}

    # ---- notification settings ("Avvisi") ----

    async def notify_op(self, identity: Identity, op: str, request: dict[str, Any]) -> Any:
        """Who gets which notifications. Adults handle everyone's; each person their own;
        guests nothing. Home Assistant checks that the services exist when saving."""
        if identity.role == GUEST:
            raise PermissionError(op)
        if op == "notify_get":
            return await self.notify_settings(identity)
        if op == "notify_save":
            return await self.save_notify(identity, request)
        if op == "shared_save":
            return await self.save_shared(identity, request)
        if op == "summary_save":
            return await self.save_summary(identity, request)
        return await self.notify_test(identity, request)

    async def save_summary(self, identity: Identity, request: dict[str, Any]) -> dict[str, Any]:
        """The morning and evening summaries: times, switches and channels. Adults only."""
        if identity.role != ADULT:
            raise PermissionError("summary_save")
        reminders = request["reminders"]
        if not isinstance(reminders, dict):
            raise TypeError("reminders must be an object")
        result: dict[str, Any] = await self.ha.call("family_hub/summary/save", reminders=reminders)
        return result

    async def notify_settings(self, identity: Identity) -> dict[str, Any]:
        config = await self.ha.call("family_hub/config/get")
        persons = list(config.get("persons", []))
        if identity.role == CHILD:
            persons = [p for p in persons if p["id"] == identity.person_id]
        reminders = dict(config.get("reminders", {}))
        result: dict[str, Any] = {
            "persons": [settings_of(p) for p in persons],
            # The morning and evening summaries (adults change them; everyone reads).
            "summary": {key: reminders.get(key) for key in SUMMARY_KEYS},
            "services": {
                "phone": phone_services(await self.ha.call("get_services")),
                "alexa": echo_speakers(
                    await self.ha.call("config/entity_registry/list"),
                    await self.ha.call("get_states"),
                ),
            },
            "time_format": config.get("family", {}).get("time_format", "24h"),
        }
        if identity.role == ADULT:
            users = await self.ha.call("config/auth/list")
            result["users"] = [
                {"id": u["id"], "name": u.get("name") or u["id"]}
                for u in users
                if not u.get("system_generated")
            ]
            result["shared_users"] = list(config.get("shared_users", []))
        return result

    async def save_shared(self, identity: Identity, request: dict[str, Any]) -> dict[str, Any]:
        """Which Home Assistant users are shared screens. Only adults; the integration keeps
        only users that are not linked to a person."""
        if identity.role != ADULT:
            raise PermissionError("shared_save")
        users = [str(u) for u in request["users"]]
        result: dict[str, Any] = await self.ha.call("family_hub/shared/save", users=users)
        return result

    async def save_notify(self, identity: Identity, request: dict[str, Any]) -> dict[str, Any]:
        persons = request["persons"]
        if not isinstance(persons, dict):
            raise TypeError("persons must be an object")
        if identity.role == CHILD:
            # A child changes their own channels, services, volume and quiet hours, nothing else.
            if set(persons) - {identity.person_id}:
                raise PermissionError("notify_save")
            if any("ha_user_id" in changes for changes in persons.values()):
                raise PermissionError("notify_save")
        await self.ha.call("family_hub/notify/save", persons=persons)
        self.schedule_resync()
        return {"saved": True}

    async def notify_test(self, identity: Identity, request: dict[str, Any]) -> dict[str, Any]:
        """Ask the integration for a test message to this person's chosen services only.
        It answers no_service when none is chosen or the chosen one no longer exists."""
        person_id = str(request["person"])
        if identity.role == CHILD and identity.person_id != person_id:
            raise PermissionError("notify_test")
        # What is on the screen may differ from what is saved: the test uses the screen's values.
        extra = {key: request[key] for key in ("alexa_notify", "alexa_volume") if key in request}
        result: dict[str, Any] = await self.ha.call(
            "family_hub/notify/test", person=person_id, kind=str(request["kind"]), **extra
        )
        return result

    async def todo(self, identity: Identity, op: str, request: dict[str, Any]) -> Any:
        """To-do lists the guide chose. Everyone reads; adults and children add and tick;
        only adults remove."""
        entity_id = str(request["entity_id"])
        await self.check_source("todo", entity_id)
        if op == "todo_items":
            result = await self.ha.call("todo/item/list", entity_id=entity_id)
            return list(result.get("items", []))
        if not can_write(identity):
            raise PermissionError(op)
        if op == "todo_add":
            summary = str(request["summary"]).strip()
            if not summary or len(summary) > 255:
                raise ValueError("summary")
            await self.ha.call(
                "call_service",
                domain="todo",
                service="add_item",
                service_data={"entity_id": entity_id, "item": summary},
            )
            return None
        if op == "todo_update":
            status = "completed" if request["done"] else "needs_action"
            await self.ha.call(
                "call_service",
                domain="todo",
                service="update_item",
                service_data={
                    "entity_id": entity_id,
                    "item": str(request["item"]),
                    "status": status,
                },
            )
            return None
        if identity.role != ADULT:  # todo_remove
            raise PermissionError(op)
        await self.ha.call(
            "call_service",
            domain="todo",
            service="remove_item",
            service_data={"entity_id": entity_id, "item": [str(request["item"])]},
        )
        return None

    # ---- importing old calendars (adults only) ----

    async def import_op(self, identity: Identity, op: str, request: dict[str, Any]) -> Any:
        """Copy an old Home Assistant calendar into a Family Hub category. Preview first; the
        copy skips events that are already in the category, so it can be repeated safely."""
        if identity.role != ADULT:
            raise PermissionError(op)
        if op == "import_sources":
            return [c for c in await self.candidate_entities() if c["domain"] == "calendar"]
        entity_id = str(request["entity_id"])
        # Never a calendar Family Hub made: recognised by the entity registry, not by its name.
        if not entity_id.startswith("calendar.") or entity_id in await self.hub_calendars():
            raise ValueError("entity_id")
        category_id = str(request["category_id"])
        target = next(
            (c for c in await self.family_calendars() if c["category_id"] == category_id), None
        )
        if target is None:
            raise LookupError(category_id)
        person = str(request.get("person") or "")
        if person and person not in {str(p["id"]) for p in await self.persons()}:
            raise LookupError(person)
        now = datetime.now()
        start = (now - timedelta(days=importer.PAST_DAYS)).strftime("%Y-%m-%d 00:00:00")
        end = (now + timedelta(days=365 * importer.FUTURE_YEARS)).strftime("%Y-%m-%d 00:00:00")
        source = await self._events_of(entity_id, start, end)
        existing = await self._events_of(target["entity_id"], start, end)
        to_copy, skipped = importer.plan(source, existing)
        if op == "import_preview":
            return {
                "total": len(to_copy),
                "skipped": skipped,
                "items": [
                    {
                        "summary": e.get("summary", ""),
                        "start": e.get("start", ""),
                        "end": e.get("end", ""),
                    }
                    for e in to_copy[: importer.PREVIEW_COUNT]
                ],
            }
        persons = [person] if person else []
        for event in to_copy:
            # One event at a time: if one fails, the rest stays to copy and nothing repeats.
            await self.ha.call(
                "call_service",
                domain=DOMAIN,
                service="add_event",
                service_data=importer.service_data(event, category_id, persons),
            )
        return {"copied": len(to_copy), "skipped": skipped}

    async def service(self, identity: Identity, service: str, data: Any) -> None:
        if service not in ALLOWED_SERVICES:
            raise ValueError(service)
        if not isinstance(data, dict):
            raise TypeError("data must be an object")
        if not can_write(identity):
            raise PermissionError(service)
        if service == "add_event":
            if identity.role == CHILD:
                data = {**data, "persons": [identity.person_id]}
        elif service in EVENT_SERVICES and identity.role != ADULT:
            owners = await self.owner_ids(str(data["uid"]))
            if owners is None:
                raise LookupError(data["uid"])
            if not can_change(identity, owners):
                raise PermissionError(service)
            if service == "update_event" and identity.role == CHILD and "persons" in data:
                raise PermissionError("children cannot change the persons of an event")
        await self.ha.call("call_service", domain=DOMAIN, service=service, service_data=data)


async def own_panel() -> str | None:
    """This app's page in Home Assistant (/app/<slug>), from the Supervisor; None outside it."""
    token = os.environ.get("SUPERVISOR_TOKEN")
    if not token:
        return None
    try:
        async with (
            ClientSession(timeout=ClientTimeout(total=5)) as session,
            session.get(SUPERVISOR_SELF, headers={"Authorization": f"Bearer {token}"}) as resp,
        ):
            if resp.status != 200:
                return None
            data = (await resp.json()).get("data") or {}
    except (ClientError, TimeoutError, ValueError):
        return None
    slug = str(data.get("slug") or "")
    return f"/app/{slug}" if slug.replace("_", "").isalnum() else None


def _shift_fields(shift: dict[str, Any]) -> tuple[Any, Any, Any, Any]:
    return (shift.get("name"), shift.get("start"), shift.get("end"), shift.get("category"))


def readable_name(entity_id: str) -> str:
    """calendar.weekend_festivi_bw -> "Weekend Festivi Bw": a name for an id with no name."""
    return entity_id.split(".", 1)[-1].replace("_", " ").title()


def _owners(raw: dict[str, Any]) -> list[str]:
    return [p for p in str(raw.get("person_ids", "")).split(",") if p]


def _flag(value: Any) -> bool:
    """A yes or no from a calendar event. Home Assistant writes a boolean as text in an event
    ("True" or "False"), and bool("False") is True: so the text is read as what it says."""
    if isinstance(value, str):
        return value.strip().lower() in ("true", "1")
    return bool(value)


# ---- web layer ----

HUB = web.AppKey("hub", Hub)
PEERS = web.AppKey("allowed_peers", frozenset)
HA_TASK = web.AppKey("ha_task", asyncio.Task)
SYNC_TASK = web.AppKey("sync_task", asyncio.Task)


@web.middleware
async def ingress_only(request: web.Request, handler: Handler) -> web.StreamResponse:
    """Refuse everything that does not come from the Ingress proxy."""
    if request.remote not in request.app[PEERS]:
        raise web.HTTPForbidden(text="Family Hub is only available through Home Assistant.")
    return await handler(request)


async def _ws_handler(request: web.Request) -> web.WebSocketResponse:
    hub: Hub = request.app[HUB]
    # A file of up to 5 MB arrives in one message: the limit is set above it.
    ws = web.WebSocketResponse(heartbeat=30, max_msg_size=8 * 1024 * 1024)
    await ws.prepare(request)
    user_id = _user_of(request)
    hub.browsers[ws] = user_id
    await hub.send_identity(ws, user_id)
    await ws.send_json({"type": "connection", "connected": hub.ha.connected})
    message = await hub.settings_message(user_id)
    if message is None:
        hub.settings_pending = True
    else:
        await ws.send_json(message)
    try:
        async for msg in ws:
            if msg.type != WSMsgType.TEXT:
                break
            request_json = msg.json()
            reply = await hub.handle(request_json, user_id)
            reply["id"] = request_json.get("id")
            reply["type"] = "result"
            await ws.send_json(reply)
    finally:
        hub.browsers.pop(ws, None)
    return ws


def test_cookie_enabled() -> bool:
    """The cookie fallback exists only for browser tests (FH_TEST_COOKIE=1), never in production."""
    return os.environ.get("FH_TEST_COOKIE") == "1"


def _user_of(request: web.Request) -> str | None:
    """The Home Assistant user: the Ingress header. In test mode only, a cookie can stand in
    for it, because Playwright cannot send extra headers on a WebSocket handshake."""
    user = request.headers.get(USER_HEADER)
    if user:
        return user
    if test_cookie_enabled():
        return request.cookies.get(USER_COOKIE) or None
    return None


async def _index(request: web.Request) -> web.Response:
    # The page names its own version (for the static files and for the check that it is current).
    # It is sent with no-cache: a browser always asks again, so an update is seen at once.
    page = (
        (STATIC_DIR / "index.html").read_text(encoding="utf-8").replace(VERSION_MARK, ADDON_VERSION)
    )
    response = web.Response(
        text=page,
        content_type="text/html",
        charset="utf-8",
        headers={"Cache-Control": "no-cache", "Content-Security-Policy": CSP},
    )
    user_id = request.headers.get(USER_HEADER)
    if user_id and test_cookie_enabled():
        response.set_cookie(USER_COOKIE, user_id, httponly=True, samesite="Strict", path="/")
    return response


# Pictures and films: the add-on's own and the manual's, on the project's GitHub Pages. Only these
# two kinds are limited here, so nothing else of the page changes.
MANUAL_ORIGIN = "https://edisonacdc.github.io"
CSP = f"img-src 'self' data: blob: {MANUAL_ORIGIN}; media-src 'self' blob: {MANUAL_ORIGIN}"

# The page's own version, written into index.html when it is served.
VERSION_MARK = "__VERSION__"


@web.middleware
async def cache_headers(request: web.Request, handler: Any) -> web.StreamResponse:
    """Static files with a version in the address (?v=...) never change, so the browser keeps them a
    year. Any other static file is checked again each time."""
    response: web.StreamResponse = await handler(request)
    if request.path.startswith("/static/"):
        if request.query.get("v"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            response.headers["Cache-Control"] = "no-cache"
    return response


async def _health(_request: web.Request) -> web.Response:
    return web.Response(text="ok")


SETTINGS_RETRY_SECONDS = 2
SETTINGS_TASK = web.AppKey("settings_task", asyncio.Task)


async def _settings_loop(hub: Hub) -> None:
    """Asks again for the settings until Home Assistant answers (after a restart, say)."""
    while True:
        await asyncio.sleep(SETTINGS_RETRY_SECONDS)
        if hub.settings_pending and hub.ha.connected:
            with contextlib.suppress(HAError):
                await hub.broadcast_settings()


async def _sync_loop(hub: Hub) -> None:
    while True:
        await asyncio.sleep(SYNC_SECONDS)
        if hub.ha.connected:
            with contextlib.suppress(HAError):
                await hub.sync_entities()


def create_app(
    ha: HAClient, allowed_peers: frozenset[str] = frozenset({INGRESS_PEER_DEFAULT})
) -> web.Application:
    """Build the web application around an HAClient (started and stopped with the app)."""
    app = web.Application(middlewares=[ingress_only, cache_headers])
    app[HUB] = Hub(ha)
    app[PEERS] = allowed_peers

    async def start(app: web.Application) -> None:
        app[HA_TASK] = asyncio.create_task(ha.run())
        app[SYNC_TASK] = asyncio.create_task(_sync_loop(app[HUB]))
        app[SETTINGS_TASK] = asyncio.create_task(_settings_loop(app[HUB]))

    async def stop(app: web.Application) -> None:
        for key in (SETTINGS_TASK, SYNC_TASK, HA_TASK):
            task = app.get(key)
            if task is not None:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task

    app.on_startup.append(start)
    app.on_cleanup.append(stop)
    app.router.add_get("/", _index)
    app.router.add_get("/health", _health)
    app.router.add_get("/ws", _ws_handler)
    app.router.add_static("/static/", STATIC_DIR, show_index=False)
    return app


def config_from_env() -> tuple[str, str, int, frozenset[str]]:
    """URL, token, port and the Ingress proxy address(es)."""
    url = os.environ.get("HA_WS_URL", "ws://supervisor/core/websocket")
    token = os.environ.get("SUPERVISOR_TOKEN") or os.environ.get("HA_TOKEN", "")
    port = int(os.environ.get("PORT", "8099"))
    peers = frozenset(
        p.strip()
        for p in os.environ.get("INGRESS_PEERS", INGRESS_PEER_DEFAULT).split(",")
        if p.strip()
    )
    return url, token, port, peers


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    url, token, port, peers = config_from_env()
    if not token:
        # Only the names are logged, never the values.
        names = sorted(k for k in os.environ if k.startswith(("SUPERVISOR", "HA_")))
        LOGGER.error(
            "No token: SUPERVISOR_TOKEN is missing. Variables present (names only): %s",
            ", ".join(names) or "none",
        )
        raise SystemExit("No token: SUPERVISOR_TOKEN is missing")
    app = create_app(HAClient(url, token), peers)
    web.run_app(app, host="0.0.0.0", port=port, print=None)


if __name__ == "__main__":
    main()
