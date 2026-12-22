"""The secret address of a person for her shift photos: POST /api/family_hub/shifts_photo/<secret>.

For automations that send every new photo by themselves (the README has the steps with Automate).
The secret is the person's, only its hash is kept, it can be made again at any time, and it is
never put in a log. The address takes pictures only (checked on the bytes, not on the declared
type), up to 10 MB, and a few requests a minute. A wrong secret answers 404 and a few of them
block the address for a while. The answer carries only a short code.
"""

from __future__ import annotations

import json
import logging
import re
from typing import TYPE_CHECKING, Any

from aiohttp import web
from homeassistant.core import HomeAssistant
from homeassistant.helpers.http import HomeAssistantView

from .const import DOMAIN
from .guests import ActivationGuard, RateLimiter
from .shift_photo import MAX_IMAGE_BYTES, ShiftPhotoError, ShiftPhotoManager

if TYPE_CHECKING:
    from aiohttp import BodyPartReader

LOGGER = logging.getLogger(__name__)

URL_BASE = "/api/family_hub/shifts_photo"
MAX_TOKEN = 128
_KEY = f"{DOMAIN}_shift_photo_url"
HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": "default-src 'none'",
}


# The secret is in the address, so no log may keep it: Home Assistant's access log (when raised to
# INFO) and its debug line for every request show the address as it is.
_SECRET = re.compile(r"(/api/family_hub/shifts_photo/)[^\s/?\"']+")


class _HideSecret(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        if "family_hub/shifts_photo/" in message:
            record.msg = _SECRET.sub(r"\1***", message)
            record.args = ()
        return True


HIDE_SECRET = _HideSecret()


class _Limits:
    def __init__(self) -> None:
        self.per_address = RateLimiter(30)
        self.per_person = RateLimiter(10)
        self.wrong = ActivationGuard(attempts=10, block_seconds=900.0)
        self.view_registered = False


def limits(hass: HomeAssistant) -> _Limits:
    found: _Limits | None = hass.data.get(_KEY)
    if found is None:
        found = hass.data[_KEY] = _Limits()
    return found


def _json(data: Any, status: int = 200) -> web.Response:
    return web.Response(
        text=json.dumps(data),
        status=status,
        content_type="application/json",
        charset="utf-8",
        headers=HEADERS,
    )


async def read_image(request: web.Request) -> bytes:
    """The body of the request: the picture itself, or the first file of a form. Never more than
    the limit is read."""
    if request.content_length is not None and request.content_length > MAX_IMAGE_BYTES + 4096:
        raise ShiftPhotoError("too_large", 413)
    if request.content_type.startswith("multipart/"):
        reader = await request.multipart()
        while True:
            part = await reader.next()
            if part is None:
                raise ShiftPhotoError("not_image", 415)
            if getattr(part, "filename", None):
                return await _read_part(part)  # type: ignore[arg-type]
    if not (
        request.content_type.startswith("image/")
        or request.content_type in ("application/octet-stream", "")
    ):
        raise ShiftPhotoError("not_image", 415)
    return await _read_stream(request.content)


async def _read_stream(stream: Any) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await stream.read(65536)
        if not chunk:
            break
        total += len(chunk)
        if total > MAX_IMAGE_BYTES:
            raise ShiftPhotoError("too_large", 413)
        chunks.append(chunk)
    return b"".join(chunks)


async def _read_part(part: BodyPartReader) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await part.read_chunk(65536)
        if not chunk:
            break
        total += len(chunk)
        if total > MAX_IMAGE_BYTES:
            raise ShiftPhotoError("too_large", 413)
        chunks.append(chunk)
    return b"".join(chunks)


def _manager_for(hass: HomeAssistant, token: str) -> tuple[ShiftPhotoManager, str] | None:
    for entry in hass.config_entries.async_entries(DOMAIN):
        manager = getattr(getattr(entry, "runtime_data", None), "shift_photo", None)
        if manager is None:
            continue
        person_id = manager.person_for_token(token)
        if person_id is not None:
            return manager, person_id
    return None


class ShiftPhotoUrlView(HomeAssistantView):
    """POST a picture: it is read in the background and the answer is 202 at once."""

    requires_auth = False
    cors_allowed = False
    url = URL_BASE + "/{token}"
    name = "api:family_hub:shifts_photo"

    async def post(self, request: web.Request, token: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        guard = limits(hass)
        address = str(request.remote or "?")
        if guard.wrong.blocked(address) or not guard.per_address.allow(address):
            return _json({"error": "slow_down"}, 429)
        found = _manager_for(hass, token) if len(token) <= MAX_TOKEN else None
        if found is None:
            guard.wrong.failed(address)
            return web.Response(status=404, headers=HEADERS)
        manager, person_id = found
        if not guard.per_person.allow(person_id):
            return _json({"error": "slow_down"}, 429)
        try:
            image = await read_image(request)
            manager.submit(person_id, image, source="url")
        except ShiftPhotoError as err:
            return _json({"error": err.code}, err.status)
        return _json({"status": "received"}, 202)


def ensure_url_view(hass: HomeAssistant, manager: ShiftPhotoManager) -> None:
    """The address exists in Home Assistant only once somebody made a secret for it."""
    guard = limits(hass)
    if guard.view_registered or not manager.data["tokens"]:
        return
    http = getattr(hass, "http", None)
    if http is None:
        return
    for name in ("aiohttp.access", "homeassistant.helpers.http"):
        logger = logging.getLogger(name)
        if HIDE_SECRET not in logger.filters:
            logger.addFilter(HIDE_SECRET)
    http.register_view(ShiftPhotoUrlView())
    guard.view_registered = True
