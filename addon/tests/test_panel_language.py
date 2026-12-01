"""0.12.0: "Come Home Assistant" on the page. The language is the family's when it chose one. With
"Come Home Assistant" each browser gets the language of the Home Assistant user in front of it
(their profile, else Home Assistant's), and a language the page has no text for is English."""

from __future__ import annotations

import asyncio
from typing import Any

from app.server import Hub

from tests.test_identity_reconnect import FakeSocket


class FakeHA:
    """Home Assistant's answers to the two commands the page's language depends on. The user's
    profile language is answered by the integration (family_hub/info with a user_id)."""

    connected = True

    def __init__(self, family: str, home: str, profiles: dict[str, str]) -> None:
        self.family = family
        self.home = home
        self.profiles = profiles
        self.info_calls = 0

    async def call(self, kind: str, **payload: Any) -> dict[str, Any]:
        if kind == "family_hub/config/get":
            family = {"language": self.family, "time_format": "24h", "first_weekday": "monday"}
            return {"family": family, "screen": {"theme": "auto"}}
        if kind == "family_hub/info":
            self.info_calls += 1
            return {"language": self.profiles.get(payload.get("user_id", ""), self.home)}
        raise AssertionError(kind)


def _language_for(ha: FakeHA, user: str | None) -> str:
    async def scenario() -> str:
        hub = Hub(ha)  # type: ignore[arg-type]
        message = await hub.settings_message(user)
        assert message is not None
        return str(message["language"])

    return asyncio.run(scenario())


def test_come_home_assistant_gives_the_language_of_the_user_in_front_of_the_page() -> None:
    ha = FakeHA("auto", home="de", profiles={"ana": "it"})
    assert _language_for(ha, "ana") == "it"
    assert _language_for(ha, "bob") == "de", "no profile language: Home Assistant's"


def test_an_unsupported_language_falls_back_to_english() -> None:
    ha = FakeHA("auto", home="fr", profiles={})
    assert _language_for(ha, "bob") == "en"


def test_a_language_the_family_chose_is_used_for_everyone() -> None:
    ha = FakeHA("it", home="de", profiles={"ana": "en"})
    assert _language_for(ha, "ana") == "it"
    assert _language_for(ha, "bob") == "it"
    assert ha.info_calls == 0, "a chosen language does not ask Home Assistant"


def test_each_browser_is_sent_the_language_of_its_own_user() -> None:
    async def scenario() -> tuple[str, str]:
        ha = FakeHA("auto", home="de", profiles={"ana": "it"})
        hub = Hub(ha)  # type: ignore[arg-type]
        ana, bob = FakeSocket(), FakeSocket()
        hub.browsers = {ana: "ana", bob: "bob"}  # type: ignore[assignment]
        await hub.broadcast_settings()
        first = [m for m in ana.sent if m.get("type") == "theme"][-1]
        second = [m for m in bob.sent if m.get("type") == "theme"][-1]
        return str(first["language"]), str(second["language"])

    assert asyncio.run(scenario()) == ("it", "de")
