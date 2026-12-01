"""The language a Home Assistant user chose in their own profile (for "Come Home Assistant")."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .const import LANGUAGES


async def user_profile_language(hass: HomeAssistant, user_id: Any) -> str | None:
    """The profile language of a user, if it is one Family Hub has text for; else None.

    Home Assistant keeps each user's front-end settings in their own store; the language is the
    one they picked in their profile. Any failure to read it means None, and the caller falls back
    to Home Assistant's own language.
    """
    if not isinstance(user_id, str) or not user_id:
        return None
    try:
        from homeassistant.components.frontend.storage import async_user_store

        stored: Any = await async_user_store(hass, user_id)
    except Exception:  # noqa: BLE001 - an older or newer Home Assistant without this store
        return None
    data = _user_data(stored)
    if data is None:
        return None
    # The language is stored under "language" as {"language": "de", "number_format": ...}.
    value = data.get("language")
    code = value.get("language") if isinstance(value, dict) else value
    code = str(code or "").split("-")[0].lower()
    return code if code in LANGUAGES else None


def _user_data(stored: Any) -> dict[str, Any] | None:
    """The data of a user's store. Current Home Assistant returns a UserStore with .data; older
    versions returned a (store, data) pair. Anything else means no data."""
    data = getattr(stored, "data", None)
    if isinstance(data, dict):
        return data
    if isinstance(stored, tuple):
        for part in reversed(stored):
            if isinstance(part, dict):
                return part
    return None
