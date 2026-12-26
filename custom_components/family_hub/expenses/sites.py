"""Where to compare offers, by country (``data/compare_sites.json``), and the ready-made entries.

Only addresses: Family Hub does not compare, and does not say what is better. A file
``family_hub/compare_sites.json`` in Home Assistant's configuration folder changes the list.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from urllib.parse import quote_plus

DATA = Path(__file__).parent / "data"


def load(name: str, own: Path | None = None) -> tuple[dict[str, Any], bool]:
    """A file of the integration, with the family's own on top (countries, letters, languages one
    by one). The second value is False when the family's file cannot be read: it is left out."""
    base = json.loads((DATA / f"{name}.json").read_text("utf-8"))
    if own is None or not own.is_file():
        return base, True
    try:
        extra = json.loads(own.read_text("utf-8"))
        if not isinstance(extra, dict):
            raise ValueError
        merged = _merge(base, extra)
        check(name, merged)
        return merged, True
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return base, False


def _merge(base: dict[str, Any], extra: dict[str, Any]) -> dict[str, Any]:
    result = dict(base)
    for key, value in extra.items():
        old = result.get(key)
        result[key] = (
            _merge(old, value) if isinstance(old, dict) and isinstance(value, dict) else value
        )
    return result


def check(name: str, data: dict[str, Any]) -> None:
    """Raise when a file does not have what is read from it."""
    if name == "letters":
        for letter in data["letters"].values():
            whole = {**data["letters"]["en"], **letter}
            for key in (
                "place_date",
                "effect",
                "effect_unknown",
                "greeting",
                "closing",
                "contract_line",
                "customer_line",
                "confirm",
                "debit",
            ):
                if not isinstance(whole[key], str):
                    raise TypeError(key)
            for words in whole["variants"].values():
                if not isinstance(words["subject"], str) or not all(
                    isinstance(part, str) for part in words["body"]
                ):
                    raise TypeError("variants")
            if set(whole["variants"]) != {"ordinary", "price", "move", "death", "chase"}:
                raise KeyError("variants")
    elif name == "compare_sites":
        for sites in [
            data["fallback"],
            *(s for c in data["countries"].values() for s in c.values()),
        ]:
            for site in sites:
                if not site["name"] or not site["url"].startswith("https://"):
                    raise ValueError("url")


def country_code(sites: dict[str, Any], written: str, home: str | None) -> str:
    """The two letters of the family's country: what it wrote ("Germania", "Deutschland", "DE"),
    else Home Assistant's own. "" when neither says."""
    text = written.strip()
    if len(text) == 2 and text.isalpha():
        return text.upper()
    for code, names in sites.get("names", {}).items():
        if text.casefold() in names:
            return str(code)
    return str(home or "").upper()


def alternatives(
    sites: dict[str, Any], country: str, category: str, provider: str, language: str
) -> list[dict[str, str]]:
    """The sites for a kind of expense, then a web search already filled in."""
    here = sites["countries"].get(country, {})
    found = [{"name": s["name"], "url": s["url"]} for s in here.get(category, here.get("*", []))]
    words = sites["searches"].get(language) or sites["searches"]["en"]
    search = words.get(category) or words["*"]
    text = search.replace("{provider}", provider).strip()
    for site in sites["fallback"]:
        found.append(
            {"name": site["name"], "url": site["url"].replace("{query}", quote_plus(text))}
        )
    return found


def presets(language: str) -> list[dict[str, Any]]:
    """The ready-made entries, named in a language; amounts are always empty."""
    rows, _ = load("presets")
    return [
        {
            **{k: v for k, v in row.items() if k != "name"},
            "name": row["name"].get(language) or row["name"]["en"],
        }
        for row in rows["presets"]
    ]
