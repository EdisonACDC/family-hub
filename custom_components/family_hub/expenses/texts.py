"""The words of the notices, in Italian, German and English."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from . import intake
from .letter import show_date

_SIGNS = {"EUR": "€", "USD": "$", "GBP": "£"}

TEXTS: dict[str, dict[str, str]] = {
    "it": {
        "title": "Spese di casa",
        "cancel": "{name}: puoi disdire fino al {date} ({when}). Poi il contratto continua.",
        "cancel_last": "{name}: puoi disdire fino al {date} ({when}).",
        "review": "Rivedi il contratto «{name}»: puoi disdire fino al {date} ({when}).",
        "end": "{name}: scade il {date} ({when}).",
        "charge": "{name}: pagamento il {date} ({when}).",
        "charge_amount": "{name}: pagamento di {amount} il {date} ({when}).",
        "rise": "{name}: il prezzo è salito da {old} a {new}. Sono {yearly} in più all'anno.",
        "say_cancel": "Promemoria: la disdetta di {name} scade {when}.",
        "say_review": "Promemoria: il contratto {name} è da rivedere.",
        "say_end": "Promemoria: {name} scade {when}.",
        "say_charge": "Promemoria: il pagamento di {name} è {when}.",
        "say_rise": "Promemoria: il prezzo di {name} è salito.",
        "say_chase": "Promemoria: la disdetta di {name} non ha ancora una conferma.",
        "chase": "{name}: hai mandato la disdetta il {date} e non hai segnato una conferma. "
        "Conviene sollecitare.",
        "days": "tra {n} giorni",
        "tomorrow": "domani",
        "today": "oggi",
        "btn_cancelled": "Ho disdetto",
        "btn_renew": "Rinnova",
        "btn_later": "Ricordamelo più tardi",
        "btn_letter": "📄 Prepara la disdetta",
        "btn_chase": "📄 Prepara il sollecito",
        "btn_confirmed": "Conferma ricevuta",
        "btn_compare": "Cerca alternative",
        "calendar": "Spese",
        "ev_cancel": "Ultimo giorno per disdire: {name}",
        "ev_end": "Scade: {name}",
        "ev_before": "{n} giorni prima",
        "ev_same": "il giorno stesso",
        "ev_time": ", dalle 9:00",
        "ev_charge": "Pagamento: {name}",
        "letter_file": "Disdetta {date}.pdf",
        "chase_file": "Sollecito {date}.pdf",
        "contract": "Contratto",
        "k_bill": "Bolletta",
        "l_saved": "Contratto salvato: {what}",
        "l_updated": "Contratto aggiornato: {what}",
        "l_bill": "Bolletta salvata: {what}",
        "l_check": "Ho letto il documento: {what}. Controlla e salva.",
        "l_failed": "Non sono riuscito a leggere il contratto. Il file è tra gli ultimi "
        "caricamenti.",
        "l_not_document": "Nel file non ho trovato un contratto o una bolletta. È tra gli ultimi "
        "caricamenti.",
        "l_ask": "Bolletta di {what}: nuova spesa o è di una voce che hai già?",
        "by": "disdetta entro il {date}",
        "incomplete": "da completare",
        "btn_open": "Apri",
        "btn_undo": "Annulla",
        "btn_again": "Riprova",
        "btn_new": "Nuova spesa",
        "l_which": "È un contratto o i turni?",
        "btn_document": "Contratto",
        "btn_shifts": "Turni",
        "btn_later_web": "Ricordamelo dopo",
        "push_cancel": "Una disdetta scade presto",
        "push_review": "C'è un contratto da rivedere",
        "push_end": "Una scadenza si avvicina",
        "push_charge": "Un pagamento si avvicina",
        "push_rise": "Un prezzo è aumentato",
        "push_chase": "C'è una disdetta da sollecitare",
        "push_saved": "Contratto salvato",
        "push_updated": "Contratto aggiornato",
        "push_bill": "Bolletta salvata",
        "push_check": "Un documento è da controllare",
        "push_ask": "C'è una domanda su una bolletta",
        "push_failed": "Un documento non è stato letto",
        "push_question": "Manca un dato in un contratto",
        "p_weekly": "/settimana",
        "p_monthly": "/mese",
        "p_bimonthly": " ogni 2 mesi",
        "p_quarterly": " ogni 3 mesi",
        "p_halfyearly": " ogni 6 mesi",
        "p_yearly": "/anno",
        "p_once": "",
        "p_variable": "",
        "q_amount": "{name}: quanto si paga?",
        "q_frequency": "{name}: ogni quanto si paga?",
        "q_frequency_held": "{name}: ogni quanto si pagano {held}?",
        "q_start": "{name}: da quando vale il contratto?",
        "q_minimum": "{name}: qual è la durata minima?",
        "q_renews": "{name}: alla fine si rinnova da solo?",
        "q_notice": "{name}: qual è il preavviso di disdetta?",
        "o_weekly": "Ogni settimana",
        "o_monthly": "Ogni mese",
        "o_bimonthly": "Ogni 2 mesi",
        "o_quarterly": "Ogni 3 mesi",
        "o_halfyearly": "Ogni 6 mesi",
        "o_yearly": "Ogni anno",
        "o_once": "Una volta sola",
        "o_variable": "Variabile",
        "o_no": "No",
        "o_none": "Nessuno",
        "o_none_minimum": "Nessuna",
        "o_yes_for": "Sì, di {length}",
        "u_days": "giorno|giorni",
        "u_weeks": "settimana|settimane",
        "u_months": "mese|mesi",
        "u_years": "anno|anni",
    },
    "de": {
        "title": "Haushaltskosten",
        "cancel": "{name}: Kündigung möglich bis {date} ({when}). Danach läuft der Vertrag weiter.",
        "cancel_last": "{name}: Kündigung möglich bis {date} ({when}).",
        "review": "Vertrag «{name}» prüfen: Kündigung möglich bis {date} ({when}).",
        "end": "{name}: läuft am {date} ab ({when}).",
        "charge": "{name}: Zahlung am {date} ({when}).",
        "charge_amount": "{name}: Zahlung von {amount} am {date} ({when}).",
        "rise": "{name}: Der Preis ist von {old} auf {new} gestiegen. Das sind {yearly} mehr im "
        "Jahr.",
        "say_cancel": "Erinnerung: Die Kündigungsfrist für {name} endet {when}.",
        "say_review": "Erinnerung: Der Vertrag {name} ist zu prüfen.",
        "say_end": "Erinnerung: {name} läuft {when} ab.",
        "say_charge": "Erinnerung: Die Zahlung für {name} ist {when}.",
        "say_rise": "Erinnerung: Der Preis für {name} ist gestiegen.",
        "say_chase": "Erinnerung: Die Kündigung von {name} ist noch nicht bestätigt.",
        "chase": "{name}: Kündigung am {date} geschickt, noch keine Bestätigung eingetragen. "
        "Am besten nachfragen.",
        "days": "in {n} Tagen",
        "tomorrow": "morgen",
        "today": "heute",
        "btn_cancelled": "Ich habe gekündigt",
        "btn_renew": "Verlängern",
        "btn_later": "Später erinnern",
        "btn_letter": "📄 Kündigung vorbereiten",
        "btn_chase": "📄 Erinnerung vorbereiten",
        "btn_confirmed": "Bestätigung erhalten",
        "btn_compare": "Alternativen suchen",
        "calendar": "Kosten",
        "ev_cancel": "Letzter Tag zum Kündigen: {name}",
        "ev_end": "Läuft ab: {name}",
        "ev_before": "{n} Tage vorher",
        "ev_same": "am Tag selbst",
        "ev_time": ", ab 9:00",
        "ev_charge": "Zahlung: {name}",
        "letter_file": "Kündigung {date}.pdf",
        "chase_file": "Erinnerung {date}.pdf",
        "contract": "Vertrag",
        "k_bill": "Rechnung",
        "l_saved": "Vertrag gespeichert: {what}",
        "l_updated": "Vertrag aktualisiert: {what}",
        "l_bill": "Rechnung gespeichert: {what}",
        "l_check": "Dokument gelesen: {what}. Bitte prüfen und speichern.",
        "l_failed": "Ich konnte den Vertrag nicht lesen. Die Datei liegt bei den letzten Uploads.",
        "l_not_document": "In der Datei war kein Vertrag und keine Rechnung zu finden. Sie liegt "
        "bei den letzten Uploads.",
        "l_ask": "Rechnung von {what}: neue Ausgabe, oder gehört sie zu einem Eintrag?",
        "by": "kündbar bis {date}",
        "incomplete": "unvollständig",
        "btn_open": "Öffnen",
        "btn_undo": "Rückgängig",
        "btn_again": "Nochmal versuchen",
        "btn_new": "Neue Ausgabe",
        "l_which": "Ist das ein Vertrag oder der Schichtplan?",
        "btn_document": "Vertrag",
        "btn_shifts": "Schichten",
        "btn_later_web": "Später erinnern",
        "push_cancel": "Eine Kündigungsfrist endet bald",
        "push_review": "Ein Vertrag ist zu prüfen",
        "push_end": "Ein Ablauf rückt näher",
        "push_charge": "Eine Zahlung steht bevor",
        "push_rise": "Ein Preis ist gestiegen",
        "push_chase": "Bei einer Kündigung nachfragen",
        "push_saved": "Vertrag gespeichert",
        "push_updated": "Vertrag aktualisiert",
        "push_bill": "Rechnung gespeichert",
        "push_check": "Ein Dokument ist zu prüfen",
        "push_ask": "Es gibt eine Frage zu einer Rechnung",
        "push_failed": "Ein Dokument wurde nicht gelesen",
        "push_question": "In einem Vertrag fehlt eine Angabe",
        "p_weekly": "/Woche",
        "p_monthly": "/Monat",
        "p_bimonthly": " alle 2 Monate",
        "p_quarterly": " alle 3 Monate",
        "p_halfyearly": " alle 6 Monate",
        "p_yearly": "/Jahr",
        "p_once": "",
        "p_variable": "",
        "q_amount": "{name}: Wie viel kostet es?",
        "q_frequency": "{name}: Wie oft wird bezahlt?",
        "q_frequency_held": "{name}: Wie oft werden {held} bezahlt?",
        "q_start": "{name}: Seit wann gilt der Vertrag?",
        "q_minimum": "{name}: Wie lang ist die Mindestlaufzeit?",
        "q_renews": "{name}: Verlängert sich der Vertrag automatisch?",
        "q_notice": "{name}: Wie lang ist die Kündigungsfrist?",
        "o_weekly": "Wöchentlich",
        "o_monthly": "Monatlich",
        "o_bimonthly": "Alle 2 Monate",
        "o_quarterly": "Vierteljährlich",
        "o_halfyearly": "Halbjährlich",
        "o_yearly": "Jährlich",
        "o_once": "Einmalig",
        "o_variable": "Variabel",
        "o_no": "Nein",
        "o_none": "Keine",
        "o_none_minimum": "Keine",
        "o_yes_for": "Ja, um {length}",
        "u_days": "Tag|Tage",
        "u_weeks": "Woche|Wochen",
        "u_months": "Monat|Monate",
        "u_years": "Jahr|Jahre",
    },
    "en": {
        "title": "Household expenses",
        "cancel": "{name}: you can cancel until {date} ({when}). After that the contract goes on.",
        "cancel_last": "{name}: you can cancel until {date} ({when}).",
        "review": "Review the contract “{name}”: you can cancel until {date} ({when}).",
        "end": "{name}: ends on {date} ({when}).",
        "charge": "{name}: payment on {date} ({when}).",
        "charge_amount": "{name}: payment of {amount} on {date} ({when}).",
        "rise": "{name}: the price went up from {old} to {new}. That is {yearly} more a year.",
        "say_cancel": "Reminder: the time to cancel {name} runs out {when}.",
        "say_review": "Reminder: the contract {name} is to be reviewed.",
        "say_end": "Reminder: {name} expires {when}.",
        "say_charge": "Reminder: the payment for {name} is {when}.",
        "say_rise": "Reminder: the price of {name} went up.",
        "say_chase": "Reminder: the cancellation of {name} is not confirmed yet.",
        "chase": "{name}: you sent the cancellation on {date} and no confirmation is marked. "
        "It is time to ask for it.",
        "days": "in {n} days",
        "tomorrow": "tomorrow",
        "today": "today",
        "btn_cancelled": "I cancelled it",
        "btn_renew": "Renew",
        "btn_later": "Remind me later",
        "btn_letter": "📄 Prepare the cancellation",
        "btn_chase": "📄 Prepare the reminder",
        "btn_confirmed": "Confirmation received",
        "btn_compare": "Find alternatives",
        "calendar": "Expenses",
        "ev_cancel": "Last day to cancel: {name}",
        "ev_end": "Ends: {name}",
        "ev_before": "{n} days before",
        "ev_same": "on the day",
        "ev_time": ", from 9:00",
        "ev_charge": "Payment: {name}",
        "letter_file": "Cancellation {date}.pdf",
        "chase_file": "Reminder {date}.pdf",
        "contract": "Contract",
        "k_bill": "Bill",
        "l_saved": "Contract saved: {what}",
        "l_updated": "Contract updated: {what}",
        "l_bill": "Bill saved: {what}",
        "l_check": "Document read: {what}. Check it and save.",
        "l_failed": "I could not read the contract. The file is in the latest uploads.",
        "l_not_document": "No contract or bill was found in the file. It is in the latest uploads.",
        "l_ask": "Bill from {what}: a new expense, or one you already have?",
        "by": "cancel by {date}",
        "incomplete": "to be completed",
        "btn_open": "Open",
        "btn_undo": "Undo",
        "btn_again": "Try again",
        "btn_new": "New expense",
        "l_which": "Is it a contract, or the work shifts?",
        "btn_document": "Contract",
        "btn_shifts": "Shifts",
        "btn_later_web": "Remind me later",
        "push_cancel": "A cancellation is due soon",
        "push_review": "There is a contract to review",
        "push_end": "Something expires soon",
        "push_charge": "A payment is coming up",
        "push_rise": "A price went up",
        "push_chase": "A cancellation needs a reminder",
        "push_saved": "Contract saved",
        "push_updated": "Contract updated",
        "push_bill": "Bill saved",
        "push_check": "A document is to be checked",
        "push_ask": "There is a question about a bill",
        "push_failed": "A document could not be read",
        "push_question": "Something is missing in a contract",
        "p_weekly": "/week",
        "p_monthly": "/month",
        "p_bimonthly": " every 2 months",
        "p_quarterly": " every 3 months",
        "p_halfyearly": " every 6 months",
        "p_yearly": "/year",
        "p_once": "",
        "p_variable": "",
        "q_amount": "{name}: how much is it?",
        "q_frequency": "{name}: how often is it paid?",
        "q_frequency_held": "{name}: how often is {held} paid?",
        "q_start": "{name}: when did the contract begin?",
        "q_minimum": "{name}: what is the minimum length?",
        "q_renews": "{name}: does it renew by itself at the end?",
        "q_notice": "{name}: what is the notice to cancel?",
        "o_weekly": "Every week",
        "o_monthly": "Every month",
        "o_bimonthly": "Every 2 months",
        "o_quarterly": "Every 3 months",
        "o_halfyearly": "Every 6 months",
        "o_yearly": "Every year",
        "o_once": "Once",
        "o_variable": "Varies",
        "o_no": "No",
        "o_none": "None",
        "o_none_minimum": "None",
        "o_yes_for": "Yes, for {length}",
        "u_days": "day|days",
        "u_weeks": "week|weeks",
        "u_months": "month|months",
        "u_years": "year|years",
    },
}


def words(language: str) -> dict[str, str]:
    return TEXTS.get(language, TEXTS["en"])


def money(value: float, currency: str, language: str) -> str:
    """1.234,50 € in Italian and German, €1,234.50 in English; other currencies by their code."""
    sign = _SIGNS.get(currency, currency)
    text = f"{value:,.2f}"
    if language == "en":
        return f"{sign}{text}" if len(sign) == 1 else f"{sign} {text}"
    return text.replace(",", " ").replace(".", ",").replace(" ", ".") + f" {sign}"


_PRICE = re.compile(r"(?:[€$£]\s*)?\b\d[\d.,']*[.,]\d{2}\b(?:\s*(?:[€$£]|[A-Z]{3}\b))?")


def spoken_name(item: dict[str, Any]) -> str:
    """The name of an entry as the tablet and Alexa may give it: never the number of the contract
    or a price somebody wrote in it."""
    name = str(item["name"])
    for key in ("contract_number", "customer_number"):
        if number := str(item.get(key) or ""):
            name = name.replace(number, "")
    name = " ".join(_PRICE.sub("", name).split()).strip(" -–,:/()")
    return name or str(item.get("provider") or "") or "…"


def reminders(steps: list[int], language: str) -> str:
    """When the notices of a date come: "30 giorni prima, 7 giorni prima, il giorno stesso"."""
    text = words(language)
    said = [text["ev_before"].format(n=n) if n else text["ev_same"] for n in sorted(steps)[::-1]]
    return ", ".join(said) + text["ev_time"] if said else ""


def notice(
    found: dict[str, Any], item: dict[str, Any], currency: str, language: str, *, aloud: bool
) -> str:
    """The sentence of a notice. ``aloud`` (the tablet and Alexa, that anybody at home sees or
    hears): without amounts."""
    text = words(language)
    kind = found["kind"]
    values = {"name": item["name"]}
    if aloud:
        values["name"] = spoken_name(item)
    if kind == "rise":
        if aloud:
            return text["say_rise"].format(**values)
        for key in ("old", "new", "yearly"):
            values[key] = money(found[key], currency, language)
        return text["rise"].format(**values)
    days = found["days"]
    values["date"] = show_date(date.fromisoformat(found["date"]), language)
    values["when"] = (
        text["today"]
        if days == 0
        else text["tomorrow"]
        if days == 1
        else text["days"].format(n=days)
    )
    if aloud:
        return text[f"say_{kind}"].format(**values)
    if kind == "charge" and item["amount"] is not None:
        values["amount"] = money(item["amount"], currency, language)
        kind = "charge_amount"
    if kind == "cancel" and not item["contract"]["renews"]:
        kind = "cancel_last"
    return text[kind].format(**values)


# ----- what was loaded ("Ultimi caricamenti") -----------------------------------------------------


def question(key: str, item: dict[str, Any], currency: str, language: str) -> str:
    """ "Internet Telekom: qual è il preavviso di disdetta?" """
    text = words(language)
    held = item.get("held") if key == "frequency" else None
    return text[f"q_{key}_held" if held is not None else f"q_{key}"].format(
        name=intake.label(item), held=money(held or 0, currency, language)
    )


def option(key: str, value: str, currency: str, language: str) -> str:
    """An answer as it is shown on a button."""
    text = words(language)
    if key == "frequency":
        return text[f"o_{value}"]
    if value in ("no", "none"):
        return text["o_none_minimum" if (key, value) == ("minimum", "none") else f"o_{value}"]
    if match := re.fullmatch(r"(\d+)([a-z]+)", value):
        one, more = text[f"u_{match[2]}"].split("|")
        length = f"{match[1]} {one if match[1] == '1' else more}"
        return text["o_yes_for"].format(length=length) if key == "renews" else length
    if key == "amount":
        return money(float(value), currency, language)
    return show_date(date.fromisoformat(value), language)


def loaded(
    what: str, load: dict[str, Any], view: dict[str, Any] | None, currency: str, language: str
) -> str:
    """The line about a load: what was saved, or what is wanted. ``view``: the entry, if any."""
    text = words(language)
    if what == "which":
        return text["l_which"]
    parts = [str(load.get("name") or "") or text["contract"]]
    if view is not None:
        parts = [intake.label(view)]
    if what == "bill" and load.get("paid"):
        parts.append(money(load["paid"]["amount"], currency, language))
        parts.append(show_date(date.fromisoformat(load["paid"]["date"]), language))
    elif what in ("saved", "updated") and view is not None:
        if view["amount"] is not None:
            price = money(view["amount"], currency, language)
            parts.append(price + text[f"p_{view['frequency']}"])
        if view["cancel_by"]:
            day = show_date(date.fromisoformat(view["cancel_by"]), language)
            parts.append(text["by"].format(date=day))
        elif view["missing"]:
            parts.append(text["incomplete"])
    elif what == "failed" and load.get("reason") == "not_document":
        what = "not_document"
    return text[f"l_{what}"].format(what=", ".join(parts))
