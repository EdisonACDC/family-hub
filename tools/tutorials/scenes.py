"""What happens in each video. One ``film.step()`` for each step of the section in manual.json, in
the same order: the texts there are the subtitles here.

Buttons are found by their id or by their Italian text, as a family would: when the panel changes
and a step no longer finds its button, the scene fails (and so do the tests).
"""

from __future__ import annotations

import copy
import re
from collections.abc import Callable
from datetime import date

from playwright.sync_api import Browser, Locator, Page

from . import world
from .studio import Studio

Scene = Callable[[Studio, Browser], None]
SCENES: dict[str, Scene] = {}


def scene(name: str) -> Callable[[Scene], Scene]:
    def keep(function: Scene) -> Scene:
        SCENES[name] = function
        return function

    return keep


def _menu(film: Studio, item: str) -> None:
    film.tap(film.page.locator("#menu-btn"))
    film.tap(film.page.locator(f"#menu-{item}"), 0.5)


def _guide(film: Studio, step: int) -> None:
    """The guide, open at a step."""
    _menu(film, "wizard")
    for _ in range(step - 1):
        film.tap(film.page.locator("#wizard-next"))


def _guide_save(film: Studio, step: int) -> None:
    """From a step to the last one, then "Salva" and the panel with the news in it."""
    for _ in range(7 - step):
        film.tap(film.page.locator("#wizard-next"), 0.3)
    film.tap(film.page.locator("#wizard-next"), 0.6)
    film.page.wait_for_timeout(3000)
    film.show()


def _field(box: Locator, label: str) -> Locator:
    """The control of a label, by the words it begins with (a list's own words follow them)."""
    named = box.locator("label").filter(has_text=re.compile(rf"^\s*{re.escape(label)}(\s|$)"))
    return named.locator("input, select").first


def _set_time(film: Studio, field: Locator, value: str) -> None:
    """The touch picker of a time: the hour, the minutes, "Fatto"."""
    film.tap(field, 0.3)
    picker = film.page.locator(".timepick")
    for column, text in enumerate(value.split(":")):
        cells = picker.locator(".timepick-col").nth(column).locator(".timepick-cell")
        film.tap(cells.filter(has_text=text), 0.05)
    film.tap(_button(picker, "Fatto"), 0.2)


def _button(box: Locator | Page, text: str) -> Locator:
    return box.get_by_role("button", name=text, exact=True)


def _switch(box: Locator, text: str) -> Locator:
    return box.locator("label", has_text=re.compile(rf"^\s*{re.escape(text)}\s*$"))


def _day_cell(box: Locator, number: int) -> Locator:
    return box.locator("button.day-cell", has=box.page.locator(f".dnum:text-is('{number}')"))


def _next_month_days(box: Locator, *numbers: int) -> list[Locator]:
    return [_day_cell(box, number) for number in numbers]


@scene("setup")
def setup(film: Studio, browser: Browser) -> None:
    with world.panel(browser) as (_, page, _stack):
        film.page = page
        body, forward = page.locator("#wizard-body"), page.locator("#wizard-next")
        film.step()
        _menu(film, "wizard")
        film.step()
        film.look(_field(body, "Nome della famiglia"))
        film.look(_field(body, "Lingua"))
        film.tap(forward)
        film.step()
        film.look(body.locator("fieldset").first)
        film.tap(forward)
        film.step()
        film.look(body.locator("fieldset").first)
        film.tap(forward)
        film.step()
        film.look(body.locator("fieldset").first)
        film.look(_field(body, "Silenzio dalle"), 1.0)
        film.tap(forward)
        film.step()
        film.look(body.locator("fieldset, .card, label").first)
        film.tap(forward)
        film.step()
        film.look(_field(body, "Tema"))
        film.tap(forward)
        film.step()
        film.look(page.locator("#turns-who"))
        film.tap(forward, 0.8)


@scene("people")
def people(film: Studio, browser: Browser) -> None:
    with world.panel(browser) as (_, page, _stack):
        film.page = page
        body = page.locator("#wizard-body")
        film.step()
        _guide(film, 2)
        film.step()
        film.tap(_button(body, "Aggiungi"))
        card = body.locator("fieldset").last
        film.write(_field(card, "Nome"), "Nonna Rosa")
        film.step()
        film.colour(card.locator("input[type=color]"), "#8B5CF6")
        film.step()
        film.choose(_field(card, "Ruolo"), label="Adulto")
        film.step()
        film.choose(_field(card, "Utente Home Assistant"), label="Rosa")
        film.step()
        _guide_save(film, 2)
        film.step()
        film.tap(page.locator("#persons-bar [data-person='sofia']"))
        film.hold(1.0)
        film.tap(page.locator("#persons-bar [data-person='']"))


@scene("calendars")
def calendars(film: Studio, browser: Browser) -> None:
    with world.panel(browser) as (_, page, _stack):
        film.page = page
        body = page.locator("#wizard-body")
        film.step()
        _guide(film, 3)
        film.step()
        film.tap(_button(body, "Aggiungi"))
        card = body.locator("fieldset").last
        film.write(card.locator("input[type=text]"), "Sport")
        film.step()
        film.colour(card.locator("input[type=color]"), "#F97316")
        film.step()
        _guide_save(film, 3)
        film.step()
        film.tap(page.locator("#calendars-btn"))
        film.step()
        school = page.locator("#filters .cal-switch", has_text="Scuola")
        film.tap(school)
        film.hold(0.8)
        film.tap(school)
        film.tap(_button(page.locator("#filters"), "Chiudi"))


def _new_event(film: Studio, title: str) -> Locator:
    form = film.page.locator("#event-form")
    film.write(form.locator("[name=summary]"), title)
    return form


def _save_event(film: Studio) -> None:
    film.tap(film.page.locator("#event-form button[type=submit]"), 1.0)
    film.page.wait_for_timeout(600)
    film.show()


@scene("events")
def events(film: Studio, browser: Browser) -> None:
    with world.panel(browser) as (_, page, _stack):
        film.page = page
        film.step()
        film.tap(page.locator("#add-btn"), 0.5)
        film.step()
        form = _new_event(film, "Pediatra")
        film.choose(form.locator("[name=category]"), label="Famiglia")
        film.step()
        _set_time(film, form.locator("[name=start_time]"), "11:00")
        _set_time(film, form.locator("[name=end_time]"), "11:30")
        film.step()
        film.tap(_switch(form.locator("#event-persons"), "Luca"))
        film.step()
        _save_event(film)
        mine = page.locator("#week").get_by_text("Pediatra").first
        film.look(mine)
        film.step()
        film.tap(mine, 0.4)
        film.tap(_button(page.locator("#card-foot"), "Modifica"), 0.4)
        film.step()
        film.tap(form.locator("[name=date]"), 0.5)
        moved, picker = world.day(1), page.locator(".datepick")
        if moved.month != world.day(0).month:
            film.tap(picker.locator(".month-nav button").last, 0.3)
        film.tap(_day_cell(picker, moved.day), 0.3)
        _save_event(film)
        film.look(page.locator("#week").get_by_text("Pediatra").first)


@scene("repeats")
def repeats(film: Studio, browser: Browser) -> None:
    with world.panel(browser) as (_, page, _stack):
        film.page = page
        film.step()
        film.tap(page.locator("#add-btn"), 0.5)
        form = _new_event(film, "Nuoto")
        film.tap(_switch(form.locator("#event-persons"), "Sofia"))
        film.step()
        kind = form.locator("#repeat-kind")
        film.choose(kind, value="weekly")
        film.tap(form.locator("#repeat-days label").nth(3))
        film.step()
        film.choose(form.locator("#repeat-end"), value="count")
        film.look(form.locator("#repeat-count"))
        film.step()
        film.choose(kind, value="chosen")
        film.step()
        box = form.locator("#chosen-box")
        film.tap(box.locator(".month-nav button").last)
        for cell in _next_month_days(box, 6, 9, 15, 21):
            film.tap(cell, 0.1)
        film.step()
        film.tap(_button(box, "Stesso orario per tutte"))
        film.step()
        _save_event(film)
        # The month those days are in, to see them.
        film.tap(page.locator("#view-switch [data-view=month]"), 0.6)
        film.tap(page.locator("#next-week"), 0.8)


@scene("reminders")
def reminders(film: Studio, browser: Browser) -> None:
    with world.panel(browser) as (_, page, _stack):
        film.page = page
        film.step()
        film.tap(page.locator("#add-btn"), 0.5)
        form = _new_event(film, "Riunione a scuola")
        film.tap(_switch(form.locator("#event-persons"), "Giulia"))
        film.look(form.locator("#event-notify"))
        film.step()
        film.write(form.locator("[name=reminders]"), "60, 15")
        _save_event(film)
        film.step()
        _menu(film, "notify")
        card = page.locator("#notify-body .notify-card").first
        film.look(_field(card, "Telefono"))
        film.choose(_field(card, "Echo"), value="media_player.cucina")
        film.step()
        film.look(card.locator("input[type=range]"))
        film.look(_field(card, "Suono del promemoria"))
        film.step()
        _set_time(film, _field(card, "Silenzio dalle"), "22:00")
        _set_time(film, _field(card, "alle"), "07:00")
        film.step()
        film.tap(_button(page.locator("#notify-body"), "Salva avvisi"), 1.0)
        film.tap(_button(card, "Invia avviso di prova al telefono"), 0.6)
        film.step()
        film.look(page.locator(".summary-card .summary-kind").first)
        film.look(_button(page.locator(".summary-card"), "Salva riepiloghi"))


@scene("waste")
def waste(film: Studio, browser: Browser) -> None:
    with world.panel(browser) as (_, page, _stack):
        film.page = page
        film.step()
        film.look(page.locator("#pickups"), 2.0)
        film.step()
        _menu(film, "ics")
        film.tap(page.locator("#ics-manual-open"), 0.5)
        film.step()
        card = page.locator("#manual-body fieldset").first
        film.tap(card.locator("input[type=checkbox]"))
        film.choose(_field(card, "Frequenza"), label="Ogni 2 settimane")
        film.step()
        film.write(_field(card, "Primo ritiro"), world.next_tuesday().isoformat())
        film.step()
        body = page.locator("#manual-body")
        for title in ("Date da saltare", "Ritiri spostati"):
            film.look(body.locator(".manual-title", has_text=title), 1.0)
        film.step()
        film.tap(page.locator("#manual-save"), 0.6)
        page.wait_for_timeout(2800)
        film.show()
        film.step()
        film.look(page.locator("#ics-body form.ics-form"))


@scene("lists")
def lists(film: Studio, browser: Browser) -> None:
    with world.panel(browser) as (_, page, _stack):
        film.page = page
        film.step()
        film.tap(page.locator("#todo-btn"), 0.6)
        film.step()
        body = page.locator("#todos-body")
        film.write(body.locator(".todo-add input"), "Uova")
        film.tap(_button(body.locator(".todo-add"), "Aggiungi"), 0.6)
        film.step()
        film.tap(body.locator(".todo-row", has_text="Latte").locator("input"), 0.6)
        film.step()
        film.tap(_button(body.locator(".todo-row", has_text="Mele"), "Rimuovi"), 0.6)
        film.step()
        film.look(body.locator(".todo-list").first)
        film.step()
        film.tap(page.locator("#todos-close"))
        film.look(page.locator("#menu-btn"))


@scene("shifts")
def shifts(film: Studio, browser: Browser) -> None:
    with world.panel(browser) as (_, page, _stack):
        film.page = page
        film.step()
        _menu(film, "shifts")
        film.choose(page.locator("#shift-person"), label="Marco")
        film.step()
        models = page.locator("#shifts-models")
        film.tap(_button(models, "Aggiungi turno"))
        row = models.locator(".shift-row:not(.shift-head)").last
        film.write(row.get_by_label("Nome", exact=True), "Mattina")
        film.step()
        times = row.locator("input[type=text]")
        _set_time(film, times.nth(2), "06:00")
        _set_time(film, times.nth(3), "14:00")
        film.step()
        film.tap(_button(models, "Salva turni"), 0.8)
        film.step()
        film.tap(page.locator("#tab-calendar"), 0.5)
        box = page.locator("#shifts-calendar")
        film.choose(_field(box, "Turno da mettere"), label="Mattina")
        film.step()
        film.tap(box.locator(".month-nav button").last, 0.5)
        for number in (4, 5, 6):
            film.tap(_day_cell(box, number), 0.1)
        film.tap(_button(box, "Applica ai giorni scelti"), 1.2)
        film.step()
        film.choose(_field(box, "Turno da mettere"), label="Nessun turno")


@scene("shift-photo")
def shift_photo(film: Studio, browser: Browser) -> None:
    with world.panel(browser) as (home, page, _stack):
        film.page = page
        home.photo_entities, home.photo_entity = [], ""
        film.step()
        _menu(film, "shifts")
        film.tap(page.locator("#tab-photo"), 0.6)
        film.step()
        film.tap(_button(page.locator("#shifts-photo"), "Come attivo l'AI in Home Assistant?"), 0.6)
        film.step()
        film.look(page.locator("#ai-key"), 2.0)
        film.step()
        film.look(page.locator("#ai-add"), 2.0)
        film.step()
        home.photo_entities = [{"entity_id": "ai_task.gemini", "name": "Google AI"}]
        film.tap(page.locator("#ai-check"), 0.8)
        film.look(page.locator("#ai-found"))
        film.step()
        home.photo_test = ["running", "ok"]
        film.tap(page.locator("#ai-try"), 0.3)
        page.locator("#ai-result", has_text="Funziona").wait_for(timeout=15000)
        film.show()
        film.look(page.locator("#ai-result"))
        film.tap(page.locator("#ai-close"), 0.6)
        film.step()
        film.write(page.locator("#photo-name"), "G. Rossi")
        film.tap(_button(page.locator("#shifts-photo"), "Salva"), 0.6)
        film.step()
        home.photo_history = [
            {
                "id": "1",
                "at": world.at(0, 9),
                "status": "done",
                "person": "giulia",
                "months": [date.today().strftime("%Y-%m")],
                "days": 21,
                "doubts": 0,
            }
        ]
        film.look(page.locator("#shifts-photo .photo-buttons").first)
        page.evaluate("document.getElementById('tab-photo').click()")
        page.wait_for_timeout(500)
        film.look(page.locator(".photo-row").first)


@scene("phone")
def phone(film: Studio, browser: Browser) -> None:
    with world.panel(browser, "phone") as (home, page, stack):
        film.page = page
        film.step()
        _menu(film, "share")
        form = page.locator("#share-new")
        film.write(form.locator("[data-field=name]"), "Nonna Rosa")
        film.step()
        persons = form.locator("[data-field=persons]")
        film.tap(persons.locator("label", has_text="Sofia"), 0.1)
        film.tap(persons.locator("label", has_text="Luca"), 0.1)
        film.tap(form.locator("[data-field=categories] label", has_text="Famiglia"), 0.1)
        film.step()
        film.tap(_button(form, "Crea invito"), 0.8)
        film.look(page.locator("#share-link"))
        film.step()
        rosa = world.Phone(browser, active=False)
        try:
            rosa.open()
            film.turn_to(rosa.page)
            film.look(rosa.page.locator("#android-step1"))
            film.look(rosa.page.locator("#android-step2"))
            film.tap(rosa.page.locator("#install-continue"), 0.5)
            film.step()
            device = copy.deepcopy(home.guest["invites"][0])
            device.update(id="d1", status="pending", push=False, label="Android · Chrome")
            home.guest["devices"] = [device]
            stack.run(home.guest_changed())
            page.locator("#share-tab-devices").click()
            confirm = _button(page.locator("#share-body"), "Conferma")
            confirm.wait_for(timeout=8000)
            film.turn_to(page)
            film.tap(confirm, 0.8)
            film.step()
            rosa.active = True
            rosa.page.reload()
            rosa.page.locator("#screen-main .event").first.wait_for(timeout=8000)
            film.turn_to(rosa.page)
            film.tap(rosa.page.locator("#push-banner"), 0.8)
            film.look(rosa.page.locator("#days .event").first)
        finally:
            rosa.close()


@scene("offline")
def offline(film: Studio, browser: Browser) -> None:
    rosa = world.Phone(browser, active=True)
    try:
        rosa.open()
        page = rosa.page
        page.locator("#screen-main .event").first.wait_for(timeout=8000)
        page.wait_for_timeout(1500)  # the copy is written
        film.page = page
        film.step()
        film.look(page.locator("#days .event").first)
        film.look(page.locator("#days .event").nth(1))
        film.step()
        rosa.set_offline(True)
        # Another view asks for its days: there is no internet, the copy answers.
        film.tap(page.locator("#tab-week"), 0.6)
        film.tap(page.locator("#tab-list"), 0.6)
        film.look(page.locator("#offline"))
        film.step()
        film.tap(page.locator("#add-button"), 0.4)
        film.write(page.locator("#f-title"), "Merenda con Sofia")
        film.tap(page.locator("[data-name=person] .chip", has_text="Sofia"), 0.1)
        film.step()
        film.tap(page.locator("#f-save"), 0.8)
        film.look(page.locator(".event.queued").first)
        film.step()
        rosa.set_offline(False)
        page.locator(".event.queued").first.wait_for(state="detached", timeout=15000)
        page.wait_for_timeout(500)
        film.show()
        film.look(page.locator(".event", has_text="Merenda").first)
    finally:
        rosa.close()


@scene("external")
def external(film: Studio, browser: Browser) -> None:
    with world.panel(browser) as (_, page, _stack):
        film.page = page
        film.step()
        _menu(film, "ics")
        film.step()
        form = page.locator("#ics-body form.ics-form")
        film.write(_field(form, "Nome"), "Vacanze scolastiche")
        film.choose(_field(form, "Tipo"), value="vacanze_scuola")
        film.step()
        film.tap(_switch(form, "Sofia"))
        film.step()
        film.look(_button(form, "Da link"))
        film.write(form.locator("input[type=url]"), "https://scuola.example.org/vacanze.ics")
        film.step()
        film.tap(_button(form, "Aggiungi"), 1.0)
        film.look(page.locator("#ics-body .ics-card").first)
        film.step()
        film.tap(page.locator("#ics-close"), 0.3)
        page.reload()
        page.locator("body[data-ready='1']").wait_for(state="attached", timeout=10000)
        page.wait_for_timeout(900)
        film.show()
        film.look(page.locator("#week").get_by_text("Vacanze scolastiche").first)


@scene("screen")
def screen(film: Studio, browser: Browser) -> None:
    with world.panel(browser) as (_, page, _stack):
        film.page = page
        views = page.locator("#view-switch")
        film.step()
        film.tap(views.locator("[data-view=month]"), 0.7)
        film.tap(views.locator("[data-view=list]"), 0.7)
        film.tap(views.locator("[data-view=week]"), 0.7)
        film.step()
        film.tap(page.locator("#next-week"), 0.6)
        film.tap(page.locator("#this-week"), 0.6)
        film.step()
        film.tap(page.locator("#menu-btn"))
        film.tap(page.locator(".menu-switch"), 0.4)
        film.hold(0.6)
        film.step()
        film.tap(page.locator("#menu-wizard"), 0.6)
        film.look(_field(page.locator("#wizard-body"), "Lingua"))
        film.step()
        for _ in range(5):
            film.tap(page.locator("#wizard-next"), 0.3)
        film.choose(_field(page.locator("#wizard-body"), "Tema"), value="dark")
        film.hold(0.8)
        film.step()
        _guide_save(film, 6)
