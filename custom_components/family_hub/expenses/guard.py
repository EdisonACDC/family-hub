"""Card and account numbers never go into Family Hub: a payment method is written in words.

``has_payment_number`` finds them so the field can be refused; ``mask`` takes them out of texts the
family did not write by hand (the lines of a bank statement).
"""

from __future__ import annotations

import re

_IBAN = re.compile(r"(?<![A-Z0-9])([A-Z]{2}\d{2}(?:[ \-.]?[A-Z0-9]){11,30})(?![A-Z0-9])")
_DIGITS = re.compile(r"(?<!\d)\d(?:[ \-./]?\d){11,22}(?!\d)")
_MASK = "•••"


# How long an IBAN is in some countries; elsewhere the shortest one with a right check is taken.
_LENGTHS = {
    **{"AT": 20, "BE": 16, "BG": 22, "CH": 21, "CZ": 24, "DE": 22, "DK": 18, "ES": 24, "FI": 18},
    **{"FR": 27, "GB": 22, "GR": 27, "HR": 21, "HU": 28, "IE": 22, "IT": 27, "LI": 21, "LU": 20},
    **{"NL": 18, "NO": 15, "PL": 28, "PT": 25, "RO": 24, "SE": 24, "SI": 19, "SK": 24, "SM": 27},
}


def _iban_ok(text: str) -> bool:
    code = re.sub(r"[^A-Z0-9]", "", text)
    if not 15 <= len(code) <= 34:
        return False
    return int("".join(str(int(c, 36)) for c in code[4:] + code[:4])) % 97 == 1


def _iban_in(text: str) -> str | None:
    """The IBAN a candidate begins with: words after it may have been read as part of it."""
    length = _LENGTHS.get(text[:2])
    for cut in range(15, len(text) + 1):
        size = len(re.sub(r"[^A-Z0-9]", "", text[:cut]))
        if text[cut - 1].isalnum() and length in (None, size) and _iban_ok(text[:cut]):
            return text[:cut]
    return None


def _card_ok(text: str) -> bool:
    digits = [int(c) for c in text if c.isdigit()]
    if not 13 <= len(digits) <= 19 or len(set(digits)) == 1:
        return False
    total = 0
    for index, digit in enumerate(reversed(digits)):
        value = digit * 2 if index % 2 else digit
        total += value - 9 if value > 9 else value
    return total % 10 == 0


def has_payment_number(text: str, strict: bool = False) -> bool:
    """True for an IBAN or a card number. ``strict`` (the payment method itself): also anything
    that looks like one, with a wrong check digit or any other long number."""
    upper = text.upper()
    if any(_iban_in(m.group(1)) for m in _IBAN.finditer(upper)):
        return True
    if strict:
        joined = re.sub(r"[ \-./]", "", upper)
        return bool(re.search(r"\d{11}|(?<![A-Z])[A-Z]{2}\d{2}[A-Z0-9]*\d{8}", joined))
    return any(_card_ok(m.group(0)) for m in _DIGITS.finditer(text))


def has_iban(text: str) -> bool:
    return any(_iban_in(m.group(1)) for m in _IBAN.finditer(text.upper()))


def mask(text: str) -> str:
    """The text without account and card numbers."""

    def hide(match: re.Match[str]) -> str:
        found = _iban_in(match.group(1).upper())
        return _MASK + match.group(1)[len(found) :] if found else match.group(0)

    clean = re.sub(_IBAN.pattern, hide, text, flags=re.IGNORECASE)
    return _DIGITS.sub(lambda m: _MASK if _card_ok(m.group(0)) else m.group(0), clean)
