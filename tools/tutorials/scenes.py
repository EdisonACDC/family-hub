"""What happens in each video. One ``film.step()`` for each step of the section in manual.json, in
the same order: the texts there are the subtitles here.

Buttons are found by their id or by their Italian text, as a family would: when the panel changes
and a step no longer finds its button, the scene fails (and so do the tests).
"""

from __future__ import annotations

import copy
import re
from collections.abc import Callable
from datetime import date, timedelta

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


def _last_step(film: Studio, step: int) -> None:
    """From a step to the last one, then "Salva"."""
    forward = film.page.locator("#wizard-next")
    for number in range(7 - step):
        film.tap(forward, 0.2, quick=number > 0)
    film.arrived()
    film.look(forward, 0.5)
    film.middle()
    film.tap(forward, 3.2, quick=True)


def _field(film: Studio, box: Locator, label: str) -> Locator:
    """The control of a label, by the words it begins with (a list's own words follow them)."""
    words = film.ui(label).pattern.removesuffix(r"\s*$")
    named = box.locator("label").filter(has_text=re.compile(words + r"(\s|$)"))
    return named.locator("input, select").first


def _set_time(film: Studio, field: Locator, value: str) -> None:
    """The touch picker of a time: the hour, the minutes, "Fatto"."""
    film.tap(field, 0.3)
    picker = film.page.locator(".timepick")
    for column, text in enumerate(value.split(":")):
        cells = picker.locator(".timepick-col").nth(column).locator(".timepick-cell")
        film.tap(cells.filter(has_text=text), 0.05, quick=True)
    film.tap(_button(film, picker, "Fatto"), 0.2, quick=True)


def _button(film: Studio, box: Locator | Page, text: str) -> Locator:
    return box.get_by_role("button", name=film.ui(text))


def _switch(box: Locator, text: str) -> Locator:
    return box.locator("label", has_text=re.compile(rf"^\s*{re.escape(text)}\s*$"))


def _day_cell(box: Locator, number: int) -> Locator:
    return box.locator("button.day-cell", has=box.page.locator(f".dnum:text-is('{number}')"))


def _next_month_days(box: Locator, *numbers: int) -> list[Locator]:
    return [_day_cell(box, number) for number in numbers]


@scene("setup")
def setup(film: Studio, browser: Browser) -> None:
    with world.panel(browser, lang=film.lang) as (_, page, _stack):
        film.page = page
        body, forward = page.locator("#wizard-body"), page.locator("#wizard-next")
        item = page.locator("#menu-wizard")
        film.step(item)
        film.tap(page.locator("#menu-btn"))
        film.look(item)
        film.middle()
        film.tap(item, 0.5)
        family = _field(film, body, "Nome della famiglia")
        film.step(family)
        film.look(family)
        film.look(_field(film, body, "Lingua"))
        film.look(_field(film, body, "Primo giorno della settimana"))
        parts = body.locator("fieldset").first
        for more in (None, None, "Silenzio dalle"):
            film.between()
            film.tap(forward)
            film.step(parts)
            film.look(parts)
            film.middle()
            if more:
                film.look(_field(film, body, more), 1.0)
        film.between()
        film.tap(forward)
        sources = body.locator("fieldset, .card, label").first
        film.step(sources)
        film.look(sources)
        film.between()
        film.tap(forward)
        theme = _field(film, body, "Tema")
        film.step(theme)
        film.look(theme)
        film.between()
        film.tap(forward)
        who = page.locator("#turns-who")
        film.step(who)
        film.look(who)
        film.choose(who, label="Marco")
        film.middle()
        film.look(forward, 0.8)
        film.tap(forward, 0.5, quick=True)
        film.between()


@scene("people")
def people(film: Studio, browser: Browser) -> None:
    with world.panel(browser, lang=film.lang) as (_, page, _stack):
        film.page = page
        body, item = page.locator("#wizard-body"), page.locator("#menu-wizard")
        film.step(item)
        film.tap(page.locator("#menu-btn"))
        film.look(item, 1.0)
        film.middle()
        film.tap(item, 0.5, quick=True)
        film.tap(page.locator("#wizard-next"))
        add = _button(film, body, "Aggiungi")
        film.step(add)
        film.look(add, 1.0)
        film.middle()
        film.tap(add, quick=True)
        card = body.locator("fieldset").last
        film.write(_field(film, card, "Nome"), world.say("Nonna Rosa", film.lang))
        colour = card.locator("input[type=color]")
        film.step(colour)
        film.colour(colour, "#8B5CF6")
        role = _field(film, card, "Ruolo")
        film.step(role)
        film.choose(role, "Adulto")
        user = _field(film, card, "Utente Home Assistant")
        film.step(user)
        film.choose(user, label="Rosa")
        film.step(page.locator("#wizard-next"))
        _last_step(film, 2)
        name = page.locator("#persons-bar [data-person='sofia']")
        film.step(name)
        film.tap(name)
        film.look(name, 0.6)
        film.middle()
        film.tap(page.locator("#persons-bar [data-person='']"))
        film.between()


@scene("calendars")
def calendars(film: Studio, browser: Browser) -> None:
    with world.panel(browser, lang=film.lang) as (_, page, _stack):
        film.page = page
        body, item = page.locator("#wizard-body"), page.locator("#menu-wizard")
        forward = page.locator("#wizard-next")
        film.step(item)
        film.tap(page.locator("#menu-btn"))
        film.look(item, 1.0)
        film.middle()
        film.tap(item, 0.5, quick=True)
        film.tap(forward)
        film.tap(forward, quick=True)
        add = _button(film, body, "Aggiungi")
        film.step(add)
        film.look(add, 1.0)
        film.middle()
        film.tap(add, quick=True)
        card = body.locator("fieldset").last
        film.write(card.locator("input[type=text]"), "Sport")
        colour = card.locator("input[type=color]")
        film.step(colour)
        film.colour(colour, "#F97316")
        film.step(forward)
        _last_step(film, 3)
        icon, listed = page.locator("#calendars-btn"), page.locator("#filters")
        film.step(listed.locator(".panel-title"))
        film.tap(icon)
        film.look(listed.locator(".panel-title"))
        school = listed.locator(".cal-switch", has_text=world.say("Scuola", film.lang))
        film.step(school)
        film.tap(school)
        film.hold(0.6)
        film.middle()
        film.tap(school)
        film.between()


def _title(film: Studio) -> Locator:
    return film.page.locator("#event-form [name=summary]")


def _new_event(page: Page, title: str, *persons: str) -> None:
    """An appointment being written, off the film."""
    page.locator("#add-btn").click()
    page.wait_for_timeout(400)
    page.locator("#event-form [name=summary]").fill(title)
    for person in persons:
        _switch(page.locator("#event-persons"), person).click()


@scene("events")
def events(film: Studio, browser: Browser) -> None:
    with world.panel(browser, lang=film.lang) as (_, page, _stack):
        film.page = page
        add, form = page.locator("#add-btn"), page.locator("#event-form")
        save, name = form.locator("button[type=submit]"), world.say("Pediatra", film.lang)
        film.step(add)
        film.look(add)
        film.middle()
        film.tap(add, 0.5, quick=True)
        film.step(_title(film), form.locator("[name=category]"))
        film.write(_title(film), name)
        film.choose(form.locator("[name=category]"), label=world.say("Famiglia", film.lang))
        film.step(form.locator("[name=start_time]"), page.locator(".timepick"))
        _set_time(film, form.locator("[name=start_time]"), "11:00")
        _set_time(film, form.locator("[name=end_time]"), "11:30")
        persons = form.locator("#event-persons")
        film.step(_switch(persons, "Luca"))
        film.tap(_switch(persons, "Luca"))
        film.look(_switch(persons, "Luca"), 0.8)
        mine = page.locator("#week").get_by_text(name).first
        film.step(save)
        film.look(save, 0.8)
        film.middle()
        film.tap(save, 1.6, quick=True)
        film.look(mine, 1.2)
        change = _button(film, page.locator("#card-foot"), "Modifica")
        film.step(change)
        film.tap(mine, 0.4)
        film.look(change, 1.0)
        film.middle()
        film.tap(change, 0.4, quick=True)
        when = form.locator("[name=date]")
        film.step(when, page.locator(".datepick"))
        moved, picker = world.day(1), page.locator(".datepick")
        film.look(when, 1.0)
        film.middle()
        film.tap(when, 0.5, quick=True)
        if moved.month != world.day(0).month:
            picker.locator(".month-nav button").last.click()
            page.wait_for_timeout(300)
            film.cut()
        film.tap(_day_cell(picker, moved.day), 0.3)
        film.tap(save, 1.6)
        film.tap(mine, 0.4)
        film.look(_button(film, page.locator("#card-foot"), "Elimina"), 1.0)
        film.between()


@scene("repeats")
def repeats(film: Studio, browser: Browser) -> None:
    with world.panel(browser, lang=film.lang) as (_, page, _stack):
        film.page = page
        form, name = page.locator("#event-form"), world.say("Nuoto", film.lang)
        film.step(_title(film))
        film.tap(page.locator("#add-btn"), 0.5)
        film.write(_title(film), name)
        _switch(form.locator("#event-persons"), "Sofia").click()
        kind = form.locator("#repeat-kind")
        film.step(kind)
        film.choose(kind, value="weekly")
        film.tap(form.locator("#repeat-days label").nth(3))
        end = form.locator("#repeat-end")
        film.step(end)
        film.choose(end, value="count")
        film.look(form.locator("#repeat-count"))
        film.step(kind)
        film.choose(kind, value="chosen")
        box = form.locator("#chosen-box")
        film.step(box.locator(".month-nav"), _day_cell(box, 9))
        film.tap(box.locator(".month-nav button").last)
        for number, cell in enumerate(_next_month_days(box, 6, 9, 15, 21)):
            film.tap(cell, 0.1, quick=number > 0)
        same = _button(film, box, "Stesso orario per tutte")
        film.step(same)
        film.look(same)
        film.middle()
        film.tap(same, quick=True)
        save = form.locator("button[type=submit]")
        film.step(save)
        film.look(save)
        film.middle()
        film.tap(save, 1.6, quick=True)
        # The month those days are in, to see them.
        page.locator("#view-switch [data-view=month]").click()
        page.wait_for_timeout(500)
        page.locator("#next-week").click()
        page.wait_for_timeout(900)
        film.cut()
        film.hold(1.6)
        film.between()


@scene("reminders")
def reminders(film: Studio, browser: Browser) -> None:
    with world.panel(browser, lang=film.lang) as (_, page, _stack):
        _new_event(page, world.say("Riunione a scuola", film.lang), "Giulia")
        film.page = page
        form, notify = page.locator("#event-form"), page.locator("#event-notify")
        film.step(notify)
        film.look(notify, 2.5)
        before = form.locator("[name=reminders]")
        film.step(before)
        film.write(before, "60, 15")
        film.look(before, 1.0)
        film.between()
        film.tap(form.locator("button[type=submit]"), 1.6)
        card = page.locator("#notify-body .notify-card").first
        phone = _field(film, card, "Telefono")
        film.step(phone, page.locator("#notify-title"), page.locator("#menu-notify"))
        film.tap(page.locator("#menu-btn"))
        film.tap(page.locator("#menu-notify"), 0.5)
        film.look(phone, 1.0)
        film.middle()
        echo = f"media_player.{world.say('cucina', film.lang)}"
        film.choose(_field(film, card, "Echo"), value=echo)
        volume, sound = (
            card.locator("input[type=range]"),
            _field(film, card, "Suono del promemoria"),
        )
        film.step(volume, sound)
        film.look(volume)
        film.look(sound)
        quiet = _field(film, card, "Silenzio dalle")
        film.step(quiet, page.locator(".timepick"))
        film.look(quiet, 1.0)
        film.middle()
        _set_time(film, quiet, "22:00")
        save = _button(film, page.locator("#notify-body"), "Salva avvisi")
        film.step(save)
        film.look(save)
        film.middle()
        film.tap(save, 1.0, quick=True)
        film.tap(_button(film, card, "Invia avviso di prova al telefono"), 0.6)
        summaries = page.locator(".summary-card")
        film.step(summaries.locator(".summary-kind").first)
        film.look(summaries.locator(".summary-kind").first)
        film.middle()
        film.look(_button(film, summaries, "Salva riepiloghi"), 1.0)
        film.between()


@scene("waste")
def waste(film: Studio, browser: Browser) -> None:
    with world.panel(browser, lang=film.lang) as (_, page, _stack):
        film.page = page
        film.step(page.locator("#pickups"))
        film.look(page.locator("#pickups"), 2.4)
        by_hand = page.locator("#ics-manual-open")
        film.step(by_hand)
        film.tap(page.locator("#menu-btn"))
        film.tap(page.locator("#menu-ics"), 0.5)
        film.look(by_hand, 1.0)
        film.middle()
        film.tap(by_hand, 0.5, quick=True)
        body, title = page.locator("#manual-body"), page.locator("#manual-title")
        card = body.locator("fieldset").first
        film.step(card)
        film.tap(card.locator("input[type=checkbox]"))
        film.choose(_field(film, card, "Frequenza"), "Ogni 2 settimane")
        first = _field(film, card, "Primo ritiro")
        film.step(first)
        film.write(first, world.next_tuesday().isoformat())
        film.look(first, 0.8)
        film.step(*(body.locator(".manual-title", has_text=film.ui(t))
                    for t in ("Date da saltare", "Ritiri spostati")))  # fmt: skip
        for text in ("Date da saltare", "Ritiri spostati"):
            film.look(body.locator(".manual-title", has_text=film.ui(text)), 1.2)
        save = page.locator("#manual-save")
        film.step(save)
        film.look(save)
        film.middle()
        film.tap(save, 3.4, quick=True)
        assert title.is_hidden()
        film.step(page.locator("#ics-title"))
        film.look(page.locator("#ics-title"), 1.6)
        film.middle()
        film.look(page.locator("#ics-body form.ics-form .ics-source, #ics-body form.ics-form").last)
        film.between()


@scene("lists")
def lists(film: Studio, browser: Browser) -> None:
    with world.panel(browser, lang=film.lang) as (_, page, _stack):
        film.page = page
        opened, body = page.locator("#todo-btn"), page.locator("#todos-body")

        def row(text: str) -> Locator:
            return body.locator(".todo-row", has_text=world.say(text, film.lang))

        film.step(opened)
        film.look(opened)
        film.middle()
        film.tap(opened, 0.6, quick=True)
        add = _button(film, body.locator(".todo-add"), "Aggiungi")
        film.step(add)
        film.write(body.locator(".todo-add input"), world.say("Uova", film.lang))
        film.tap(add, 0.6)
        film.look(row("Uova"), 0.8)
        film.step(row("Latte"))
        film.tap(row("Latte").locator("input"), 0.6)
        film.look(row("Latte"), 1.0)
        gone = _button(film, row("Mele"), "Rimuovi")
        film.step(gone)
        film.look(gone)
        film.middle()
        film.tap(gone, 0.6, quick=True)
        film.step(body.locator(".todo-list").first)
        film.look(body.locator(".todo-list").first)
        film.between()
        film.tap(page.locator("#todos-close"))
        film.tap(page.locator("#menu-btn"))
        item, forward = page.locator("#menu-wizard"), page.locator("#wizard-next")
        film.step(item)
        film.look(item, 1.0)
        film.middle()
        film.tap(item, 0.4, quick=True)
        for number in range(4):
            film.tap(forward, 0.1, quick=number > 0)
        choice = _switch(page.locator("#wizard-body"), world.say("Spesa", film.lang)).first
        film.look(choice, 1.2)
        film.between()


@scene("shifts")
def shifts(film: Studio, browser: Browser) -> None:
    with world.panel(browser, lang=film.lang) as (_, page, _stack):
        film.page = page
        who, name = page.locator("#shift-person"), world.say("Mattina", film.lang)
        film.step(who)
        film.tap(page.locator("#menu-btn"))
        film.tap(page.locator("#menu-shifts"), 0.5)
        film.choose(who, label="Marco")
        models = page.locator("#shifts-models")
        add = _button(film, models, "Aggiungi turno")
        film.step(add)
        film.look(add, 1.0)
        film.middle()
        film.tap(add, quick=True)
        row = models.locator(".shift-row:not(.shift-head)").last
        film.write(row.locator("input[type=text]").first, name)
        times = row.locator("input[type=text]")
        film.step(times.nth(2), page.locator(".timepick"))
        _set_time(film, times.nth(2), "06:00")
        _set_time(film, times.nth(3), "14:00")
        save = _button(film, models, "Salva turni")
        film.step(save)
        film.look(save)
        film.middle()
        film.tap(save, 0.8, quick=True)
        box = page.locator("#shifts-calendar")
        put = _field(film, box, "Turno da mettere")
        film.step(put)
        film.tap(page.locator("#tab-calendar"), 0.5)
        film.choose(put, label=name)
        apply = _button(film, box, "Applica ai giorni scelti")
        film.step(apply)
        film.tap(box.locator(".month-nav button").last, 0.5)
        for number in (4, 5, 6):
            film.tap(_day_cell(box, number), 0.1, quick=number > 4)
        film.look(apply, 0.8)
        film.middle()
        film.tap(apply, 1.2, quick=True)
        film.step(put)
        film.choose(put, "Nessun turno")
        film.look(put)
        film.between()


@scene("shift-photo")
def shift_photo(film: Studio, browser: Browser) -> None:
    with world.panel(browser, lang=film.lang) as (home, page, _stack):
        film.page = page
        home.photo_entities, home.photo_entity = [], ""
        home.config["shifts"] = {"marco": home.shift_types()}
        world.set_webcam(page, film.lang)
        tab, photo = page.locator("#tab-photo"), page.locator("#shifts-photo")
        film.step(tab)
        film.tap(page.locator("#menu-btn"))
        film.tap(page.locator("#menu-shifts"), 0.5)
        film.choose(page.locator("#shift-person"), label="Marco")
        film.look(tab, 0.8)
        film.middle()
        film.tap(tab, 0.6, quick=True)
        how = _button(film, photo, "Come attivo l'AI in Home Assistant?")
        film.step(how)
        film.look(how)
        film.middle()
        film.tap(how, 0.6, quick=True)
        for button in ("#ai-key", "#ai-add"):
            film.step(page.locator(button))
            film.look(page.locator(button), 2.0)
        control = page.locator("#ai-check")
        film.step(control)
        film.look(control)
        film.middle()
        home.photo_entities = [{"entity_id": "ai_task.gemini", "name": "Google AI"}]
        film.tap(control, 0.8, quick=True)
        film.look(page.locator("#ai-found"))
        attempt, result = page.locator("#ai-try"), page.locator("#ai-result")
        film.step(attempt)
        home.photo_test = ["running", "ok"]
        film.tap(attempt, 0.3)
        page.get_by_text(film.ui("Funziona ✓")).wait_for(timeout=15000)
        film.cut()
        film.look(result)
        film.between()
        film.tap(page.locator("#ai-close"), 0.6)
        name = page.locator("#photo-name")
        film.step(name)
        film.write(name, "M. Rossi")
        film.look(name, 0.8)
        film.between()
        film.tap(_button(film, photo, "Salva"), 0.6)
        take, camera = page.locator("#photo-take"), page.locator("#webcam-video")
        row = page.locator(".photo-row").first
        film.step(camera)
        film.look(page.locator(".photo-buttons").first, 0.8)
        film.tap(take, 1.0, quick=True)
        film.look(camera, 1.0)
        film.middle()
        film.tap(page.locator("#webcam-shot"), 0.3)
        row.wait_for(timeout=15000)
        film.cut()
        film.look(row, 1.6)
        film.tap(page.locator("#tab-calendar"), 0.9)
        film.hold(1.4)
        film.between()


@scene("expenses")
def expenses(film: Studio, browser: Browser) -> None:
    with world.panel(browser, lang=film.lang) as (home, page, stack):
        film.page = page
        desk, today = home.expenses, date.today()
        assert desk is not None

        def w(text: str) -> str:
            return world.say(text, film.lang)

        stack.run(desk.run("settings", {"enabled": True}))
        start = today.replace(day=1) - timedelta(days=330)
        for name, category, amount, end in (
            ("Palestra", "health", 29.9, 75),
            ("Assicurazione casa", "insurance", 18.5, 140),
        ):
            row = {
                "name": w(name),
                "category": category,
                "amount": amount,
                "charge_from": start.isoformat(),
                "backfill": True,
                "contract": {
                    "end": (today + timedelta(days=end)).isoformat(),
                    "renews": True,
                    "notice": {"n": 1, "unit": "months"},
                },
            }
            stack.run(desk.run("item_save", row))
        stack.run(desk.run("settings", {"enabled": False}))
        # What the AI reads in the contract: the notice is not written in it.
        desk.ai = {
            "is_document": True,
            "kind": "contract",
            "name": "Internet",
            "provider": w("Telefoni Esempio"),
            "category": "internet",
            "amount": 39.95,
            "frequency": "monthly",
            "contract_number": "V-100 200",
            "start": (today - timedelta(days=300)).isoformat(),
            "minimum_months": 12,
            "renews": True,
            "renew_months": 12,
            "cancel_address": w("Via Prova 9\n20100 Milano"),
        }
        body, foot = page.locator("#expenses-body"), page.locator("#expenses-foot")
        use = body.locator(".switch-row").first
        film.step(use, page.locator("#expenses-title"))
        film.tap(page.locator("#menu-btn"))
        film.tap(page.locator("#menu-settings"), 0.5, quick=True)
        film.look(page.locator("#expenses-title"), 0.8)
        film.middle()
        film.tap(use.locator("input"))
        film.look(use)
        address = page.locator("#exp-address")
        film.step(address)
        film.write(address, w("Via Esempio 1\n39100 Bolzano"))
        film.look(address)
        film.middle()
        film.tap(foot.locator(".btn-primary"), 0.5)
        film.between()
        film.tap(foot.locator(".btn").first, 0.4)
        load = page.locator("#exp-load")
        film.step(load, page.locator("#menu-expenses"))
        film.tap(page.locator("#menu-btn"))
        film.tap(page.locator("#menu-expenses"), 0.6)
        film.look(load)
        film.middle()
        film.tap(load, 0.5, quick=True)
        pick, send = page.locator("#exp-pick"), page.locator("#exp-send")
        film.step(pick, send)
        film.look(pick, 1.0)
        pdf = {"name": "internet.pdf", "mimeType": "application/pdf", "buffer": b"%PDF-1.4 " * 9}
        page.locator("#exp-files").set_input_files([pdf])
        film.cut()
        film.look(send, 1.0)
        film.middle()
        film.tap(send, 0.3, quick=True)
        note, question = page.locator("#expenses-note"), page.locator(".exp-question")
        question.wait_for(timeout=15000)
        film.cut()
        film.step(note)
        film.look(note, 2.0)
        film.step(question)
        film.look(question, 1.2)
        film.middle()
        film.tap(question.locator(".btn").nth(1), 0.8, quick=True)
        film.look(page.locator(".exp-facts"))
        prepare, text = _button(film, body, "📄 Prepara la disdetta"), page.locator("#exp-l-body")
        film.step(prepare, text)
        film.look(prepare, 0.8)
        film.middle()
        film.tap(prepare, 0.8, quick=True)
        film.look(text, 1.6)
        pdf_button, mark = page.locator("#exp-pdf"), page.locator("#exp-mark")
        film.step(pdf_button, mark)
        film.look(pdf_button, 1.2)
        film.middle()
        film.tap(mark, 0.6, quick=True)
        film.look(page.locator("#exp-sent-save"), 0.6)
        film.between()
        film.tap(page.locator("#expenses-back"), 0.4)
        page.evaluate("() => FHExpenses.open()")
        page.locator("#exp-load").wait_for()
        film.cut()
        summary = _button(film, body, "Riepilogo")
        chart = page.locator(".exp-months")
        film.step(chart)
        film.tap(summary, 0.8)
        film.look(chart, 1.8)
        film.between()


@scene("phone")
def phone(film: Studio, browser: Browser) -> None:
    with world.panel(browser, "phone", film.lang) as (home, page, stack):
        film.page = page
        form = page.locator("#share-new")
        name = form.locator("[data-field=name]")
        film.step(name)
        film.tap(page.locator("#menu-btn"))
        film.tap(page.locator("#menu-share"), 0.5)
        film.write(name, world.say("Nonna Rosa", film.lang))
        persons = form.locator("[data-field=persons]")
        film.step(persons)
        film.tap(persons.locator("label", has_text="Sofia"), 0.1)
        film.tap(persons.locator("label", has_text="Luca"), 0.1)
        category = form.locator("[data-field=categories] label")
        category.filter(has_text=world.say("Famiglia", film.lang)).click()
        create = _button(film, form, "Crea invito")
        film.step(create)
        film.look(create, 1.0)
        film.middle()
        film.tap(create, 0.8, quick=True)
        film.look(page.locator("#share-link"))
        film.between()
        rosa = world.Phone(browser, active=False, lang=film.lang)
        try:
            rosa.open()
            film.turn_to(rosa.page)
            first, second = (rosa.page.locator(f"#android-step{n}") for n in (1, 2))
            film.step(first, second)
            film.look(first, 1.8)
            film.look(second, 1.8)
            film.middle()
            film.between()
            # The adult's phone again, with the new one waiting.
            rosa.page.locator("#install-continue").click()
            device = copy.deepcopy(home.guest["invites"][0])
            device.update(id="d1", status="pending", push=False, label="Android · Chrome")
            home.guest["devices"] = [device]
            stack.run(home.guest_changed())
            tab = page.locator("#share-tab-devices")
            confirm = _button(film, page.locator("#share-body"), "Conferma")
            page.locator("#share-title").scroll_into_view_if_needed()
            film.turn_to(page)
            film.step(confirm)
            film.tap(tab, 0.5)
            confirm.wait_for(timeout=8000)
            film.look(confirm, 1.0)
            film.middle()
            film.hold(0.5)
            film.tap(confirm, 0.8, quick=True)
            film.between()
            rosa.active = True
            rosa.page.reload()
            strip = rosa.page.locator("#push-banner")
            rosa.page.locator("#screen-main .event").first.wait_for(timeout=8000)
            strip.wait_for(timeout=8000)
            film.turn_to(rosa.page)
            film.step(strip)
            film.look(rosa.page.locator("#days .event").first, 0.8)
            film.look(strip, 1.0)
            film.middle()
            film.hold(0.5)
            film.tap(strip, 0.8, quick=True)
            film.hold(0.6)
            film.between()
        finally:
            rosa.close()


@scene("offline")
def offline(film: Studio, browser: Browser) -> None:
    rosa = world.Phone(browser, active=True, lang=film.lang)
    try:
        rosa.open()
        page = rosa.page
        page.locator("#screen-main .event").first.wait_for(timeout=8000)
        page.wait_for_timeout(1500)  # the copy is written
        film.page = page
        events = page.locator("#days .event")
        film.step(events.first, events.nth(1))
        film.look(events.first)
        film.look(events.nth(1))
        film.between()
        # Another view asks for its days: there is no internet, the copy answers.
        rosa.set_offline(True)
        film.tap(page.locator("#tab-week"), 0.6)
        film.tap(page.locator("#tab-list"), 0.6)
        film.step(page.locator("#offline"))
        film.look(page.locator("#offline"), 2.0)
        add, title = page.locator("#add-button"), world.say("Merenda con Sofia", film.lang)
        film.step(add)
        film.look(add, 1.0)
        film.middle()
        film.tap(add, 0.4, quick=True)
        film.write(page.locator("#f-title"), title)
        film.tap(page.locator("[data-name=person] .chip", has_text="Sofia"), 0.1)
        save, waiting = page.locator("#f-save"), page.locator(".event.queued").first
        film.step(save, waiting)
        film.look(save, 0.8)
        film.middle()
        film.tap(save, 0.8, quick=True)
        film.look(waiting, 1.6)
        film.between()
        rosa.set_offline(False)
        waiting.wait_for(state="detached", timeout=15000)
        page.wait_for_timeout(500)
        film.cut()
        sent = page.locator(".event", has_text=title).first
        film.step(sent)
        film.look(sent, 2.0)
        film.between()
    finally:
        rosa.close()


@scene("external")
def external(film: Studio, browser: Browser) -> None:
    with world.panel(browser, lang=film.lang) as (_, page, _stack):
        film.page = page
        item, form = page.locator("#menu-ics"), page.locator("#ics-body form.ics-form")
        film.step(item)
        film.tap(page.locator("#menu-btn"))
        film.look(item)
        film.middle()
        film.tap(item, 0.5, quick=True)
        name = world.say("Vacanze scolastiche", film.lang)
        kind = _field(film, form, "Tipo")
        film.step(_field(film, form, "Nome"), kind)
        film.write(_field(film, form, "Nome"), name)
        film.choose(kind, value="vacanze_scuola")
        person = _switch(form, "Sofia")
        film.step(person)
        film.tap(person)
        film.look(person)
        link, file = _button(film, form, "Da link"), _button(film, form, "Da file")
        film.step(link, file)
        film.look(link, 1.0)
        film.look(file, 1.0)
        film.middle()
        film.write(form.locator("input[type=url]"), "https://scuola.example.org/vacanze.ics")
        add = _button(film, form, "Aggiungi")
        film.step(add)
        film.look(add)
        film.middle()
        film.tap(add, 1.0, quick=True)
        film.look(page.locator("#ics-body .ics-card").first)
        film.between()
        film.tap(page.locator("#ics-close"), 0.3)
        page.reload()
        page.locator("body[data-ready='1']").wait_for(state="attached", timeout=10000)
        page.wait_for_timeout(900)
        film.cut()
        shown = page.locator("#week").get_by_text(name).first
        film.step(shown)
        film.look(shown, 2.0)
        film.between()


@scene("screen")
def screen(film: Studio, browser: Browser) -> None:
    with world.panel(browser, lang=film.lang) as (_, page, _stack):
        film.page = page
        views, body = page.locator("#view-switch"), page.locator("#wizard-body")
        film.step(views)
        for view in ("month", "list", "week"):
            film.tap(views.locator(f"[data-view={view}]"), 0.7)
        today = page.locator("#this-week")
        film.step(today)
        film.tap(page.locator("#next-week"), 0.6)
        film.look(today, 0.6)
        film.middle()
        film.tap(today, 0.6, quick=True)
        less = page.locator(".menu-switch")
        film.step(less)
        film.tap(page.locator("#menu-btn"))
        film.tap(less, 0.4)
        film.look(less)
        item, language = page.locator("#menu-wizard"), _field(film, body, "Lingua")
        film.step(item)
        film.look(item, 1.0)
        film.middle()
        film.tap(item, 0.6, quick=True)
        film.look(language, 1.4)
        film.between()
        for _ in range(5):
            page.locator("#wizard-next").click()
        page.wait_for_timeout(300)
        film.cut()
        theme = _field(film, body, "Tema")
        film.step(theme)
        film.choose(theme, value="dark")
        film.look(theme)
        film.step(page.locator("#wizard-next"))
        _last_step(film, 6)
        film.between()
