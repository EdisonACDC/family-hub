"""The Family Hub integration: family calendars, reminders and actions."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.typing import ConfigType

from .api import async_register_commands
from .const import (
    ACTION_EVENT,
    ACTION_PREFIX,
    CONF_FAMILY_NAME,
    CONF_FIRST_WEEKDAY,
    CONF_LANGUAGE,
    DOMAIN,
)
from .expenses_api import async_register_expenses
from .expenses_http import ensure_expenses_url
from .expenses_manager import ACTION_PREFIX as EXPENSES_PREFIX
from .expenses_manager import ExpensesManager
from .external import ExternalManager, action_from, is_waste_uid
from .guest_ws import async_register_guest_commands
from .guests import ACTION_PREFIX as GUEST_ACTION_PREFIX
from .guests import GuestManager, guest_hub
from .models import FamilyHubConfigEntry, FamilyHubData
from .reminders import ReminderManager
from .services import async_register_services
from .shift_photo import ACTION_PREFIX as SHIFT_PHOTO_PREFIX
from .shift_photo import ShiftPhotoManager
from .shift_photo_api import async_register_shift_photo
from .shift_photo_http import ensure_url_view
from .storage import EventStore

PLATFORMS: list[Platform] = [Platform.CALENDAR, Platform.SENSOR]
# Set up only from the user interface (config entries); there is no YAML configuration.
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register actions and websocket commands. Runs once, even without a config entry."""
    async_register_services(hass)
    async_register_commands(hass)
    async_register_guest_commands(hass)
    async_register_shift_photo(hass)
    async_register_expenses(hass)
    return True


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Version 1 kept the family name, language and first weekday in data; move them to options."""
    if entry.version == 1:
        data = dict(entry.data)
        options = dict(entry.options)
        for key in (CONF_FAMILY_NAME, CONF_LANGUAGE, CONF_FIRST_WEEKDAY):
            if key in data:
                options[key] = data.pop(key)
        hass.config_entries.async_update_entry(entry, data=data, options=options, version=2)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: FamilyHubConfigEntry) -> bool:
    """Set up a Family Hub config entry."""
    store = EventStore(hass, entry.entry_id)
    await store.async_load()
    reminders = ReminderManager(hass, entry, store)
    external = ExternalManager(hass, entry)
    guests = GuestManager(hass, entry, store)
    shift_photo = ShiftPhotoManager(hass, entry)
    expenses = ExpensesManager(hass, entry)
    entry.runtime_data = FamilyHubData(
        store=store,
        reminders=reminders,
        external=external,
        guests=guests,
        shift_photo=shift_photo,
        expenses=expenses,
    )
    await shift_photo.async_load()
    # A photo that was waiting for the AI when Home Assistant stopped is told to be sent again.
    if shift_photo.interrupted:

        async def _tell_interrupted(_hass: HomeAssistant) -> None:
            await shift_photo.async_report_interrupted()

        async_at_started(hass, _tell_interrupted)
    ensure_url_view(hass, shift_photo)
    entry.async_on_unload(shift_photo.async_stop)
    # Household expenses: nothing runs for them until the family turns them on.
    await expenses.async_load()
    ensure_expenses_url(hass, expenses)
    entry.async_on_unload(expenses.async_stop)
    # Invites for the grandparents: nothing runs for them until an invite exists.
    await guests.async_load()
    hub = guest_hub(hass)
    hub.managers[entry.entry_id] = guests

    @callback
    def _forget_guests() -> None:
        hub.managers.pop(entry.entry_id, None)

    entry.async_on_unload(_forget_guests)
    entry.async_on_unload(guests.async_stop)
    reminders.after_fire = guests.async_on_reminder
    reminders.open_url = guests.open_url
    entry.async_on_unload(store.add_listener(guests.async_store_changed))
    entry.async_on_unload(reminders.async_stop)
    await reminders.async_start()
    await external.async_load()
    entry.async_on_unload(external.async_stop)
    await external.async_start()

    @callback
    def _on_notification_action(event: Event) -> None:
        action = event.data.get("action")
        if isinstance(action, str) and action.startswith(SHIFT_PHOTO_PREFIX):
            hass.async_create_task(shift_photo.async_handle_action(action))
            return
        if isinstance(action, str) and action.startswith(EXPENSES_PREFIX):
            hass.async_create_task(expenses.async_handle_action(action))
            return
        if isinstance(action, str) and action.startswith(GUEST_ACTION_PREFIX):
            hass.async_create_task(guests.async_handle_action(action))
            return
        if isinstance(action, str) and action.startswith(ACTION_PREFIX):
            parts = action.split("_")
            if len(parts) >= 3 and is_waste_uid(parts[-1] if parts[1] != "SNOOZE" else parts[3]):
                command, uid, minutes = action_from(parts)
                hass.async_create_task(external.async_action(command, uid, minutes))
                return
            hass.async_create_task(reminders.async_handle_action(action))

    entry.async_on_unload(hass.bus.async_listen(ACTION_EVENT, _on_notification_action))

    # Changing persons or categories in the options flow reloads the entry.
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def _first_look(_hass: HomeAssistant) -> None:
        expenses.resume()
        await expenses.async_tick()

    # Once the phones' services are there: the notices missed while Home Assistant was off.
    if expenses.book.enabled:
        async_at_started(hass, _first_look)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FamilyHubConfigEntry) -> bool:
    """Unload a Family Hub config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
