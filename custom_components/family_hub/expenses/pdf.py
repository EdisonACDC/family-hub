"""One A4 page of text as a PDF, written by hand: no library to install.

The text uses Helvetica, one of the fonts every PDF reader has, so nothing is embedded; it can be
selected and searched. Western letters use the reader's standard encoding. Many readers do not have
the letters of other Latin alphabets (ș, ą, č, ő...): those are the plain letter with its accent
drawn over it, and still copied as the right letter, so a name is never printed wrong.
"""

from __future__ import annotations

import unicodedata
import zlib
from dataclasses import dataclass

WIDTH, HEIGHT = 595.28, 841.89  # A4 in points
MM = 72 / 25.4
REGULAR, BOLD = "F1", "F2"

# The widths of Helvetica and Helvetica-Bold (thousandths of the size), from the space to "~".
_ADVANCE = {
    REGULAR: (
        "278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556"
        " 556 556 556 556 278 278 584 584 584 556 1015 667 667 722 722 667 611 778 722 278 500 667"
        " 556 833 722 778 667 778 722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 556"
        " 556 500 556 556 278 556 556 222 222 500 222 833 556 556 556 556 333 500 278 556 500 722"
        " 500 500 500 334 260 334 584"
    ),
    BOLD: (
        "278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556 556 556"
        " 556 556 556 556 333 333 584 584 584 611 975 722 722 722 722 667 611 778 722 278 556 722"
        " 611 833 722 778 667 778 722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 556"
        " 611 556 611 556 333 611 611 278 278 556 278 889 611 611 611 611 389 556 333 611 556 778"
        " 556 556 500 389 280 389 584"
    ),
}
_WIDTHS = {
    font: {chr(32 + i): int(w) for i, w in enumerate(row.split())} for font, row in _ADVANCE.items()
}
# The same for some signs: (Helvetica, Helvetica-Bold).
_MORE = {
    "€": (556, 556),
    "–": (556, 556),
    "—": (1000, 1000),
    "‘": (222, 278),
    "’": (222, 278),
    "‚": (222, 278),
    "“": (333, 500),
    "”": (333, 500),
    "„": (333, 500),
    "…": (1000, 1000),
    "•": (350, 350),
    "·": (278, 278),
    "§": (556, 556),
    "ß": (611, 611),
    "«": (556, 556),
    "»": (556, 556),
    "º": (365, 365),
    "ª": (370, 370),
    "°": (400, 400),
    "æ": (889, 889),
    "Æ": (1000, 1000),
    "œ": (944, 944),
    "Œ": (1000, 1000),
    "ø": (611, 611),
    "Ø": (778, 778),
    "ð": (556, 611),
    "þ": (556, 611),
    "ì": (278, 278),
    "í": (278, 278),
    "î": (278, 278),
    "ï": (278, 278),
    "ł": (222, 278),
    "Ł": (556, 611),
    "ı": (278, 278),
    "\u00a0": (278, 278),
}
_ACCENTS = {
    "\u0300": "grave",
    "\u0301": "acute",
    "\u0302": "circumflex",
    "\u0303": "tilde",
    "\u0304": "macron",
    "\u0306": "breve",
    "\u0307": "dotaccent",
    "\u0308": "dieresis",
    "\u030a": "ring",
    "\u030b": "hungarumlaut",
    "\u030c": "caron",
    "\u0326": "commaaccent",
    "\u0327": "cedilla",
    "\u0328": "ogonek",
}
# Letters every reader has under a name of their own.
_NAMES = {"ł": "lslash", "Ł": "Lslash", "ı": "dotlessi"}


def _parts(char: str) -> tuple[str, str] | None:
    """The plain letter and the accent to draw: ("s", "commaaccent") for "ș"."""
    if char in "đĐ":
        return ("d" if char == "đ" else "D"), "bar"
    parts = unicodedata.normalize("NFD", char)
    if len(parts) == 2 and parts[0].isascii() and parts[0].isalpha() and parts[1] in _ACCENTS:
        return parts[0], _ACCENTS[parts[1]]
    return None


def _glyph(char: str) -> str | None:
    """The font's name of the letter to print, or None for one that cannot be printed."""
    if char in _NAMES:
        return _NAMES[char]
    if (parts := _parts(char)) is None:
        return None
    # The accent takes the place of the dot of an "i".
    above = parts[1] not in ("cedilla", "commaaccent", "ogonek", "bar")
    return "dotlessi" if parts[0] == "i" and above else parts[0]


def _accent(char: str, x: float, y: float, font: str, size: float) -> str:
    """The drawing of a letter's accent; ``x`` and ``y`` are where the letter begins."""
    letter, kind = _parts(char) or ("", "")
    width = _WIDTHS[font][letter]
    middle = width / 2
    tall = letter.isupper() or letter in "bdfhklt"
    low = (718 if tall else 523) + 60
    dot = 95 if font == BOLD else 75
    pen = 85 if font == BOLD else 60
    m = middle
    shapes: dict[str, list[list[tuple[float, float]]]] = {
        "acute": [[(m - 40, low), (m + 70, low + 130)]],
        "grave": [[(m + 40, low), (m - 70, low + 130)]],
        "circumflex": [[(m - 110, low), (m, low + 120), (m + 110, low)]],
        "caron": [[(m - 110, low + 120), (m, low), (m + 110, low + 120)]],
        "breve": [
            [(m - 110, low + 110), (m - 100, low - 20), (m + 100, low - 20), (m + 110, low + 110)]
        ],
        "tilde": [
            [(m - 120, low + 20), (m - 50, low + 150), (m + 50, low - 60), (m + 120, low + 90)]
        ],
        "macron": [[(m - 120, low + 60), (m + 120, low + 60)]],
        "dotaccent": [[(m, low + 60), (m, low + 60)]],
        "dieresis": [[(m - 85, low + 60)] * 2, [(m + 85, low + 60)] * 2],
        "hungarumlaut": [
            [(m - 100, low), (m - 30, low + 130)],
            [(m + 40, low), (m + 110, low + 130)],
        ],
        "ring": [
            [(m - 65, low + 65), (m - 65, low + 150), (m + 65, low + 150), (m + 65, low + 65)],
            [(m + 65, low + 65), (m + 65, low - 20), (m - 65, low - 20), (m - 65, low + 65)],
        ],
        "cedilla": [[(m + 20, -100), (m + 20, -130), (m - 40, -230)]],
        "commaaccent": [[(m + 20, -100), (m + 20, -130), (m - 40, -230)]],
        "ogonek": [[(width - 90, 0), (width - 220, -110), (width - 190, -230), (width - 40, -190)]],
        "bar": [[(width * 0.5, 600), (width * 1.02, 600)]]
        if letter == "d"
        else [[(0, 370), (width * 0.5, 370)]],
    }
    curved = kind in ("breve", "tilde", "ring", "ogonek")
    out = [f"q 1 J 1 j {(dot if 'dot' in kind or kind == 'dieresis' else pen) * size / 1000:.2f} w"]
    for points in shapes[kind]:
        at = [f"{x + px * size / 1000:.2f} {y + py * size / 1000:.2f}" for px, py in points]
        if curved:
            out.append(f"{at[0]} m {at[1]} {at[2]} {at[3]} c S")
        else:
            out.append(f"{at[0]} m " + " ".join(f"{p} l" for p in at[1:]) + " S")
    return " ".join(out) + " Q"


def _standard(char: str) -> int | None:
    try:
        return char.encode("cp1252")[0]
    except UnicodeEncodeError:
        return None


def clean(text: str) -> str:
    return unicodedata.normalize("NFC", text).replace("\t", " ").replace("\u202f", "\u00a0")


def unsupported(text: str) -> str:
    """The characters that cannot be printed (other alphabets, emoji), each one once."""
    return "".join(
        dict.fromkeys(
            c for c in clean(text) if c != "\n" and _standard(c) is None and _glyph(c) is None
        )
    )


def text_width(text: str, font: str, size: float) -> float:
    widths = _WIDTHS[font]
    total = 0
    for char in text:
        if char in _MORE:
            total += _MORE[char][font == BOLD]
        else:
            plain = _parts(char)
            total += widths.get(plain[0] if plain else char, 556)
    return total * size / 1000


def wrap(text: str, font: str, size: float, width: float) -> list[str]:
    """The lines of a text that is ``width`` wide; its own line breaks stay."""
    lines: list[str] = []
    for paragraph in clean(text).split("\n"):
        line = ""
        for word in paragraph.split(" "):
            joined = f"{line} {word}" if line else word
            if text_width(joined, font, size) <= width:
                line = joined
                continue
            if line:
                lines.append(line)
            # A word longer than the line (an address of a web page) is cut.
            while text_width(word, font, size) > width:
                cut = len(word)
                while text_width(word[:cut], font, size) > width:
                    cut -= 1
                lines.append(word[:cut])
                word = word[cut:]
            line = word
        lines.append(line)
    return lines


@dataclass(frozen=True)
class Line:
    x: float
    y: float  # from the top of the page
    text: str
    font: str = REGULAR
    size: float = 11


def build(lines: list[Line], rules: list[tuple[float, float, float]], language: str) -> bytes:
    """The file: the lines of text, and thin rules (x, y, width) such as the one to sign on."""
    text = "".join(clean(line.text) for line in lines)
    codes: dict[str, int] = {}
    for char in dict.fromkeys(text):
        code = _standard(char)
        if code is not None:
            codes[char] = code
    free = [c for c in range(255, 127, -1) if c not in codes.values()]
    differences = []
    for char in sorted(set(text) - set(codes)):
        name = _glyph(char)
        if name is None:
            codes[char] = ord("?")
            continue
        codes[char] = free.pop()
        differences.append((codes[char], name))

    out = []
    for line in lines:
        data = "".join(f"{codes[c]:02X}" for c in clean(line.text))
        out.append(
            f"BT /{line.font} {line.size:g} Tf {line.x:.2f} {HEIGHT - line.y:.2f} Td <{data}> Tj ET"
        )
        words = clean(line.text)
        for place, char in enumerate(words):
            if _standard(char) is None and _parts(char) is not None:
                start_x = line.x + text_width(words[:place], line.font, line.size)
                out.append(_accent(char, start_x, HEIGHT - line.y, line.font, line.size))
    out += [
        f"0.6 w {x:.2f} {HEIGHT - y:.2f} m {x + w:.2f} {HEIGHT - y:.2f} l S" for x, y, w in rules
    ]
    content = zlib.compress("\n".join(out).encode("ascii"))

    used = sorted((code, char) for char, code in codes.items() if char != "?" and code != 63)
    maps = []
    for start in range(0, len(used), 100):
        part = used[start : start + 100]
        maps.append(f"{len(part)} beginbfchar")
        maps += [f"<{code:02X}> <{char.encode('utf-16-be').hex().upper()}>" for code, char in part]
        maps.append("endbfchar")
    cmap = zlib.compress(
        (
            "/CIDInit /ProcSet findresource begin 12 dict begin begincmap\n"
            "/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
            "/CMapName /Adobe-Identity-UCS def /CMapType 2 def\n"
            "1 begincodespacerange <00> <FF> endcodespacerange\n"
            + "\n".join(maps)
            + "\nendcmap CMapName currentdict /CMap defineresource pop end end"
        ).encode("ascii")
    )
    named = " ".join(f"{code} /{name}" for code, name in sorted(differences))
    encoding = "<< /Type /Encoding /BaseEncoding /WinAnsiEncoding" + (
        f" /Differences [{named}] >>" if named else " >>"
    )

    def font(name: str) -> bytes:
        return (
            f"<< /Type /Font /Subtype /Type1 /BaseFont /{name} /Encoding 7 0 R /ToUnicode 8 0 R >>"
        ).encode("ascii")

    def stream(data: bytes) -> bytes:
        head = f"<< /Length {len(data)} /Filter /FlateDecode >>\nstream\n".encode("ascii")
        return head + data + b"\nendstream"

    objects = [
        f"<< /Type /Catalog /Pages 2 0 R /Lang ({language}) >>".encode("ascii"),
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {WIDTH} {HEIGHT}] /Contents 4 0 R"
            " /Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> >>"
        ).encode("ascii"),
        stream(content),
        font("Helvetica"),
        font("Helvetica-Bold"),
        encoding.encode("ascii"),
        stream(cmap),
    ]
    file = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    places = []
    for number, body in enumerate(objects, 1):
        places.append(len(file))
        file += f"{number} 0 obj\n".encode("ascii") + body + b"\nendobj\n"
    start = len(file)
    file += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii")
    for place in places:
        file += f"{place:010d} 00000 n \n".encode("ascii")
    file += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n"
    ).encode("ascii")
    return bytes(file)
