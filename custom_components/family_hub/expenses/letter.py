"""The cancellation letter: its words (from ``data/letters.json``), its page, and its e-mail.

A family can change the words without touching the integration: a file ``family_hub/letters.json``
in Home Assistant's configuration folder is read on top of the one here (see README).
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date
from typing import Any
from urllib.parse import quote

from . import dates, pdf

VARIANTS = ("ordinary", "price", "move", "death", "chase")
LANGUAGES = ("it", "de", "en")
BLANK = "[…]"
MAX_TEXT = 6000
_FIELD = re.compile(r"\{(\w+)\}")


class LetterError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code
        self.status = 422


_MONTHS = (
    *("January", "February", "March", "April", "May", "June", "July"),
    *("August", "September", "October", "November", "December"),
)


def show_date(day: date | None, language: str) -> str:
    """As it is written in a letter: 31/03/2027, 31.03.2027, 31 March 2027."""
    if day is None:
        return ""
    if language == "it":
        return f"{day:%d/%m/%Y}"
    if language == "de":
        return f"{day:%d.%m.%Y}"
    return f"{day.day} {_MONTHS[day.month - 1]} {day.year}"


def default_language(templates: dict[str, Any], country: str, language: str) -> str:
    """The provider reads the letter: the country's language first. Where a country has more than
    one, the family's when it is one of them. Any other country: English. No country: the
    family's language."""
    if not country:
        return language if language in LANGUAGES else "en"
    spoken = templates.get("languages", {}).get(country) or ["en"]
    return language if language in spoken else str(spoken[0])


def template_for(templates: dict[str, Any], country: str, language: str) -> dict[str, Any]:
    """The country's own letter in this language, else the general one of the language."""
    letters = templates["letters"]
    general = letters.get(language) or letters["en"]
    return {**general, **letters.get(f"{country}-{language}", {})}


def _fill(text: str, values: dict[str, str]) -> str:
    return _FIELD.sub(lambda m: values.get(m.group(1)) or BLANK, text)


def _printed(text: str) -> str:
    """A name as a letter has it: without the emoji it may carry on the screen (never without a
    letter: those the font does not have are said to the person)."""
    kept = "".join(
        char
        for char in text
        if not (pdf.unsupported(char) and unicodedata.category(char) in ("So", "Sk", "Mn", "Cf"))
    )
    return re.sub(r" {2,}", " ", kept).strip()


def place_of(address: str) -> str:
    """The town of an address: the line with the postal code, without it."""
    for line in reversed([row.strip() for row in address.splitlines() if row.strip()]):
        if match := re.match(r"(?:[A-Z]{1,3}[- ])?\d{4,6}\s+(.+)", line):
            return re.sub(r"\s*\([A-Z]{2}\)\s*$", "", match.group(1)).strip()
    return ""


def compose(
    templates: dict[str, Any],
    item: dict[str, Any],
    wanted: dict[str, Any],
    *,
    country: str,
    language: str,
    holder: str,
    address: str,
    today: date,
) -> dict[str, Any]:
    """The letter ready to be read and changed, and what is missing in it. ``wanted``: variant,
    language, debit (stop the direct debits too) and the fields of the variant."""
    variant = str(wanted.get("variant") or "ordinary")
    if variant not in VARIANTS:
        raise LetterError("invalid")
    chosen = str(wanted.get("language") or "")
    if chosen not in LANGUAGES:
        chosen = default_language(templates, country, language)
    item = {
        **item,
        **{
            key: _printed(item[key])
            for key in ("name", "provider", "holder_name", "holder_address", "cancel_address")
        },
    }
    holder, address = _printed(holder), _printed(address)
    template = template_for(templates, country, chosen)
    words = template["variants"][variant]
    cancellation = item.get("cancellation") or {}
    sent = dates.parse(cancellation.get("sent"))
    end = dates.parse(cancellation.get("end")) or dates.end_if_cancelled(item["contract"], today)

    def text(key: str) -> str:
        value = wanted.get(key)
        return value.strip()[:300] if isinstance(value, str) else ""

    def day(key: str) -> str:
        return show_date(dates.parse(wanted.get(key)), chosen)

    values = {
        "provider": item["provider"],
        "name": item["name"],
        "contract_number": item["contract_number"],
        "customer_number": item["customer_number"],
        "end": show_date(end, chosen),
        "sent": show_date(sent, chosen),
        "increase_date": day("increase_date"),
        "move_date": day("move_date"),
        "new_address": ", ".join(text("new_address").splitlines()),
        "deceased": text("deceased"),
        "death_date": day("death_date"),
    }
    values["effect"] = _fill(template["effect"] if end else template["effect_unknown"], values)
    sender_name = item["holder_name"] or holder
    sender_address = item["holder_address"] or address
    recipient = item["cancel_address"]
    if recipient and item["provider"] and item["provider"].casefold() not in recipient.casefold():
        recipient = f"{item['provider']}\n{recipient}"

    needed = {
        "sender": sender_name,
        "sender_address": sender_address,
        "provider_address": item["cancel_address"],
        "contract_number": item["contract_number"],
    }
    # The fields this variant writes must be there too.
    for key in ("increase_date", "move_date", "new_address", "deceased", "death_date"):
        if any("{" + key + "}" in part for part in (words["subject"], *words["body"])):
            needed[key] = values[key]
    missing = [key for key, value in needed.items() if not value]

    numbers = [_fill(template["contract_line"], values)]
    if values["customer_number"]:
        numbers.append(_fill(template["customer_line"], values))
    paragraphs = [_fill(part, values) for part in words["body"]]
    if wanted.get("debit") and variant != "chase":
        paragraphs.append(_fill(template["debit"], values))
    if words.get("confirm", True):
        paragraphs.append(_fill(template["confirm"], values))
    town = place_of(sender_address)
    written = show_date(today, chosen)
    return {
        "variant": variant,
        "language": chosen,
        "country": country,
        "sender": "\n".join(part for part in (sender_name, sender_address) if part),
        "recipient": recipient or item["provider"],
        "place_date": _fill(template["place_date"], {"place": town, "date": written})
        if town
        else written,
        "subject": _fill(words["subject"], values),
        "body": "\n\n".join(["\n".join(numbers), _fill(template["greeting"], values), *paragraphs])
        + "\n\n"
        + template["closing"],
        "signature": sender_name,
        "end": end.isoformat() if end else "",
        "missing": missing,
        "sending": template.get("sending", ""),
    }


def checked(raw: Any) -> dict[str, str]:
    """The letter as the page sends it back, after the person changed it."""
    if not isinstance(raw, dict):
        raise LetterError("invalid")
    found = {}
    for key in ("sender", "recipient", "place_date", "subject", "body", "signature", "language"):
        value = raw.get(key, "")
        if not isinstance(value, str) or len(value) > MAX_TEXT:
            raise LetterError("invalid")
        found[key] = pdf.clean(value.replace("\r\n", "\n")).strip()
    if not found["body"] or not found["subject"]:
        raise LetterError("letter_empty")
    if found["language"] not in LANGUAGES:
        found["language"] = "en"
    return found


def render(raw: Any) -> bytes:
    """The A4 page. A long text is written a little smaller; one that does not fit on a page even
    so is refused, and so are letters the font does not have."""
    letter = checked(raw)
    if pdf.unsupported("".join(letter.values())):
        raise LetterError("letter_characters")
    left, right, top = 25 * pdf.MM, 20 * pdf.MM, 20 * pdf.MM
    width = pdf.WIDTH - left - right
    for size in (11.0, 10.5, 10.0, 9.5, 9.0, 8.5):
        step = size * 1.36
        lines: list[pdf.Line] = []
        y = top

        def block(
            text: str,
            x: float,
            wide: float,
            font: str = pdf.REGULAR,
            size: float = size,
            lines: list[pdf.Line] = lines,
        ) -> None:
            nonlocal y
            for row in pdf.wrap(text, font, size, wide):
                y += size * 1.36
                if row:
                    lines.append(pdf.Line(x, y, row, font, size))

        block(letter["sender"], left, width / 2)
        # The window of an envelope: the address is 45 mm from the top, or under a long sender.
        y = max(y + step, 45 * pdf.MM)
        block(letter["recipient"], left, width * 0.6)
        y = max(y + step, 85 * pdf.MM)
        wide = pdf.text_width(letter["place_date"], pdf.REGULAR, size)
        block(letter["place_date"], max(left, pdf.WIDTH - right - wide - 1), width)
        y += step
        block(letter["subject"], left, width, pdf.BOLD)
        y += step
        block(letter["body"], left, width)
        # Room to sign between the closing and the name.
        sign = y + 16 * pdf.MM
        y = sign + 2
        block(letter["signature"], left, width / 2)
        if y <= pdf.HEIGHT - 15 * pdf.MM:
            return pdf.build(lines, [(left, sign, 70 * pdf.MM)], letter["language"])
    raise LetterError("letter_too_long")


def mailto(raw: Any, email: str) -> str:
    """The same letter as an e-mail to finish in the person's own mail program."""
    letter = checked(raw)
    parts = [letter["body"], letter["signature"]]
    if letter["sender"]:
        parts.append(letter["sender"].removeprefix(letter["signature"]).strip())
    body = "\n\n".join(part for part in parts if part).replace("\n", "\r\n")
    subject = letter["subject"].replace("\n", " ")
    return (
        f"mailto:{quote(email, safe='@')}"
        f"?subject={quote(subject, safe='')}&body={quote(body, safe='')}"
    )
