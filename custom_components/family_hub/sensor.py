"""Optional sensors of the household expenses: this month, this year, and the next dates.

Off unless the family turns them on: a sensor is seen by everybody who uses Home Assistant.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .expenses_manager import ExpensesManager
from .models import FamilyHubConfigEntry

KINDS = ("expenses_month", "expenses_year", "expenses_next_end", "expenses_next_cancel")


async def async_setup_entry(
    hass: HomeAssistant, entry: FamilyHubConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    manager = entry.runtime_data.expenses
    if manager is None:
        return
    shown = False

    @callback
    def sync() -> None:
        """Make the sensors when they are turned on, take them away when they are turned off."""
        nonlocal shown
        wanted = manager.book.enabled and bool(manager.book.settings["sensors"])
        if wanted and not shown:
            async_add_entities([ExpenseSensor(manager, entry.entry_id, kind) for kind in KINDS])
        elif not wanted:
            registry = er.async_get(hass)
            for kind in KINDS:
                entity_id = registry.async_get_entity_id(
                    "sensor", DOMAIN, f"{entry.entry_id}_{kind}"
                )
                if entity_id is not None:
                    registry.async_remove(entity_id)
        shown = wanted

    manager.sync_sensors = sync
    sync()


class ExpenseSensor(SensorEntity):
    _attr_has_entity_name = False
    _attr_should_poll = False

    def __init__(self, manager: ExpensesManager, entry_id: str, kind: str) -> None:
        self._manager = manager
        self._kind = kind
        self._attr_unique_id = f"{entry_id}_{kind}"
        self._attr_translation_key = kind
        self._attr_name = NAMES[kind].get(manager.language(), NAMES[kind]["en"])
        self._money = kind in ("expenses_month", "expenses_year")
        self._attr_device_class = (
            SensorDeviceClass.MONETARY if self._money else SensorDeviceClass.DATE
        )
        self._attr_icon = {
            "expenses_month": "mdi:cash",
            "expenses_year": "mdi:cash-multiple",
            "expenses_next_end": "mdi:calendar-end",
            "expenses_next_cancel": "mdi:calendar-alert",
        }[kind]

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._manager.add_listener(self.async_write_ha_state))

    @property
    def native_unit_of_measurement(self) -> str | None:
        return self._manager.book.settings["currency"] if self._money else None

    def _next(self) -> Any:
        kind = "cancel" if self._kind == "expenses_next_cancel" else "end"
        return self._manager.book.upcoming(self._manager.today(), kind)

    @property
    def native_value(self) -> Any:
        if self._money:
            return self._manager.book.total(
                self._manager.today(), months=self._kind == "expenses_month"
            )
        found = self._next()
        return found[0] if found else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self._money:
            return None
        found = self._next()
        return {"entry": found[1]["name"] if found else ""}


NAMES: dict[str, dict[str, str]] = {
    "expenses_month": {
        "it": "Spese di casa: mese",
        "de": "Haushaltskosten: Monat",
        "en": "Household expenses: month",
    },
    "expenses_year": {
        "it": "Spese di casa: anno",
        "de": "Haushaltskosten: Jahr",
        "en": "Household expenses: year",
    },
    "expenses_next_end": {
        "it": "Spese di casa: prossima scadenza",
        "de": "Haushaltskosten: nächster Ablauf",
        "en": "Household expenses: next end",
    },
    "expenses_next_cancel": {
        "it": "Spese di casa: prossima disdetta",
        "de": "Haushaltskosten: nächste Kündigung",
        "en": "Household expenses: next cancellation",
    },
}
