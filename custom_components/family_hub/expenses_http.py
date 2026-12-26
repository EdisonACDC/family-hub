"""The secret address of "Spese di casa": POST /api/family_hub/expenses_files/<secret>.

For automations that send a contract or a bill by themselves, as the one of the shift photos (the
README has the steps). Photos and PDFs only (checked on the bytes), all the pages of one document
in one form. Only the hash of the secret is kept; a wrong one answers 404 and a few of them block
the address for a while; it is never put in a log. The answer carries only a short code.
"""

from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING, Any

from aiohttp import web
from homeassistant.core import HomeAssistant
from homeassistant.helpers.http import HomeAssistantView

from .const import DOMAIN
from .expenses.book import ExpenseError
from .expenses.desk import MAX_FILE_BYTES
from .expenses.loads import MAX_FILES, MAX_TOTAL_BYTES
from .guests import ActivationGuard, RateLimiter
from .shift_photo_http import HEADERS, MAX_TOKEN, _json

if TYPE_CHECKING:
    from .expenses_manager import ExpensesManager

URL_BASE = "/api/family_hub/expenses_files"
_KEY = f"{DOMAIN}_expenses_url"
_SECRET = re.compile(r"(/api/family_hub/expenses_files/)[^\s/?\"']+")


class _HideSecret(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        if "family_hub/expenses_files/" in message:
            record.msg = _SECRET.sub(r"\1***", message)
            record.args = ()
        return True


HIDE_SECRET = _HideSecret()


class _Limits:
    def __init__(self) -> None:
        self.per_address = RateLimiter(20)
        self.accepted = RateLimiter(10)
        self.wrong = ActivationGuard(attempts=10, block_seconds=900.0)
        self.view_registered = False


def limits(hass: HomeAssistant) -> _Limits:
    found: _Limits | None = hass.data.get(_KEY)
    if found is None:
        found = hass.data[_KEY] = _Limits()
    return found


async def read_files(request: web.Request) -> list[tuple[bytes, str]]:
    """The body: the files of a form, or one file by itself. Never more than the limits is read."""
    if request.content_length is not None and request.content_length > MAX_TOTAL_BYTES + 65536:
        raise ExpenseError("too_large", 413)
    total = 0

    async def whole(read: Any) -> bytes:
        nonlocal total
        chunks: list[bytes] = []
        size = 0
        while chunk := await read(65536):
            size += len(chunk)
            total += len(chunk)
            if size > MAX_FILE_BYTES or total > MAX_TOTAL_BYTES:
                raise ExpenseError("too_large", 413)
            chunks.append(chunk)
        return b"".join(chunks)

    if not request.content_type.startswith("multipart/"):
        kind = request.content_type
        if not kind.startswith("image/") and kind not in (
            "application/pdf",
            "application/octet-stream",
        ):
            raise ExpenseError("file_type", 415)
        return [(await whole(request.content.read), "")]
    found: list[tuple[bytes, str]] = []
    reader = await request.multipart()
    while (part := await reader.next()) is not None:
        name = getattr(part, "filename", None)
        if not name:
            continue
        if len(found) >= MAX_FILES:
            raise ExpenseError("too_many")
        found.append((await whole(part.read_chunk), str(name)))  # type: ignore[union-attr]
    return found


def _manager_for(hass: HomeAssistant, token: str) -> ExpensesManager | None:
    for entry in hass.config_entries.async_entries(DOMAIN):
        manager = getattr(getattr(entry, "runtime_data", None), "expenses", None)
        if manager is not None and manager.is_token(token):
            return manager  # type: ignore[no-any-return]
    return None


class ExpensesUrlView(HomeAssistantView):
    """POST a document: it is read in the background and the answer is 202 at once."""

    requires_auth = False
    cors_allowed = False
    url = URL_BASE + "/{token}"
    name = "api:family_hub:expenses_files"

    async def post(self, request: web.Request, token: str) -> web.Response:
        hass: HomeAssistant = request.app["hass"]
        guard = limits(hass)
        address = str(request.remote or "?")
        if guard.wrong.blocked(address) or not guard.per_address.allow(address):
            return _json({"error": "slow_down"}, 429)
        manager = _manager_for(hass, token) if len(token) <= MAX_TOKEN else None
        if manager is None:
            guard.wrong.failed(address)
            return web.Response(status=404, headers=HEADERS)
        if not guard.accepted.allow("all"):
            return _json({"error": "slow_down"}, 429)
        try:
            await manager.submit(await read_files(request), source="url")
        except ExpenseError as err:
            return _json({"error": err.code}, err.status)
        return _json({"status": "received"}, 202)


def ensure_expenses_url(hass: HomeAssistant, manager: ExpensesManager) -> None:
    """The address exists in Home Assistant only once somebody made a secret for it."""
    guard = limits(hass)
    if guard.view_registered or not manager.book.data.get("token"):
        return
    http = getattr(hass, "http", None)
    if http is None:
        return
    for name in ("aiohttp.access", "homeassistant.helpers.http"):
        logger = logging.getLogger(name)
        if HIDE_SECRET not in logger.filters:
            logger.addFilter(HIDE_SECRET)
    http.register_view(ExpensesUrlView())
    guard.view_registered = True
