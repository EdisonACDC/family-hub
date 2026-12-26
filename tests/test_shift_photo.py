"""0.13.0b1: shifts from a photo of the work table.

The AI is simulated by an ``ai_task.generate_data`` action that answers what a model would. The
photo is never kept, never logged and goes only to that action; only the person's own row is
written down. Names are invented ("Colleganomesegreto" is a colleague that must never appear).
"""

from __future__ import annotations

import asyncio
import json
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest
from aiohttp.test_utils import TestClient
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
from test_guests import (  # noqa: F401 - the fixtures are used by name
    API,
    _activate,
    _auth,
    _invite,
    _manager,
    _unlimited,
    _ws,
    client,
    family,  # noqa: F811
    fresh_limits,
    no_real_push,
)

from custom_components.family_hub.const import DOMAIN, OPT_SHIFTS
from custom_components.family_hub.shift_photo import (
    MAX_IMAGE_BYTES,
    TEXTS,
    ShiftPhotoError,
    ShiftPhotoManager,
    final_error,
    read_instructions,
    read_structure,
)
from custom_components.family_hub.shift_photo_dates import (
    Reading,
    Row,
    lookalike_code,
    norm_code,
    read_rows,
    resolve_dates,
    sniff_image,
)
from custom_components.family_hub.shifts import ShiftError, clean_shifts

URL = "/api/family_hub/shifts_photo/"
PHONE = "mobile_app_telefono_mamma"
JPEG = b"\xff\xd8\xff\xe0" + b"photo-of-the-table-Colleganomesegreto" * 20
TODAY = date(2026, 12, 20)
MODELS = [
    {
        "id": "m",
        "name": "Mattina",
        "start": "06:00",
        "end": "14:00",
        "category": "lavoro",
        "code": "F",
    },
    {
        "id": "p",
        "name": "Pomeriggio",
        "start": "14:00",
        "end": "22:00",
        "category": "lavoro",
        "code": "S",
    },
    {
        "id": "n",
        "name": "Notte",
        "start": "22:00",
        "end": "06:00",
        "category": "lavoro",
        "code": "N",
    },
]


@pytest.fixture
def expected_lingering_timers() -> bool:
    return True


def _logged(caplog: pytest.LogCaptureFixture) -> str:
    """Everything logged, except the test library's fake storage (which logs what it is given)."""
    return " | ".join(
        r.getMessage()
        for r in caplog.records
        if not r.name.startswith(("homeassistant.components.websocket_api", "pytest_homeassistant"))
    )


class FakeAI:
    """Stands for the AI Task entity: answers what it is told to, and looks at the picture it is
    given, to show where it was and that it was the right one."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.error = "failed reading Colleganomesegreto"
        self.answer: Any = {}
        self.calls: list[dict[str, Any]] = []
        self.seen: list[tuple[Path, bytes]] = []
        self.fail = False
        self.fail_times = 0  # the AI is busy (503) this many times, then answers

    async def __call__(self, call: ServiceCall) -> dict[str, Any]:
        self.calls.append(dict(call.data))
        attachment = call.data["attachments"][0]
        key, name = attachment["media_content_id"].split("/")[-2:]
        path = Path(self.hass.config.media_dirs[key]) / name
        self.seen.append((path, path.read_bytes()))
        if self.fail_times:
            self.fail_times -= 1
            raise HomeAssistantError("503 high demand Colleganomesegreto")
        if self.fail:
            raise HomeAssistantError(self.error)
        return {"conversation_id": "c1", "data": self.answer}


def table(rows: list[tuple[Any, ...]], **extra: Any) -> dict[str, Any]:
    """An answer of the AI: (date, code[, certainty[, weekday[, rest]]]) per day."""
    days = []
    for row in rows:
        item: dict[str, Any] = {"date": row[0], "code": row[1], "certainty": "high"}
        if len(row) > 2:
            item["certainty"] = row[2]
        if len(row) > 3 and row[3]:
            item["weekday"] = row[3]
        if len(row) > 4 and row[4]:
            item["rest"] = True
        days.append(item)
    return {"is_shift_roster": True, "person_found": True, "days": days, **extra}


@pytest.fixture
async def ai(hass: HomeAssistant) -> FakeAI:
    fake = FakeAI(hass)

    async def handler(call: ServiceCall) -> dict[str, Any]:
        return await fake(call)

    hass.services.async_register(
        "ai_task", "generate_data", handler, supports_response=SupportsResponse.ONLY
    )
    return fake


@pytest.fixture
def phone(hass: HomeAssistant) -> list[ServiceCall]:
    return async_mock_service(hass, "notify", PHONE)


async def _setup(hass: HomeAssistant, family: MockConfigEntry) -> ShiftPhotoManager:  # noqa: F811
    """Mamma has the three models and is called "M. Rossi" in the table."""
    hass.config_entries.async_update_entry(
        family, options={**family.options, OPT_SHIFTS: {"mamma": MODELS}}
    )
    await hass.async_block_till_done()
    manager: ShiftPhotoManager = family.runtime_data.shift_photo
    manager.today = TODAY
    await manager.async_save_entity("ai_task.fake")
    await manager.async_save_person("mamma", name="M. Rossi", aliases=["Rossi M.", "Maria R."])
    return manager


def _shifts(family: MockConfigEntry) -> dict[str, dict[str, Any]]:  # noqa: F811
    """The shift events of Mamma by day."""
    return {
        r["start"][:10]: r
        for r in family.runtime_data.store.events.values()
        if r.get("shift_id") and "mamma" in r["persons"]
    }


# ----- the dates -----------------------------------------------------------------------------


def _reading(
    rows: list[tuple[Any, ...]], month: int | None = None, year: int | None = None
) -> Reading:
    return Reading(
        [Row(str(r[0]), r[1] if len(r) > 1 else None, "F", False, True) for r in rows], month, year
    )


def test_a_whole_date_needs_nothing_else() -> None:
    result = resolve_dates(_reading([("2027-01-14",), ("14/01/2027",), ("15.01.27",)]), TODAY)
    assert result.dates == [date(2027, 1, 14), date(2027, 1, 14), date(2027, 1, 15)]


def test_days_with_the_month_in_the_table() -> None:
    result = resolve_dates(_reading([(1,), (2,), (31,)], month=1, year=2027), TODAY)
    assert result.dates == [date(2027, 1, 1), date(2027, 1, 2), date(2027, 1, 31)]


def test_the_nearest_year_when_only_the_month_is_printed() -> None:
    result = resolve_dates(_reading([(5,), (6,)], month=1), TODAY)
    assert result.dates == [date(2027, 1, 5), date(2027, 1, 6)]


def test_a_week_across_two_months_with_weekdays() -> None:
    # 30 Dec 2026 is a Wednesday: the nearest month whose days fall on these weekdays.
    result = resolve_dates(_reading([(30, 3), (31, 4), (1, 5), (2, 6), (3, 7)]), TODAY)
    assert result.dates == [
        date(2026, 12, 30),
        date(2026, 12, 31),
        date(2027, 1, 1),
        date(2027, 1, 2),
        date(2027, 1, 3),
    ]


def test_a_week_in_a_month_after_the_current_one() -> None:
    # 13 Jan 2027 is a Wednesday, 14 a Thursday, 15 a Friday.
    result = resolve_dates(_reading([(13, 3), (14, 4), (15, 5)]), TODAY)
    assert result.dates == [date(2027, 1, 13), date(2027, 1, 14), date(2027, 1, 15)]


def test_no_month_and_no_weekdays_is_ambiguous() -> None:
    result = resolve_dates(_reading([(1,), (2,), (3,)]), TODAY)
    assert result.dates == [] and result.ambiguous[0] == (2026, 12)


def test_the_person_can_choose_the_month() -> None:
    result = resolve_dates(_reading([(1,), (2,)]), TODAY, forced=(2027, 3))
    assert result.dates == [date(2027, 3, 1), date(2027, 3, 2)]


def test_an_impossible_day_is_a_row_without_a_date() -> None:
    result = resolve_dates(_reading([(30,), (31,)], month=2, year=2027), TODAY)
    assert result.dates == [None, None]


def test_the_answer_of_the_ai_is_checked() -> None:
    assert read_rows("text") is None
    assert read_rows({"is_shift_roster": False, "person_found": True, "days": []}) is None
    assert read_rows({"is_shift_roster": True, "person_found": False, "days": []}) is None
    reading = read_rows(
        {
            "is_shift_roster": True,
            "person_found": True,
            "month": 13,
            "year": "2027",
            "days": [
                {"date": "1", "code": "F", "certainty": "high", "weekday": 9},
                "not a row",
                {"date": "2", "code": "x" * 80, "certainty": "low"},
            ],
        }
    )
    assert reading is not None and reading.month is None and reading.year == 2027
    assert len(reading.rows) == 2 and reading.rows[0].weekday is None
    assert len(reading.rows[1].code) == 30 and not reading.rows[1].certain


def test_only_pictures_are_pictures() -> None:
    assert sniff_image(JPEG) == "image/jpeg"
    assert sniff_image(b"\x89PNG\r\n\x1a\n" + b"0" * 20) == "image/png"
    assert sniff_image(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "image/webp"
    assert sniff_image(b"\x00\x00\x00\x18ftypheic" + b"0" * 8) == "image/heic"
    assert sniff_image(b"<html>not a picture</html>") is None
    assert sniff_image(b"%PDF-1.7") is None


def test_codes_are_compared_without_case_and_spaces() -> None:
    assert norm_code(" f. ") == norm_code("F") == "f"
    assert norm_code("6 - 14") == norm_code("6-14") == norm_code("6/14")
    assert {norm_code(c) for c in ("M.P", "MP", "M P", "m-p", "M/P", "M\u2013P.")} == {"mp"}
    assert norm_code("") == norm_code(None) == "" and norm_code(" - ") == "-"
    assert norm_code("M1P") != norm_code("MIP") and norm_code("N2") != norm_code("N")
    assert len({lookalike_code(c) for c in ("M1.P", "MIP", "mlp")}) == 1
    assert lookalike_code("N0") == lookalike_code("NO") != lookalike_code("N2")


def test_the_code_of_a_shift_type() -> None:
    base = {"name": "A", "start": "06:00", "end": "14:00", "category": "lavoro"}
    assert clean_shifts([{**base, "code": " F "}], {"lavoro"})[0]["code"] == "F"
    assert "code" not in clean_shifts([base], {"lavoro"})[0]
    other = {**base, "name": "B", "code": "f."}
    with pytest.raises(ShiftError):
        clean_shifts([{**base, "code": "F"}, other], {"lavoro"})
    with pytest.raises(ShiftError):
        clean_shifts([{**base, "code": "x" * 21}], {"lavoro"})


def test_the_question_to_the_ai_has_what_it_needs_and_nothing_more() -> None:
    structure = read_structure()
    assert set(structure) == {"is_shift_roster", "person_found", "month", "year", "days"}
    fields = structure["days"]["selector"]["object"]["fields"]
    assert set(fields) == {"date", "weekday", "code", "rest", "certainty"}
    text = read_instructions(
        "M. Rossi",
        ["Maria R."],
        [{"code": "F", "name": "Mattina", "start": "06:00", "end": "14:00"}],
        None,
    )
    for needed in ("M. Rossi", "Maria R.", '"F"', "Mattina", "any language", "weekly or monthly"):
        assert needed in text
    assert "one row per person" in text and "one column per person" in text


# ----- the reading and the writing ---------------------------------------------------------------


async def test_a_monthly_table_goes_into_the_shifts(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    ai.answer = table(
        [(1, "F"), (2, "S"), (3, "N"), (4, "R", "high", None, True)], month=1, year=2027
    )
    result = await manager.async_import("mamma", JPEG, source="app", who="Pannello")
    assert result["status"] == "done" and result["days_inserted"] == 4
    shifts = _shifts(family)
    assert sorted(shifts) == ["2027-01-01", "2027-01-02", "2027-01-03"]  # the day off is empty
    assert (
        shifts["2027-01-01"]["summary"] == "Mattina"
        and shifts["2027-01-01"]["category"] == "lavoro"
    )
    assert shifts["2027-01-03"]["end"][:10] == "2027-01-04"  # the night ends the next morning
    # The notice, for her phone, with the button that undoes it.
    (call,) = phone
    assert call.data["message"] == "Turni di gennaio inseriti: 4 giorni"
    assert call.data["data"]["actions"][0]["title"] == "Annulla"
    state = manager.state()
    assert state["history"][0]["days"] == 4 and state["history"][0]["can_undo"]
    assert state["history"][0]["who"] == "Pannello" and state["history"][0]["months"] == ["2027-01"]


async def test_a_weekly_table_without_the_month(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    ai.answer = table(
        [(30, "F", "high", 3), (31, "S", "high", 4), (1, "N", "high", 5), (2, "F", "high", 6)]
    )
    await manager.async_import("mamma", JPEG, source="share")
    assert sorted(_shifts(family)) == ["2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02"]
    assert "dicembre / gennaio" in phone[0].data["message"].replace(
        "dicembre / gennaio", "dicembre / gennaio"
    )


async def test_the_table_of_another_language_and_layout_is_the_same_to_us(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    """A German table with the people in columns: the AI reads the person's column and gives
    the same rows; the codes are the ones of the person's models ("F" or the name "Notte")."""
    manager = await _setup(hass, family)
    ai.answer = table([("05.01.2027", "f."), ("06.01.2027", "Notte"), ("07.01.2027", "S")])
    await manager.async_import("mamma", JPEG, source="app")
    shifts = _shifts(family)
    assert shifts["2027-01-05"]["summary"] == "Mattina"
    assert shifts["2027-01-06"]["summary"] == "Notte"
    assert shifts["2027-01-07"]["summary"] == "Pomeriggio"


async def test_an_unknown_code_is_asked_and_then_learned(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    ai.answer = table([("13/01/2027", "F"), ("14/01/2027", "SP")])
    result = await manager.async_import("mamma", JPEG, source="app")
    assert result["days_inserted"] == 1 and result["doubts"] == 1
    assert sorted(_shifts(family)) == ["2027-01-13"]  # the doubtful day is not written
    (done, ask) = phone
    assert "(1 da controllare)" in done.data["message"]
    assert ask.data["message"] == "Il 14/01 c'è «SP»: che turno è?"
    buttons = [a["title"] for a in ask.data["data"]["actions"]]
    assert buttons == ["Mattina", "Pomeriggio", "Riposo"]
    (question,) = manager.state()["questions"]
    assert question["code"] == "SP" and question["dates"] == ["2027-01-14"]
    # The answer writes the day and teaches the code.
    await manager.async_answer(question["id"], "p")
    assert _shifts(family)["2027-01-14"]["summary"] == "Pomeriggio"
    assert manager.state()["questions"] == []
    ai.answer = table([("20/01/2027", "sp")])
    result = await manager.async_import("mamma", JPEG + b"x", source="app")
    assert result["doubts"] == 0 and _shifts(family)["2027-01-20"]["summary"] == "Pomeriggio"


async def _named(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    *names: str,
    **codes: str,
) -> ShiftPhotoManager:
    """Mamma's shift types have these names; a code only where one is given (by name)."""
    manager = await _setup(hass, family)
    types = [
        {"id": f"t{n}", "name": name, "start": "06:00", "end": "14:00", "category": "lavoro"}
        | ({"code": codes[name]} if name in codes else {})
        for n, name in enumerate(names)
    ]
    hass.config_entries.async_update_entry(
        family, options={**family.options, OPT_SHIFTS: {"mamma": types}}
    )
    await hass.async_block_till_done()
    manager = family.runtime_data.shift_photo
    manager.today = TODAY
    return manager


async def test_types_without_a_code_go_by_their_name_dots_or_not(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
) -> None:
    """Seen live: the table prints M.P, P.P, MC.P, MI.P and N2; the AI read MP, PP, MCP, M1P."""
    manager = await _named(hass, family, "M.P", "P.P", "MC.P", "MI.P", "N2")
    read = ["MP", "PP", "MCP", "M1P", "N2", "M.P", "m p", "MI.P"]
    ai.answer = table([(f"{n + 11}/01/2027", code) for n, code in enumerate(read)])
    result = await manager.async_import("mamma", JPEG, source="app")
    assert result["doubts"] == 0 and manager.state()["questions"] == []
    written = _shifts(family)
    assert [written[f"2027-01-{n + 11}"]["summary"] for n in range(len(read))] == [
        "M.P", "P.P", "MC.P", "MI.P", "N2", "M.P", "M.P", "MI.P",
    ]  # fmt: skip
    # The AI is told these codes, and to copy them with their dots.
    asked = ai.calls[-1]["instructions"]
    for name in ("M.P", "P.P", "MC.P", "MI.P", "N2"):
        assert f'"{name}" = "{name}" (06:00-14:00)' in asked
    assert "copy the code exactly as printed, dots included" in asked


async def test_two_types_equal_without_dots_stay_a_question(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
) -> None:
    manager = await _named(hass, family, "M.P", "MP", "N2")
    ai.answer = table([("13/01/2027", "MP"), ("14/01/2027", "M.P"), ("15/01/2027", "N2")])
    result = await manager.async_import("mamma", JPEG, source="app")
    assert result["doubts"] == 2 and sorted(_shifts(family)) == ["2027-01-15"]
    # Each day has its own question, and the answer to one decides nothing about the next.
    first, second = manager.state()["questions"]
    assert (first["dates"], second["dates"]) == (["2027-01-13"], ["2027-01-14"])
    await manager.async_answer(first["id"], "t1")
    assert _shifts(family)["2027-01-13"]["summary"] == "MP"
    assert "2027-01-14" not in _shifts(family) and manager.data["learned"] == {}
    ai.answer = table([("20/01/2027", "MP")])
    result = await manager.async_import("mamma", JPEG + b"x", source="app")
    assert result["doubts"] == 1 and "2027-01-20" not in _shifts(family)


async def test_a_mixed_up_character_counts_only_when_one_type_fits(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
) -> None:
    manager = await _named(hass, family, "MI.P", "ML.P", "N0", "Lunga", Lunga="G1")
    ai.answer = table(
        [
            ("11/01/2027", "M1P"),  # MI.P or ML.P?
            ("12/01/2027", "MIP"),  # is MI.P
            ("13/01/2027", "NO"),
            ("14/01/2027", "GI"),
            ("15/01/2027", "lunga"),  # its name, though it has a code
            ("16/01/2027", "N8"),
        ]
    )
    result = await manager.async_import("mamma", JPEG, source="app")
    assert {day[-2:]: r["summary"] for day, r in _shifts(family).items()} == {
        "12": "MI.P",
        "13": "N0",
        "14": "Lunga",
        "15": "Lunga",
    }
    assert result["doubts"] == 2
    assert [q["code"] for q in manager.state()["questions"]] == ["M1P", "N8"]


async def test_what_was_answered_still_counts(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
) -> None:
    """Answers kept by an older version ("s 1", with its space), and one that a similar code
    must not overrule."""
    manager = await _named(hass, family, "M.P", "SI")
    manager.data["learned"] = {"mamma": {"x 9": "t0", "s1": "", "gone": "deleted"}}
    ai.answer = table([("13/01/2027", "X9"), ("14/01/2027", "S1"), ("15/01/2027", "SL")])
    result = await manager.async_import("mamma", JPEG, source="app")
    assert {d: r["summary"] for d, r in _shifts(family).items()} == {"2027-01-13": "M.P"}
    # S1 is a learned day off; SL is like both S1 and SI, so it is asked.
    assert result["doubts"] == 1 and manager.state()["questions"][0]["code"] == "SL"


async def test_an_unknown_code_can_be_a_day_off_or_ignored(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    ai.answer = table([("13/01/2027", "F"), ("14/01/2027", "FR"), ("15/01/2027", "??")])
    await manager.async_import("mamma", JPEG, source="app")
    first, second = sorted(manager.state()["questions"], key=lambda q: q["code"])
    await manager.async_answer(first["id"], "ignore")
    await manager.async_answer(second["id"], "rest")
    assert sorted(_shifts(family)) == ["2027-01-13"]
    ai.answer = table([("20/01/2027", "fr")])
    result = await manager.async_import("mamma", JPEG + b"y", source="app")
    assert result["status"] == "done" and result["doubts"] == 0  # "FR" is a day off now


async def test_an_unclear_day_is_asked_and_does_not_teach_the_code(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    ai.answer = table([("13/01/2027", "F"), ("14/01/2027", "S", "low")])
    result = await manager.async_import("mamma", JPEG, source="app")
    assert result["days_inserted"] == 1 and result["doubts"] == 1
    assert "non è chiaro" in phone[1].data["message"]
    (question,) = manager.state()["questions"]
    assert question["kind"] == "read"
    await manager.async_answer(question["id"], "n")
    assert _shifts(family)["2027-01-14"]["summary"] == "Notte"
    assert manager.data["learned"] == {}


async def test_a_photo_that_is_not_a_table_or_has_not_the_person_is_ignored_in_silence(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
    caplog: pytest.LogCaptureFixture,
) -> None:
    manager = await _setup(hass, family)
    ai.answer = {"is_shift_roster": False, "person_found": False, "days": []}
    assert (await manager.async_import("mamma", JPEG, source="url"))["status"] == "ignored"
    ai.answer = {"is_shift_roster": True, "person_found": False, "days": []}
    assert (await manager.async_import("mamma", JPEG + b"1", source="url"))["status"] == "ignored"
    ai.answer = "just words"
    assert (await manager.async_import("mamma", JPEG + b"2", source="url"))["status"] == "ignored"
    assert phone == [] and _shifts(family) == {} and manager.state()["history"] == []
    assert "Rossi" not in _logged(caplog) and "Colleganomesegreto" not in _logged(caplog)


async def test_an_ambiguous_month_is_asked(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    ai.answer = table([(1, "F"), (2, "S"), (3, "N")])
    result = await manager.async_import("mamma", JPEG, source="app")
    assert result["status"] == "needs_month" and _shifts(family) == {}
    (question,) = manager.state()["questions"]
    assert question["kind"] == "month" and question["candidates"][0] == "2026-12"
    assert phone[0].data["message"] == "Di che mese è la tabella dei turni?"
    assert len(phone[0].data["data"]["actions"]) == 3
    answer = await manager.async_answer(question["id"], "2027-01")
    assert answer["status"] == "done" and sorted(_shifts(family)) == [
        "2027-01-01",
        "2027-01-02",
        "2027-01-03",
    ]
    assert manager.state()["questions"] == []


async def test_only_the_days_of_the_photo_are_replaced(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    ai.answer = table([(1, "F"), (2, "F"), (3, "F"), (10, "F")], month=1, year=2027)
    await manager.async_import("mamma", JPEG, source="app")
    before_ten = _shifts(family)["2027-01-10"]["uid"]
    # A corrected table for the first days only.
    ai.answer = table([(1, "S"), (2, "N"), (3, "R", "high", None, True)], month=1, year=2027)
    await manager.async_import("mamma", JPEG + b"corrected", source="app")
    shifts = _shifts(family)
    assert shifts["2027-01-01"]["summary"] == "Pomeriggio"
    assert shifts["2027-01-02"]["summary"] == "Notte"
    assert "2027-01-03" not in shifts  # a day off takes the old shift away
    assert shifts["2027-01-10"]["uid"] == before_ten  # a day that is not in the photo stays
    # Another person's shift on the same day is left alone.
    assert len([r for r in family.runtime_data.store.events.values() if r.get("shift_id")]) == 3


async def test_the_same_photo_twice_adds_nothing(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    ai.answer = table([(1, "F")], month=1, year=2027)
    await manager.async_import("mamma", JPEG, source="app")
    again = await manager.async_import("mamma", JPEG, source="share")
    assert again["status"] == "duplicate" and len(ai.calls) == 1 and len(phone) == 1
    assert len(manager.state()["history"]) == 1


async def test_undo_puts_back_exactly_what_was_there(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    ai.answer = table([(1, "F"), (2, "F")], month=1, year=2027)
    await manager.async_import("mamma", JPEG, source="app")
    old = {day: dict(record) for day, record in _shifts(family).items()}
    ai.answer = table([(1, "N"), (2, "R", "high", None, True), (3, "S")], month=1, year=2027)
    result = await manager.async_import("mamma", JPEG + b"new", source="app")
    assert _shifts(family)["2027-01-01"]["summary"] == "Notte"
    await manager.async_undo(result["history"])
    assert _shifts(family) == old
    row = manager.state()["history"][0]
    assert row["status"] == "undone" and not row["can_undo"]
    with pytest.raises(ShiftPhotoError):
        await manager.async_undo(result["history"])
    assert "annullati" in phone[-1].data["message"]


async def test_undo_lasts_a_week(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    ai.answer = table([(1, "F")], month=1, year=2027)
    result = await manager.async_import("mamma", JPEG, source="app")
    (row,) = manager.data["history"]
    row["at"] = (dt_now() - timedelta(days=8)).isoformat()
    await manager.async_save()
    assert manager.state()["history"][0]["can_undo"] is False
    with pytest.raises(ShiftPhotoError):
        await manager.async_undo(result["history"])
    assert "2027-01-01" in _shifts(family)


def dt_now() -> Any:
    from homeassistant.util import dt as dt_util  # noqa: PLC0415

    return dt_util.utcnow()


async def test_with_the_switch_off_nothing_is_written_until_a_tap(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    await manager.async_save_person("mamma", auto=False)
    ai.answer = table([(1, "F"), (2, "S")], month=1, year=2027)
    result = await manager.async_import("mamma", JPEG, source="app")
    assert result["status"] == "pending" and _shifts(family) == {}
    assert phone[0].data["data"]["actions"][0]["title"] == "Inserisci"
    (row,) = manager.state()["history"]
    assert row["can_confirm"]
    await manager.async_handle_action(phone[0].data["data"]["actions"][0]["action"])
    assert sorted(_shifts(family)) == ["2027-01-01", "2027-01-02"]


async def test_the_buttons_of_the_notices_work(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    ai.answer = table([(1, "F"), (2, "XX")], month=1, year=2027)
    await manager.async_import("mamma", JPEG, source="app")
    undo = phone[0].data["data"]["actions"][0]["action"]
    answer = phone[1].data["data"]["actions"][1]["action"]
    await manager.async_handle_action(answer)
    assert "2027-01-02" in _shifts(family)
    await manager.async_handle_action(undo)
    assert _shifts(family) == {}
    await manager.async_handle_action("FHS_Q_unknown_p")  # an old button: nothing happens


async def test_notices_follow_the_family_language(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    hass.config_entries.async_update_entry(family, options={**family.options, "language": "de"})
    manager = await _setup(hass, family)
    ai.answer = table([(1, "F")], month=1, year=2027)
    await manager.async_import("mamma", JPEG, source="app")
    assert phone[0].data["message"] == "Schichten für Januar eingetragen: 1 Tage"
    assert phone[0].data["data"]["actions"][0]["title"] == "Rückgängig"


# ----- privacy ----------------------------------------------------------------------------------------  # noqa: E501


async def test_the_photo_is_never_kept(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(0)
    manager = await _setup(hass, family)
    ai.answer = table([(1, "F"), (2, "XX")], month=1, year=2027)
    await manager.async_import("mamma", JPEG, source="app")
    # The AI was given the right picture, in a private file that is gone now.
    (path, content) = ai.seen[0]
    assert content == JPEG and not path.exists() and not path.parent.exists()
    assert not [k for k in hass.config.media_dirs if k.startswith("family_hub_photos")]
    # Nothing of the picture or of the colleagues in what is kept, in the notices or in a log.
    kept = json.dumps(manager.data) + json.dumps([c.data for c in phone], default=str)
    assert "Colleganomesegreto" not in kept and "photo-of-the-table" not in kept
    assert "Colleganomesegreto" not in _logged(caplog) and "Rossi" not in _logged(caplog)
    # The question to the AI has this person's name and nobody else's.
    assert "M. Rossi" in ai.calls[0]["instructions"] and "Sofia" not in ai.calls[0]["instructions"]
    assert ai.calls[0]["entity_id"] == "ai_task.fake"


async def test_a_failed_reading_leaves_no_file_and_no_names_in_the_log(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(0)
    manager = await _setup(hass, family)
    ai.fail = True
    with pytest.raises(ShiftPhotoError) as err:
        await manager.async_import("mamma", JPEG, source="app")
    assert err.value.code == "read_failed"
    (path, _content) = ai.seen[0]
    assert not path.exists() and not path.parent.exists()
    assert not [k for k in hass.config.media_dirs if k.startswith("family_hub_photos")]
    assert "Colleganomesegreto" not in _logged(caplog)
    assert (
        phone[0].data["message"]
        == "Non sono riuscito a leggere la foto dei turni: mandala di nuovo."
    )
    assert manager.data["hashes"] == {}  # a failed reading is tried again with the same photo


async def test_nothing_is_read_without_the_name_or_the_ai(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
) -> None:
    manager: ShiftPhotoManager = family.runtime_data.shift_photo
    with pytest.raises(ShiftPhotoError) as err:
        await manager.async_import("mamma", JPEG, source="app")
    assert err.value.code == "no_ai"
    await manager.async_save_entity("ai_task.fake")
    with pytest.raises(ShiftPhotoError) as err:
        await manager.async_import("mamma", JPEG, source="app")
    assert err.value.code == "no_name"
    assert ai.calls == []


async def test_size_and_type_limits(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
) -> None:
    manager = await _setup(hass, family)
    with pytest.raises(ShiftPhotoError) as err:
        await manager.async_import("mamma", JPEG + b"0" * MAX_IMAGE_BYTES, source="app")
    assert (err.value.code, err.value.status) == ("too_large", 413)
    with pytest.raises(ShiftPhotoError) as err:
        await manager.async_import("mamma", b"%PDF-1.7 this is not a picture", source="app")
    assert (err.value.code, err.value.status) == ("not_image", 415)
    with pytest.raises(ShiftPhotoError) as err:
        await manager.async_import("nobody", JPEG, source="app")
    assert err.value.status == 404
    assert ai.calls == []


async def test_only_ai_entities_that_read_pictures_are_offered(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
) -> None:
    hass.states.async_set("ai_task.with_pictures", "unknown", {"supported_features": 3})
    hass.states.async_set("ai_task.text_only", "unknown", {"supported_features": 1})
    hass.states.async_set("ai_task.images_only", "unknown", {"supported_features": 4})
    hass.states.async_set("light.not_ai", "on", {"supported_features": 3})
    manager: ShiftPhotoManager = family.runtime_data.shift_photo
    assert [e["entity_id"] for e in manager.state()["entities"]] == ["ai_task.with_pictures"]
    with pytest.raises(ShiftPhotoError):
        await manager.async_save_entity("light.not_ai")


def _prefer(hass: HomeAssistant, entity_id: str | None) -> None:
    """Home Assistant's own choice (Settings > System > AI)."""
    hass.data["ai_task_preferences"] = SimpleNamespace(gen_data_entity_id=entity_id)


async def test_without_a_choice_the_default_ai_of_home_assistant_reads(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
) -> None:
    manager = await _setup(hass, family)
    ai.answer = table([("2026-12-01", "F")])
    hass.states.async_set(
        "ai_task.house", "unknown", {"supported_features": 3, "friendly_name": "House AI"}
    )
    hass.states.async_set("ai_task.text_only", "unknown", {"supported_features": 1})

    _prefer(hass, "ai_task.house")
    await manager.async_import("mamma", JPEG, source="app")
    assert ai.calls[-1]["entity_id"] == "ai_task.fake"  # the chosen one comes first

    await manager.async_save_entity("")
    assert manager.state()["default"] == {"entity_id": "ai_task.house", "name": "House AI"}
    await manager.async_import("mamma", JPEG + b"2", source="app")
    assert ai.calls[-1]["entity_id"] == "ai_task.house"

    # No default, one that cannot read pictures, one that is gone: no AI, as before.
    for preferred in (None, "ai_task.text_only", "ai_task.gone"):
        _prefer(hass, preferred)
        assert manager.state()["default"] is None
        assert manager.ready("mamma") == "no_ai"

    # Switched off: the default is not used either, also after a restart.
    _prefer(hass, "ai_task.house")
    await manager.async_save_entity("off")
    restarted = ShiftPhotoManager(hass, family)
    await restarted.async_load()
    for each in (manager, restarted):
        with pytest.raises(ShiftPhotoError) as err:
            await each.async_import("mamma", JPEG + b"3", source="app")
        assert err.value.code == "no_ai"
    assert len(ai.calls) == 2


async def test_a_photo_waiting_is_not_sent_once_the_ai_is_switched_off(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("custom_components.family_hub.shift_photo.RETRY_DELAYS", (0.3, 60, 60))
    manager = await _setup(hass, family)
    ai.fail_times = 5
    manager.submit("mamma", JPEG, source="app")
    await _until(lambda: _last(manager)["status"] == "retry")
    await manager.async_save_entity("off")
    await _until(lambda: _last(manager)["status"] == "failed")  # at once, not after a minute
    assert len(ai.calls) == 1


async def _tried(manager: ShiftPhotoManager) -> str:
    manager.start_test()
    await manager.async_idle()
    return str(manager.state()["test"]["status"])


async def test_trying_the_ai_says_if_it_works_or_what_to_fix(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    assert await _tried(manager) == "no_ai"  # the chosen one is not there
    assert ai.calls == []
    hass.states.async_set("ai_task.fake", "unknown", {"supported_features": 3})
    with patch("custom_components.family_hub.shift_photo.secrets.choice", return_value="green"):
        ai.answer = {"colour": "green"}
        assert await _tried(manager) == "ok"
        ai.answer = {"colour": "red"}
        assert await _tried(manager) == "vision"
        ai.answer = "no idea"
        assert await _tried(manager) == "vision"
    ai.fail = True
    for error, status in (
        ("400 API key not valid", "key"),
        ("403 forbidden", "permission"),
        ("404 model not found", "model"),
        ("503 high demand", "failed"),
        ("something else", "failed"),
    ):
        ai.error = error
        assert await _tried(manager) == status
    # A made-up picture and a question with nobody's name; no notice, no trace in the list.
    path, picture = ai.seen[0]
    assert sniff_image(picture) == "image/png" and not path.exists()
    assert "Rossi" not in json.dumps(ai.calls, default=str)
    assert not [k for k in hass.config.media_dirs if k.startswith("family_hub_photos")]
    assert phone == [] and manager.state()["history"] == []


async def test_settings_are_checked(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
) -> None:
    manager: ShiftPhotoManager = family.runtime_data.shift_photo
    await manager.async_save_person("mamma", name="  M.   Rossi ", aliases=["A", "a", " B ", ""])
    assert manager.person_settings("mamma")["name"] == "M. Rossi"
    assert manager.person_settings("mamma")["aliases"] == ["A", "B"]
    assert manager.person_settings("mamma")["auto"] is True  # on, unless switched off
    for bad in (
        {"name": "x" * 61},
        {"aliases": [str(i) for i in range(9)]},
        {"aliases": "A"},
        {"auto": "yes"},
    ):
        with pytest.raises(ShiftPhotoError):
            await manager.async_save_person("mamma", **bad)
    with pytest.raises(ShiftPhotoError):
        await manager.async_save_person("nobody", name="A")
    restarted = ShiftPhotoManager(hass, family)
    await restarted.async_load()
    assert restarted.person_settings("mamma")["name"] == "M. Rossi"


# ----- the address for automations ------------------------------------------------------------------------  # noqa: E501


async def _token(manager: ShiftPhotoManager, person: str = "mamma") -> str:
    return await manager.async_new_token(person)


async def test_the_secret_address_takes_a_photo(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    client: TestClient,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    token = await _token(manager)
    assert len(token) >= 43  # 256 bits
    assert token not in json.dumps(manager.data)  # only its hash is kept
    ai.answer = table([(1, "F")], month=1, year=2027)
    answer = await client.post(URL + token, data=JPEG, headers={"Content-Type": "image/jpeg"})
    assert answer.status == 202 and await answer.json() == {"status": "received"}
    assert "Cache-Control" in answer.headers and "Access-Control-Allow-Origin" not in answer.headers
    await manager.async_idle()
    assert "2027-01-01" in _shifts(family)
    # The same through a form, as an automation app may send it.
    from aiohttp import FormData  # noqa: PLC0415

    form = FormData()
    form.add_field("file", JPEG + b"form", filename="photo.jpg", content_type="image/jpeg")
    assert (await client.post(URL + token, data=form)).status == 202
    await manager.async_idle()
    assert len(ai.calls) == 2


async def test_a_new_secret_stops_the_old_one(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    client: TestClient,  # noqa: F811
    ai: FakeAI,
) -> None:
    manager = await _setup(hass, family)
    old = await _token(manager)
    new = await _token(manager)
    assert old != new
    image = {"Content-Type": "image/jpeg"}
    assert (await client.post(URL + old, data=JPEG, headers=image)).status == 404
    assert (await client.post(URL + new, data=JPEG, headers=image)).status == 202
    await manager.async_idle()
    await manager.async_remove_token("mamma")
    assert (await client.post(URL + new, data=JPEG, headers=image)).status == 404


async def test_the_address_refuses_what_is_not_a_small_picture(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    client: TestClient,  # noqa: F811
    ai: FakeAI,
) -> None:
    manager = await _setup(hass, family)
    token = await _token(manager)
    url = URL + token
    text = await client.post(url, data=b"hello", headers={"Content-Type": "text/plain"})
    assert text.status == 415 and await text.json() == {"error": "not_image"}
    fake = await client.post(url, data=b"<html>", headers={"Content-Type": "image/jpeg"})
    assert fake.status == 415  # the bytes decide, not the declared type
    big = await client.post(
        url, data=JPEG + b"0" * MAX_IMAGE_BYTES, headers={"Content-Type": "image/jpeg"}
    )
    assert big.status == 413 and await big.json() == {"error": "too_large"}
    assert ai.calls == []
    await manager.async_save_entity("")
    nothing = await client.post(url, data=JPEG, headers={"Content-Type": "image/jpeg"})
    assert nothing.status == 409 and await nothing.json() == {"error": "no_ai"}


async def test_the_address_is_limited_and_blocks_wrong_secrets(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    client: TestClient,  # noqa: F811
    ai: FakeAI,
) -> None:
    manager = await _setup(hass, family)
    token = await _token(manager)
    image = {"Content-Type": "image/jpeg"}
    statuses = [
        (await client.post(URL + token, data=JPEG + bytes([i]), headers=image)).status
        for i in range(12)
    ]
    assert statuses[:10] == [202] * 10 and statuses[10:] == [429, 429]
    await manager.async_idle()
    # Wrong secrets answer 404 with nothing else; after ten of them the address is blocked.
    from custom_components.family_hub.shift_photo_http import limits  # noqa: PLC0415

    limits(hass).per_address.limit = 10_000
    wrong = [
        (await client.post(URL + f"wrong{i:040d}", data=JPEG, headers=image)).status
        for i in range(12)
    ]
    assert wrong[:10] == [404] * 10 and wrong[10:] == [429, 429]
    assert (await client.post(URL + token, data=JPEG, headers=image)).status == 429


async def test_a_secret_never_reaches_the_log(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    client: TestClient,  # noqa: F811
    ai: FakeAI,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(0)
    manager = await _setup(hass, family)
    token = await _token(manager)
    await client.post(URL + token, data=b"no", headers={"Content-Type": "text/plain"})
    await client.post(URL + "x" * 200, data=JPEG, headers={"Content-Type": "image/jpeg"})
    assert token not in _logged(caplog)


# ----- the action for automations ---------------------------------------------------------------------------  # noqa: E501


async def test_the_action_answers_what_it_did(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
    tmp_path: Path,
) -> None:
    await _setup(hass, family)
    picture = tmp_path / "shifts.jpg"
    picture.write_bytes(JPEG)
    hass.config.allowlist_external_dirs.add(str(tmp_path))
    ai.answer = table([(1, "F"), (2, "XX")], month=1, year=2027)
    result = await hass.services.async_call(
        DOMAIN,
        "import_shifts_from_image",
        {"person": "M" + "amma Segreta", "image": str(picture)},  # by name, any case
        blocking=True,
        return_response=True,
    )
    assert result == {
        "status": "done",
        "days_inserted": 1,
        "doubts": 1,
        "history": result["history"],
    }
    assert "2027-01-01" in _shifts(family)
    # A month and a year for a photo that does not say them.
    ai.answer = table([(1, "S")])
    again = await hass.services.async_call(
        DOMAIN,
        "import_shifts_from_image",
        {"person": "mamma", "image": str(picture), "month": 3, "year": 2027},
        blocking=True,
        return_response=True,
    )
    assert again["days_inserted"] == 1 and "2027-03-01" in _shifts(family)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "import_shifts_from_image",
            {"person": "mamma", "image": "/etc/passwd"},
            blocking=True,
            return_response=True,
        )
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN,
            "import_shifts_from_image",
            {"person": "nobody", "image": str(picture)},
            blocking=True,
            return_response=True,
        )


# ----- the panel's command ---------------------------------------------------------------------------------------  # noqa: E501


async def test_the_panels_command(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    hass_ws_client: Any,
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    import base64  # noqa: PLC0415

    manager = await _setup(hass, family)
    ws = await hass_ws_client()

    async def call(**data: Any) -> dict[str, Any]:
        await ws.send_json_auto_id({"type": "family_hub/shift_photo", **data})
        return await ws.receive_json()  # type: ignore[no-any-return]

    state = await call(op="state")
    assert state["success"] and state["result"]["persons"]["mamma"]["name"] == "M. Rossi"
    saved = await call(op="save", person="sofia", name="S. Rossi", aliases=["Sofi"], auto=False)
    assert saved["success"] and manager.person_settings("sofia")["auto"] is False
    token = await call(op="token", person="sofia")
    assert token["result"]["path"] == f"{URL.rstrip('/')}/{token['result']['token']}"
    assert (await call(op="state", person="sofia"))["result"]["persons"]["sofia"]["url"] is True
    ai.answer = table([(1, "F")], month=1, year=2027)
    sent = await call(op="import", person="mamma", image=base64.b64encode(JPEG).decode(), who="Io")
    assert sent["result"]["days_inserted"] == 1
    history = (await call(op="state", person="mamma"))["result"]["history"]
    assert history[0]["who"] == "Io"
    undone = await call(op="undo", person="mamma", item=history[0]["id"])
    assert undone["result"] == {"undone": True} and _shifts(family) == {}
    wrong = await call(op="import", person="mamma", image="not base64 !!")
    assert wrong["success"] is False and wrong["error"]["code"] == "not_image"
    assert (await call(op="test"))["result"] == {"started": True}
    await manager.async_idle()
    assert (await call(op="state"))["result"]["test"] == {"status": "no_ai"}
    assert (await call(op="save", entity="ai_task.other"))["success"]
    assert manager.data["entity"] == "ai_task.other"
    assert (await call(op="token", person="sofia", remove=True))["result"] == {"removed": True}


# ----- a guest's phone ---------------------------------------------------------------------------------------------  # noqa: E501


async def _phone(
    hass: HomeAssistant, http: TestClient, ws: Any, name: str, **invite: Any
) -> tuple[str, str]:
    _unlimited(hass)
    _, invite_token = await _invite(hass, ws, name=name, **invite)
    token = (await (await _activate(http, invite_token)).json())["token"]
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    (device_id,) = [d for d, v in _manager(entry).devices.items() if v["name"] == name]
    await _ws(hass, ws, "device_confirm", device_id=device_id, accept=True)
    await hass.async_block_till_done()
    _unlimited(hass)
    return device_id, token


async def test_a_phone_sends_photos_only_for_its_own_shifts(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    client: TestClient,  # noqa: F811
    hass_ws_client: Any,
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    # A phone without shifts: 403 on every address of the photos.
    _, plain = await _phone(hass, client, hass_ws_client, "Zio Piero", persons=["sofia"])
    image = {**_auth(plain), "Content-Type": "image/jpeg"}
    assert (await client.get(f"{API}shifts/photo/state", headers=_auth(plain))).status == 403
    assert (await client.post(f"{API}shifts/photo/send", data=JPEG, headers=image)).status == 403
    assert (
        await client.put(f"{API}shifts/photo/settings", json={"name": "X"}, headers=_auth(plain))
    ).status == 403
    assert ai.calls == []
    # A phone with its own shifts.
    device_id, token = await _phone(
        hass,
        client,
        hass_ws_client,
        "Nonno Gino",
        persons=["sofia"],
        categories=["lavoro"],
        has_shifts=True,
        shifts_category="lavoro",
    )
    image = {**_auth(token), "Content-Type": "image/jpeg"}
    # Giving a phone its own shifts reloads Family Hub: its settings come back from storage.
    manager = family.runtime_data.shift_photo
    manager.today = TODAY
    assert manager.data["entity"] == "ai_task.fake"
    own = _manager(family).devices[device_id]["person_id"]
    assert own != "mamma"
    # Nothing is set yet: the answer says what is missing.
    state = await (await client.get(f"{API}shifts/photo/state", headers=_auth(token))).json()
    assert state["ready"] == "no_name" and "entity" not in state and "entities" not in state
    sent = await client.post(f"{API}shifts/photo/send", data=JPEG, headers=image)
    assert sent.status == 409 and await sent.json() == {"error": "no_name"}
    # Its name and aliases, its types with codes.
    put = await client.put(
        f"{API}shifts/photo/settings",
        json={"name": "Gino P.", "aliases": ["G. Pini"], "auto": True},
        headers=_auth(token),
    )
    assert put.status == 200
    await client.put(
        f"{API}shifts/types",
        json={
            "types": [{"id": "g1", "name": "Giorno", "start": "07:00", "end": "15:00", "code": "G"}]
        },
        headers=_auth(token),
    )
    await hass.async_block_till_done()  # saving the types reloads Family Hub, again
    manager = family.runtime_data.shift_photo
    manager.today = TODAY
    types = await (
        await client.get(f"{API}shifts?from=2026-12-20&days=7", headers=_auth(token))
    ).json()
    assert types["types"][0]["code"] == "G"
    ai.answer = table([(1, "G")], month=1, year=2027)
    sent = await client.post(f"{API}shifts/photo/send", data=JPEG, headers=image)
    assert sent.status == 202
    await manager.async_idle()
    assert "Gino P." in ai.calls[0]["instructions"]
    # It is written for its own person, never for Mamma.
    assert _shifts(family) == {}
    own_events = [
        r for r in family.runtime_data.store.events.values() if own in r.get("persons", [])
    ]
    assert len(own_events) == 1 and own_events[0]["summary"].endswith("Giorno")
    state = await (await client.get(f"{API}shifts/photo/state", headers=_auth(token))).json()
    assert state["history"][0]["who"] == "Nonno Gino" and state["history"][0]["can_undo"]
    assert state["settings"]["name"] == "Gino P."
    # Undo, and an id of somebody else's import is not found.
    mamma_row = manager.data["history"][0]
    manager.data["history"].append({**mamma_row, "id": "other", "person": "mamma"})
    other = await client.post(f"{API}shifts/photo/undo", json={"id": "other"}, headers=_auth(token))
    assert other.status == 404
    undo = await client.post(
        f"{API}shifts/photo/undo", json={"id": state["history"][0]["id"]}, headers=_auth(token)
    )
    assert undo.status == 200
    # Size and type limits apply to the phone too.
    big = await client.post(
        f"{API}shifts/photo/send", data=JPEG + b"0" * MAX_IMAGE_BYTES, headers=image
    )
    assert big.status == 413
    text = await client.post(
        f"{API}shifts/photo/send",
        data=b"words",
        headers={**_auth(token), "Content-Type": "text/plain"},
    )
    assert text.status == 415


async def test_the_share_target_without_a_service_worker_goes_to_the_app(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    client: TestClient,  # noqa: F811
    hass_ws_client: Any,
) -> None:
    await _phone(hass, client, hass_ws_client, "Nonna Rosa", persons=["sofia"])
    answer = await client.post(
        "/api/family_hub/guest/share",
        data=JPEG,
        headers={"Content-Type": "image/jpeg"},
        allow_redirects=False,
    )
    assert answer.status == 303 and answer.headers["Location"] == "/api/family_hub/guest/"
    manifest = json.loads(
        (
            Path(__file__).parents[1] / "custom_components/family_hub/guest_www/manifest.json"
        ).read_text("utf-8")
    )
    target = manifest["share_target"]
    assert target["method"] == "POST" and target["enctype"] == "multipart/form-data"
    assert target["action"] == "/api/family_hub/guest/share"
    assert target["params"]["files"][0]["accept"] == ["image/*", "application/pdf"]


# ----- the AI is busy: tried again, never in silence (0.13.0b2) --------------------------------


async def _until(check: Any, seconds: float = 10.0) -> None:
    for _ in range(int(seconds * 100)):
        if check():
            return
        await asyncio.sleep(0.01)
    raise AssertionError("it did not happen")


def _last(manager: ShiftPhotoManager) -> dict[str, Any]:
    return manager.data["history"][-1]


async def test_a_busy_ai_is_asked_again_and_the_shifts_go_in_once(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(0)
    monkeypatch.setattr("custom_components.family_hub.shift_photo.RETRY_DELAYS", (0.3, 0.3, 0.3))
    manager = await _setup(hass, family)
    ai.fail_times = 2
    ai.answer = table([(1, "F"), (2, "S")], month=1, year=2027)
    manager.submit("mamma", JPEG, source="guest", who="Zio")
    # At once the row is there, "reading"; after the first failure it says when it tries again.
    assert [r["status"] for r in manager.data["history"]] in (["reading"], ["retry"])
    await _until(lambda: _last(manager)["status"] == "retry")
    shown = manager.state()["history"][0]
    assert shown["status"] == "retry" and shown["retry_at"]
    # The photo is only in memory while it waits: no file, no folder.
    assert not [k for k in hass.config.media_dirs if k.startswith("family_hub_photos")]
    assert not ai.seen[0][0].exists() and not ai.seen[0][0].parent.exists()
    await manager.async_idle()
    assert len(ai.calls) == 3
    assert len(manager.data["history"]) == 1 and _last(manager)["status"] == "done"
    assert "retry_at" not in _last(manager)
    assert sorted(_shifts(family)) == ["2027-01-01", "2027-01-02"]
    # The photo is gone after the last reading.
    assert all(not path.exists() and not path.parent.exists() for path, _ in ai.seen)
    assert "Colleganomesegreto" not in _logged(caplog)
    assert "Colleganomesegreto" not in json.dumps(manager.data)
    # The same photo again changes nothing.
    manager.submit("mamma", JPEG, source="guest")
    await manager.async_idle()
    assert len(ai.calls) == 3 and len(manager.data["history"]) == 1


async def test_an_ai_that_never_answers_ends_with_a_notice(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(0)
    monkeypatch.setattr("custom_components.family_hub.shift_photo.RETRY_DELAYS", (0.01, 0.01, 0.01))
    manager = await _setup(hass, family)
    ai.fail = True
    # Even by the secret address (which never told errors before): never in silence.
    manager.submit("mamma", JPEG, source="url")
    await manager.async_idle()
    assert len(ai.calls) == 4  # the first try and the three that follow
    assert _last(manager)["status"] == "failed" and "retry_at" not in _last(manager)
    assert len(phone) == 1 and phone[0].data["message"].endswith("mandala di nuovo.")
    assert _shifts(family) == {}
    assert manager.data["hashes"] == {}
    assert all(not path.exists() and not path.parent.exists() for path, _ in ai.seen)
    assert not [k for k in hass.config.media_dirs if k.startswith("family_hub_photos")]
    assert "Colleganomesegreto" not in _logged(caplog)
    # In German and English too.
    for language, word in (("de", "noch einmal"), ("en", "send it again")):
        assert word in TEXTS[language]["error"]


async def test_a_restart_while_waiting_leaves_no_file_and_tells_the_person(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("custom_components.family_hub.shift_photo.RETRY_DELAYS", (60, 300, 900))
    manager = await _setup(hass, family)
    ai.fail = True
    manager.submit("mamma", JPEG, source="app")
    await _until(lambda: _last(manager)["status"] == "retry")
    # Home Assistant stops: the task goes, the photo (only in memory) with it.
    manager.async_stop()
    await manager.async_idle()
    await manager.async_save()
    assert all(not path.exists() and not path.parent.exists() for path, _ in ai.seen)
    assert not [k for k in hass.config.media_dirs if k.startswith("family_hub_photos")]
    # Starting again: the row is "failed", the person is told to send the photo again.
    again = ShiftPhotoManager(hass, family)
    again.entry.runtime_data.shift_photo = manager  # the notices go through the real entry
    await again.async_load()
    assert again.data["history"][-1]["status"] == "failed"
    assert again.interrupted == ["mamma"]
    await again.async_report_interrupted()
    assert len(phone) == 1 and phone[0].data["message"].endswith("mandala di nuovo.")
    assert again.interrupted == []
    assert "retry" not in json.dumps(again.data["history"])


@pytest.mark.parametrize(
    ("error", "kind", "words"),
    [
        ("404 models/x is no longer available Colleganomesegreto", "model", "non è disponibile"),
        ("400 API key not valid. Please pass a valid API key.", "key", "chiave"),
        ("403 PERMISSION_DENIED", "permission", "permesso"),
    ],
)
async def test_a_final_error_is_told_at_once_with_its_reason(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
    caplog: pytest.LogCaptureFixture,
    error: str,
    kind: str,
    words: str,
) -> None:
    caplog.set_level(0)
    manager = await _setup(hass, family)
    ai.fail = True
    ai.error = error
    manager.submit("mamma", JPEG, source="url")
    await manager.async_idle()  # the real waits are 1, 5 and 15 minutes: none is done here
    assert len(ai.calls) == 1
    shown = manager.state()["history"][0]
    assert (shown["status"], shown["reason"]) == ("failed", kind)
    assert len(phone) == 1 and words in phone[0].data["message"]
    assert "Colleganomesegreto" not in _logged(caplog)
    assert all(not path.exists() and not path.parent.exists() for path, _ in ai.seen)


@pytest.mark.parametrize(
    "error",
    [
        "503 UNAVAILABLE. This model is currently experiencing high demand",
        "429 RESOURCE_EXHAUSTED",
        "Timed out",
        "something nobody has seen",
    ],
)
def test_passing_errors_are_tried_again(error: str) -> None:
    assert final_error(HomeAssistantError(error)) == ""


async def test_a_heic_photo_is_taken_and_given_to_the_ai_as_it_is(
    hass: HomeAssistant,
    family: MockConfigEntry,  # noqa: F811
    ai: FakeAI,
    phone: list[ServiceCall],
) -> None:
    manager = await _setup(hass, family)
    ai.answer = table([(1, "F")], month=1, year=2027)
    for index, brand in enumerate((b"heic", b"mif1")):
        photo = b"\x00\x00\x00\x18ftyp" + brand + bytes([index]) * 40
        result = await manager.async_import("mamma", photo, source="guest")
        assert result["status"] == "done"
        assert ai.calls[-1]["attachments"][0]["media_content_type"] == "image/heic"
        assert ai.seen[-1][0].suffix == ".heic" and ai.seen[-1][1] == photo
