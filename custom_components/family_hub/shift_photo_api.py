"""Shifts from a photo: the websocket command of the add-on, and the action for automations.

``family_hub/shift_photo`` is one command with an ``op``. It needs an administrator, so only the
add-on (which checks who is in front of the screen and whose settings they may change) calls it.
The action ``family_hub.import_shifts_from_image`` is for automations: it reads one picture and
answers what it did.
"""

from __future__ import annotations

import base64
import binascii
from pathlib import Path
from typing import Any

import probatio as vol  # Home Assistant's schema library (voluptuous successor).
from homeassistant.components.websocket_api import async_register_command
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN, OPT_PERSONS
from .shift_photo import MAX_IMAGE_BYTES, ShiftPhotoError, ShiftPhotoManager
from .shift_photo_http import URL_BASE

SERVICE_IMPORT = "import_shifts_from_image"
# The panel sends a picture this big at most (it makes the photo smaller first); the photo of a
# phone goes by the other ways, up to 10 MB.
OPS = ("state", "save", "token", "import", "undo", "confirm", "answer", "test")


def _manager(hass: HomeAssistant, entry_id: str | None) -> ShiftPhotoManager | None:
    entries = hass.config_entries.async_entries(DOMAIN)
    if entry_id is not None:
        entries = [e for e in entries if e.entry_id == entry_id]
    elif len(entries) != 1:
        return None
    for entry in entries:
        manager = getattr(getattr(entry, "runtime_data", None), "shift_photo", None)
        if manager is not None:
            return manager  # type: ignore[no-any-return]
    return None


@require_admin
@websocket_command(
    {
        vol.Required("type"): "family_hub/shift_photo",
        vol.Optional("entry_id"): str,
        vol.Required("op"): vol.In(OPS),
        vol.Optional("person"): str,
        vol.Optional("name"): vol.Any(str, None),
        vol.Optional("aliases"): list,
        vol.Optional("auto"): bool,
        vol.Optional("entity"): vol.Any(str, None),
        vol.Optional("remove"): bool,
        vol.Optional("image"): str,
        vol.Optional("month"): vol.All(int, vol.Range(min=1, max=12)),
        vol.Optional("year"): vol.All(int, vol.Range(min=2000, max=2100)),
        vol.Optional("who"): str,
        vol.Optional("background"): bool,
        vol.Optional("item"): str,
        vol.Optional("choice"): str,
    }
)
@async_response
async def ws_shift_photo(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    manager = _manager(hass, msg.get("entry_id"))
    if manager is None:
        connection.send_error(msg["id"], "not_found", "Family Hub is not set up")
        return
    try:
        result = await _run(manager, msg)
    except ShiftPhotoError as err:
        connection.send_error(msg["id"], err.code, err.code)
        return
    connection.send_result(msg["id"], result)


async def _run(manager: ShiftPhotoManager, msg: dict[str, Any]) -> dict[str, Any]:
    op = msg["op"]
    person = msg.get("person")
    if op == "state":
        return manager.state(person)
    if op == "save":
        if "entity" in msg:
            await manager.async_save_entity(msg["entity"])
        if person:
            await manager.async_save_person(
                person, name=msg.get("name"), aliases=msg.get("aliases"), auto=msg.get("auto")
            )
        return {"saved": True}
    if op == "test":
        manager.start_test()
        return {"started": True}
    if op == "token":
        if not person:
            raise ShiftPhotoError("invalid")
        if msg.get("remove"):
            await manager.async_remove_token(person)
            return {"removed": True}
        token = await manager.async_new_token(person)
        return {"token": token, "path": f"{URL_BASE}/{token}"}
    if op == "import":
        if not person or not isinstance(msg.get("image"), str):
            raise ShiftPhotoError("invalid")
        try:
            image = base64.b64decode(msg["image"], validate=True)
        except (binascii.Error, ValueError):
            raise ShiftPhotoError("not_image", 415) from None
        if msg.get("background"):
            # The tablet and the phones do not wait for the AI: the answer is the notice.
            manager.submit(
                person,
                image,
                source="app",
                who=str(msg.get("who") or ""),
                month=msg.get("month"),
                year=msg.get("year"),
            )
            return {"status": "received"}
        return await manager.async_import(
            person,
            image,
            source="app",
            who=str(msg.get("who") or ""),
            month=msg.get("month"),
            year=msg.get("year"),
        )
    if op == "undo":
        await manager.async_undo(str(msg.get("item") or ""), person)
        return {"undone": True}
    if op == "confirm":
        return await manager.async_confirm(str(msg.get("item") or ""), person)
    return await manager.async_answer(
        str(msg.get("item") or ""), str(msg.get("choice") or ""), person
    )


def _person_id(hass: HomeAssistant, entry: Any, wanted: str) -> str:
    persons = entry.options.get(OPT_PERSONS, [])
    for person in persons:
        if person["id"] == wanted:
            return str(person["id"])
    for person in persons:
        if str(person["name"]).strip().casefold() == wanted.strip().casefold():
            return str(person["id"])
    raise ServiceValidationError("unknown_person")


async def _load_image(hass: HomeAssistant, reference: str) -> bytes:
    """The picture of an action: a media source id, or a file Home Assistant may read."""
    if reference.startswith("media-source://"):
        from homeassistant.components import media_source  # noqa: PLC0415

        try:
            media = await media_source.async_resolve_media(hass, reference, None)
        except HomeAssistantError:
            raise ServiceValidationError("image_unreadable") from None
        path = media.path
        if path is None:
            raise ServiceValidationError("image_unreadable")
    else:
        path = Path(reference)
        if not hass.config.is_allowed_path(str(path)):
            raise ServiceValidationError("image_not_allowed")

    def _read() -> bytes:
        if path.stat().st_size > MAX_IMAGE_BYTES:
            raise ShiftPhotoError("too_large", 413)
        return path.read_bytes()

    try:
        return await hass.async_add_executor_job(_read)
    except OSError:
        raise ServiceValidationError("image_unreadable") from None


IMPORT_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
        vol.Required("person"): cv.string,
        vol.Required("image"): cv.string,
        vol.Optional("month"): vol.All(vol.Coerce(int), vol.Range(min=1, max=12)),
        vol.Optional("year"): vol.All(vol.Coerce(int), vol.Range(min=2000, max=2100)),
    }
)


@callback
def async_register_shift_photo(hass: HomeAssistant) -> None:
    async_register_command(hass, ws_shift_photo)

    async def import_shifts(call: ServiceCall) -> ServiceResponse:
        manager = _manager(hass, call.data.get("entry_id"))
        if manager is None:
            raise ServiceValidationError("not_set_up")
        person = _person_id(hass, manager.entry, call.data["person"])
        image = await _load_image(hass, call.data["image"])
        try:
            return await manager.async_import(
                person,
                image,
                source="service",
                month=call.data.get("month"),
                year=call.data.get("year"),
            )
        except ShiftPhotoError as err:
            raise ServiceValidationError(err.code) from None

    hass.services.async_register(
        DOMAIN,
        SERVICE_IMPORT,
        import_shifts,
        schema=IMPORT_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
