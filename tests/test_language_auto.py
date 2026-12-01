"""0.12.0: "Come Home Assistant". A family can let its language follow Home Assistant: the wall page
uses the language of the Home Assistant user who opens it (their profile), and everything else
(notifications, reminders, Alexa, generated texts) uses Home Assistant's language. A language the
family chose stays as it is when Home Assistant's changes. A new family starts with this choice."""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.components.frontend import storage as frontend_storage
from homeassistant.core import HomeAssistant

from custom_components.family_hub import api, user_language
from custom_components.family_hub.config_flow import user_schema
from custom_components.family_hub.const import CONF_LANGUAGE, LANGUAGE_AUTO, family_language
from tests.test_external import _setup
from tests.test_language import _defaults


def test_a_chosen_language_wins_over_home_assistant() -> None:
    assert family_language("it", "de") == "it"
    assert family_language("en", "de") == "en"


@pytest.mark.parametrize(
    ("home", "expected"),
    [("de", "de"), ("de-AT", "de"), ("it-CH", "it"), ("fr", "en"), ("", "en"), (None, "en")],
)
def test_come_home_assistant_follows_home_assistant(home: str | None, expected: str) -> None:
    assert family_language(LANGUAGE_AUTO, home) == expected
    assert family_language(None, home) == expected


async def test_reminders_and_summaries_use_home_assistants_language(hass: HomeAssistant) -> None:
    hass.config.language = "de"
    entry = await _setup(hass, [], {}, extra={CONF_LANGUAGE: LANGUAGE_AUTO})
    assert entry.runtime_data.external.language() == "de"
    hass.config.language = "fr"
    assert entry.runtime_data.external.language() == "en"


async def test_a_chosen_language_stays_when_home_assistants_changes(hass: HomeAssistant) -> None:
    hass.config.language = "de"
    entry = await _setup(hass, [], {}, extra={CONF_LANGUAGE: "it"})
    hass.config.language = "en"
    assert entry.runtime_data.external.language() == "it"


def test_a_new_family_starts_with_come_home_assistant(hass: HomeAssistant) -> None:
    assert _defaults(user_schema(hass).schema)[CONF_LANGUAGE] == LANGUAGE_AUTO


async def test_the_profile_language_of_a_user_is_read(
    hass: HomeAssistant, monkeypatch: Any
) -> None:
    profiles = {"ana": {"language": {"language": "it"}}, "bob": {"language": {"language": "fr"}}}

    async def fake_store(_hass: HomeAssistant, user_id: str) -> tuple[dict[str, Any], None]:
        return profiles.get(user_id, {}), None

    monkeypatch.setattr(frontend_storage, "async_user_store", fake_store)
    assert await user_language.user_profile_language(hass, "ana") == "it"
    assert await user_language.user_profile_language(hass, "bob") is None, "fr has no text"
    assert await user_language.user_profile_language(hass, "carla") is None
    assert await user_language.user_profile_language(hass, None) is None


async def test_the_page_asks_for_the_language_of_the_user_in_front_of_it(
    hass: HomeAssistant, hass_ws_client: Any, monkeypatch: Any
) -> None:
    hass.config.language = "de"
    await _setup(hass, [], {}, extra={CONF_LANGUAGE: LANGUAGE_AUTO})

    async def profile(_hass: HomeAssistant, user_id: Any) -> str | None:
        return {"ana": "it"}.get(user_id)

    monkeypatch.setattr(api, "user_profile_language", profile)
    ws = await hass_ws_client(hass)
    await ws.send_json({"id": 1, "type": "family_hub/info", "user_id": "ana"})
    assert (await ws.receive_json())["result"]["language"] == "it"
    await ws.send_json({"id": 2, "type": "family_hub/info", "user_id": "bob"})
    assert (await ws.receive_json())["result"]["language"] == "de", "no profile: Home Assistant's"
    await ws.send_json({"id": 3, "type": "family_hub/info"})
    assert (await ws.receive_json())["result"]["language"] == "de"
