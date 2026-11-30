"""0.11.2: the ICS files are read in the executor, never on the event loop, and each refresh reads a
file once. The guests' rubbish view asks Home Assistant for a calendar's events once for the whole
range, not once for each day."""

from __future__ import annotations

import threading
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.util import dt as dt_util

from custom_components.family_hub import external
from tests.test_external import HOLIDAY_ICS, WASTE_ICS, _setup, _source


def _record_parse(monkeypatch: Any) -> list[int]:
    """Replace parse with a recording one: each call notes the thread it ran in."""
    threads: list[int] = []
    real = external.parse

    def recording(text: str) -> Any:
        threads.append(threading.get_ident())
        return real(text)

    monkeypatch.setattr(external, "parse", recording)
    return threads


async def test_an_upload_is_parsed_once_and_not_on_the_event_loop(
    hass: HomeAssistant, monkeypatch: Any
) -> None:
    loop_thread = threading.get_ident()
    entry = await _setup(hass, [_source(id="rest")], {})
    manager = entry.runtime_data.external
    threads = _record_parse(monkeypatch)
    await manager.async_set_content("rest", WASTE_ICS)
    assert len(threads) == 1, "one parse for one upload"
    assert loop_thread not in threads, "the parse ran on the event loop"
    assert manager.entities["rest"].calendar is not None


async def test_a_refresh_is_parsed_once_and_not_on_the_event_loop(
    hass: HomeAssistant, monkeypatch: Any
) -> None:
    loop_thread = threading.get_ident()
    entry = await _setup(
        hass, [_source(id="rest", url="https://example.org/rest.ics")], {"rest": WASTE_ICS}
    )
    manager = entry.runtime_data.external

    async def ok(_hass: HomeAssistant, _url: str) -> str:
        return HOLIDAY_ICS

    monkeypatch.setattr(external, "download", ok)
    threads = _record_parse(monkeypatch)
    await manager.async_refresh("rest")
    assert len(threads) == 1, "a refresh reads the file once, not once per entity"
    assert loop_thread not in threads, "the parse ran on the event loop"
    assert manager.entities["rest"].calendar is not None


async def test_the_start_parses_each_stored_file_off_the_event_loop(
    hass: HomeAssistant, monkeypatch: Any
) -> None:
    loop_thread = threading.get_ident()
    entry = await _setup(hass, [_source(id="rest")], {})
    manager = entry.runtime_data.external
    manager.data["contents"]["rest"] = WASTE_ICS  # as stored before a restart
    threads = _record_parse(monkeypatch)
    entities = await manager.async_build_entities()
    assert len(threads) == 1
    assert loop_thread not in threads, "the parse ran on the event loop at start"
    assert entities[0].calendar is not None


async def test_the_guests_rubbish_view_asks_for_a_calendar_once_for_the_range(
    hass: HomeAssistant,
) -> None:
    ha_calendar = "calendar.bidoni"
    calls: list[dict[str, Any]] = []

    async def get_events(call: ServiceCall) -> dict[str, Any]:
        calls.append(dict(call.data))
        start = dt_util.parse_datetime(call.data["start_date_time"])
        end = dt_util.parse_datetime(call.data["end_date_time"])
        events = []
        day = start
        while day < end:
            events.append(
                {
                    "summary": "Organico",
                    "start": day.isoformat(),
                    "end": (day + timedelta(hours=1)).isoformat(),
                }
            )
            day += timedelta(days=2)  # every other day
        return {call.data["entity_id"]: {"events": events}}

    entry = await _setup(
        hass,
        [],
        {},
        extra={
            "sources": {
                "calendar_styles": {
                    ha_calendar: {"type": "rifiuti", "color": "#64748B", "persons": []}
                }
            }
        },
    )
    # Registered after the setup: the calendar integration registers its own get_events.
    hass.services.async_register(
        "calendar", "get_events", get_events, supports_response=SupportsResponse.ONLY
    )
    manager = entry.runtime_data.external
    first = date(2026, 12, 1)
    found = await manager.async_waste_days(first, 14)

    assert len(calls) == 1, "one read of the calendar for the 14 days, not one per day"
    assert [call["entity_id"] for call in calls] == [ha_calendar]
    days = [item["date"] for item in found]
    assert days == [(first + timedelta(days=n)).isoformat() for n in range(0, 14, 2)]
    assert all(item["items"] for item in found)
    assert isinstance(found[0]["date"], str)
    assert datetime.fromisoformat(calls[0]["start_date_time"]).date() == first
