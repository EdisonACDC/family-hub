"""Household expenses: the websocket command of the add-on.

``family_hub/expenses`` is one command with an ``op`` and its ``data``. It needs an administrator,
so only the add-on calls it, after checking that an adult of the family is in front of the screen.
"""

from __future__ import annotations

from typing import Any

import probatio as vol  # Home Assistant's schema library (voluptuous successor).
from homeassistant.components.websocket_api import async_register_command
from homeassistant.components.websocket_api.connection import ActiveConnection
from homeassistant.components.websocket_api.decorators import (
    async_response,
    require_admin,
    websocket_command,
)
from homeassistant.core import HomeAssistant, callback

from .api import _entry
from .expenses.book import ExpenseError


@require_admin
@websocket_command(
    {
        vol.Required("type"): "family_hub/expenses",
        vol.Optional("entry_id"): str,
        vol.Required("op"): str,
        vol.Optional("data"): dict,
    }
)
@async_response
async def ws_expenses(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    entry = _entry(hass, msg.get("entry_id"))
    manager = getattr(getattr(entry, "runtime_data", None), "expenses", None)
    if manager is None:
        connection.send_error(msg["id"], "not_found", "Family Hub is not set up")
        return
    try:
        result = await manager.run(msg["op"], msg.get("data"))
    except ExpenseError as err:
        connection.send_error(msg["id"], err.code, err.code)
        return
    connection.send_result(msg["id"], result)


@callback
def async_register_expenses(hass: HomeAssistant) -> None:
    async_register_command(hass, ws_expenses)
