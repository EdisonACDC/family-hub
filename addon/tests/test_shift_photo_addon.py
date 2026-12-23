"""Shifts from a photo in the add-on: who may reach which person's settings, the AI and the
secret address. Guests never; a child only their own person."""

from __future__ import annotations

import asyncio
import base64
from typing import Any

from tests.fake_ha import FakeHA
from tests.helpers import ADULT_USER, CHILD_USER, GUEST_USER, connect, request, shutdown, started

PIC = base64.b64encode(b"\xff\xd8\xff\xe0 not really a picture").decode()


def _run(scenario: Any) -> None:
    asyncio.run(scenario())


def test_guest_gets_nothing() -> None:
    async def scenario() -> None:
        fake = FakeHA()
        ha_server, client, _ = await started(fake)
        try:
            guest = await connect(client, GUEST_USER)
            for n, op in enumerate(
                ("shift_photo_state", "shift_photo_token", "shift_photo_import")
            ):
                reply = await request(
                    guest, {"id": n + 1, "op": op, "person": "sofia", "image": PIC}
                )
                assert reply["ok"] is False
            await guest.close()
            assert fake.photo_calls == []
        finally:
            await shutdown(ha_server, client)

    _run(scenario)


def test_child_only_their_own_person_and_never_the_ai_or_the_address() -> None:
    async def scenario() -> None:
        fake = FakeHA()
        ha_server, client, _ = await started(fake)
        try:
            child = await connect(client, CHILD_USER)
            other = await request(child, {"id": 1, "op": "shift_photo_state", "person": "mamma"})
            assert other["ok"] is False
            token = await request(child, {"id": 2, "op": "shift_photo_token", "person": "sofia"})
            assert token["ok"] is False
            entity = await request(
                child, {"id": 3, "op": "shift_photo_save", "person": "sofia", "entity": "ai_task.y"}
            )
            assert entity["ok"] is False
            trial = await request(child, {"id": 30, "op": "shift_photo_test"})
            assert trial["ok"] is False
            assert fake.photo_calls == []
            own = await request(child, {"id": 4, "op": "shift_photo_state"})
            assert own["ok"] is True
            assert not {"entity", "entities", "default", "test"} & set(own["result"])
            assert fake.photo_calls[-1]["person"] == "sofia"
            saved = await request(
                child,
                {
                    "id": 5,
                    "op": "shift_photo_save",
                    "person": "sofia",
                    "name": "Sofi",
                    "auto": False,
                },
            )
            assert saved["ok"] is True
            assert fake.photo_calls[-1]["name"] == "Sofi"
            sent = await request(child, {"id": 6, "op": "shift_photo_import", "image": PIC})
            assert sent["ok"] is True
            call = fake.photo_calls[-1]
            assert call["person"] == "sofia" and call["background"] is True
            await child.close()
        finally:
            await shutdown(ha_server, client)

    _run(scenario)


def test_adult_handles_everyone_and_the_address() -> None:
    async def scenario() -> None:
        fake = FakeHA()
        ha_server, client, _ = await started(fake)
        try:
            adult = await connect(client, ADULT_USER)
            state = await request(adult, {"id": 1, "op": "shift_photo_state"})
            assert state["result"]["entities"][0]["entity_id"] == "ai_task.x"
            assert (await request(adult, {"id": 2, "op": "shift_photo_token", "person": "sofia"}))[
                "ok"
            ]
            assert fake.photo_calls[-1] == {"op": "token", "person": "sofia", "remove": False}
            assert (
                await request(adult, {"id": 3, "op": "shift_photo_save", "entity": "ai_task.x"})
            )["ok"]
            assert (
                await request(
                    adult, {"id": 4, "op": "shift_photo_undo", "person": "mamma", "item": "h1"}
                )
            )["ok"]
            assert fake.photo_calls[-1]["item"] == "h1"
            await adult.close()
        finally:
            await shutdown(ha_server, client)

    _run(scenario)


def test_oversized_picture_is_refused_before_home_assistant() -> None:
    async def scenario() -> None:
        fake = FakeHA()
        ha_server, client, _ = await started(fake)
        try:
            adult = await connect(client, ADULT_USER)
            big = "A" * 3_900_000
            reply = await request(
                adult, {"id": 1, "op": "shift_photo_import", "person": "sofia", "image": big}
            )
            assert reply["ok"] is False
            assert fake.photo_calls == []
            await adult.close()
        finally:
            await shutdown(ha_server, client)

    _run(scenario)
