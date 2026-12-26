""" "Spese di casa" in the add-on: for the adults only, on the server; the calendar "Spese" is
there only for them, and only while the module is on."""

from __future__ import annotations

import asyncio
from datetime import date, timedelta
from typing import Any

from tests.fake_ha import FakeHA
from tests.helpers import ADULT_USER, CHILD_USER, GUEST_USER, connect, request, shutdown, started

CALENDAR = "family_hub_expenses"
TODAY = date.today()


def _run(scenario: Any) -> None:
    asyncio.run(scenario())


async def _fill(fake: FakeHA) -> str:
    assert fake.expenses is not None
    await fake.expenses.run("settings", {"enabled": True})
    saved = await fake.expenses.run(
        "item_save",
        {
            "name": "Internet Finta",
            "amount": 30,
            "frequency": "monthly",
            "contract": {
                "end": (TODAY + timedelta(days=60)).isoformat(),
                "notice": {"n": 30, "unit": "days"},
            },
        },
    )
    return str(saved["item"]["id"])


def _window(n: int, op: str = "events") -> dict[str, Any]:
    until = TODAY + timedelta(days=90)
    return {"id": n, "op": op, "start": f"{TODAY} 00:00:00", "end": f"{until} 00:00:00"}


def test_children_and_guests_get_nothing() -> None:
    async def scenario() -> None:
        fake = FakeHA()
        await _fill(fake)
        ha_server, client, _ = await started(fake)
        try:
            for user in (CHILD_USER, GUEST_USER):
                page = await connect(client, user)
                for n, op in enumerate(("state", "events", "history", "csv_export", "item_save")):
                    asked = {"id": n + 1, "op": "expenses", "do": op, "data": {}}
                    reply = await request(page, asked)
                    assert (reply["ok"], reply["error"]) == (False, "forbidden")
                calendars = (await request(page, {"id": 20, "op": "calendars"}))["result"]
                assert all(c["entity_id"] != CALENDAR for c in calendars)
                events = (await request(page, _window(21)))["result"]
                assert CALENDAR not in events
                assert "Internet Finta" not in str(events)
                await page.close()
        finally:
            await shutdown(ha_server, client)

    _run(scenario)


def test_an_adult_has_them_and_the_calendar_follows() -> None:
    async def scenario() -> None:
        fake = FakeHA()
        ha_server, client, _ = await started(fake)
        try:
            page = await connect(client, ADULT_USER)
            # Off: no calendar, no events, but the state says how to turn it on.
            calendars = (await request(page, {"id": 1, "op": "calendars"}))["result"]
            assert all(c["entity_id"] != CALENDAR for c in calendars)
            assert CALENDAR not in (await request(page, _window(2)))["result"]
            state = await request(page, {"id": 3, "op": "expenses", "do": "state", "data": {}})
            assert state["result"]["settings"]["enabled"] is False

            item = await _fill(fake)
            calendars = (await request(page, {"id": 4, "op": "calendars"}))["result"]
            mine = next(c for c in calendars if c["entity_id"] == CALENDAR)
            assert (mine["type"], mine["external"], mine["category_id"]) == ("spese", True, "")
            events = (await request(page, _window(5)))["result"][CALENDAR]
            kinds = {e["expense_kind"]: e for e in events}
            assert kinds["cancel"]["start"] == (TODAY + timedelta(days=30)).isoformat()
            assert kinds["cancel"]["expense"] == item
            assert "7" in kinds["cancel"]["reminders"]

            wrong = {"amount": -1, "name": "x"}
            bad = {"id": 6, "op": "expenses", "do": "item_save", "data": wrong}
            assert (await request(page, bad))["ok"] is False
            await request(
                page, {"id": 7, "op": "expenses", "do": "item_delete", "data": {"id": item}}
            )
            assert (await request(page, _window(8)))["result"][CALENDAR] == []
            await page.close()
        finally:
            await shutdown(ha_server, client)

    _run(scenario)


def test_an_older_integration_changes_nothing() -> None:
    async def scenario() -> None:
        fake = FakeHA()
        fake.expenses = None
        ha_server, client, _ = await started(fake)
        try:
            page = await connect(client, ADULT_USER)
            calendars = await request(page, {"id": 1, "op": "calendars"})
            assert calendars["ok"] is True
            assert all(c["entity_id"] != CALENDAR for c in calendars["result"])
            assert CALENDAR not in (await request(page, _window(2)))["result"]
            await page.close()
        finally:
            await shutdown(ha_server, client)

    _run(scenario)
