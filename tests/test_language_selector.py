"""The first form offers the languages by their own names, not as bare codes, and "Come Home
Assistant" is named in every language the integration has."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.family_hub.const import CONF_LANGUAGE, DOMAIN

COMPONENT = Path(__file__).resolve().parent.parent / "custom_components" / "family_hub"


async def test_language_field_shows_names(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    schema = result["data_schema"].schema
    (field,) = [key for key in schema if key == CONF_LANGUAGE]
    config = schema[field].config
    assert config["options"] == ["auto", "it", "de", "en"]
    assert config["translation_key"] == "language"


@pytest.mark.parametrize("language", ["it", "de", "en"])
def test_every_language_names_the_choices(language: str) -> None:
    """Each translation names the choices: Come Home Assistant, and the three languages."""
    path = COMPONENT / "translations" / f"{language}.json"
    names = json.loads(path.read_text(encoding="utf-8"))["selector"]["language"]["options"]
    assert set(names) == {"auto", "it", "de", "en"}
    assert all(names.values()), "no empty label"
    assert names["it"] == "Italiano" and names["de"] == "Deutsch" and names["en"] == "English"
