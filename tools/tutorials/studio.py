"""The studio: drives a real page and turns what it shows into a video with its subtitles.

Each action (tap, write, choose, look) takes a picture of the page, then draws the frames up to
the next one: the pointer moves, a tap makes a ring, the picture comes closer to the point that
matters. One picture follows another with a clean cut, never mixed with it.

When each subtitle is shown is written in manual.json ("lead": the pause before it, "seconds": how
long it stays), the same in every language, so the app knows it too. A scene that needs longer than
that stops the build. The clock is the number of frames, also when nothing is drawn (``out=None``).

Halfway through each subtitle the studio looks at the page as a person would: what the step is
about, and a button that its text names, must be in the picture (``_witness``).

The page is drawn above a dark band: the subtitles lie there and cover no button.
"""

from __future__ import annotations

import io
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw
from playwright.sync_api import Locator, Page, expect

LANGS = ("it", "de", "en")
FPS = 30
END_SECONDS = 2.0
READING = 15.0  # characters a second
SHORTEST_STEP = 3.5
LEAD = 0.5  # the pause before a subtitle, when nothing is shown in it
SPARE = 0.6  # what is left at the end of a step, for a page that is a little different
ACCENT = (37, 99, 235)
BAND = (15, 23, 42)


@dataclass(frozen=True)
class Shape:
    """css: the page's size; dpr: its sharpness; size: the video's; scale: css pixel -> video."""

    css: tuple[int, int]
    dpr: float
    size: tuple[int, int]
    scale: float

    @property
    def picture(self) -> tuple[int, int]:
        return self.size[0], round(self.css[1] * self.scale)


SHAPES = {
    "panel": Shape((1280, 624), 2, (1280, 720), 1.0),
    "phone": Shape((400, 620), 2.7, (720, 1280), 1.8),
}


@dataclass(frozen=True)
class View:
    x: float
    y: float
    zoom: float


@dataclass(frozen=True)
class Cue:
    start: float
    end: float


class OutOfTime(AssertionError):
    """A scene needs longer than manual.json gives it."""


class NotShown(AssertionError):
    """Halfway through a subtitle, what it speaks of is not in the picture."""


def reading(step: dict[str, Any]) -> float:
    """How long a step's subtitle needs to be read, in the language with the longest one."""
    return max(SHORTEST_STEP, max(len(step[lang]) for lang in LANGS) / READING + 1.0)


def cues(section: dict[str, Any]) -> list[Cue]:
    """When each subtitle is shown: the app computes the same (manual.js)."""
    result, now = [], 0.0
    for step in section["steps"]:
        now += step["lead"]
        result.append(Cue(now, now + step["seconds"]))
        now += step["seconds"]
    return result


def length(section: dict[str, Any]) -> float:
    return cues(section)[-1].end + END_SECONDS


DATES = {"it": "day/month/year", "de": "day.month.year", "en": "day/month/year"}
QUOTED = {"it": r"«([^»]+)»", "de": r"„([^“]+)“", "en": r"“([^”]+)”"}
NUMBERED = {"it": r"passo (\d)", "de": r"schritt (\d)", "en": r"step (\d)"}


def named(text: str, lang: str) -> list[str]:
    """The buttons and fields a step names. What is in brackets is about another screen."""
    return re.findall(QUOTED[lang], re.sub(r"\([^)]*\)", "", text))


# What a person sees: which of the words are written in the part of the page that is filmed, not
# covered by a window; and the number of the guide's step.
SEEN = """([words, view]) => {
  const shown = (x, y, e) => {
    if (x < view[0] || x > view[2] || y < view[1] || y > view[3]) return false;
    const top = document.elementFromPoint(x, y);
    return !!top && (top === e || e.contains(top) || top.contains(e)); };
  const texts = [];
  const add = (text, box, e) => {
    if (text && box.width > 1 && box.height > 1 &&
        shown(box.x + box.width / 2, box.y + box.height / 2, e)) texts.push(text.toLowerCase()); };
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const node = walk.currentNode, text = node.data.trim(), e = node.parentElement;
    if (!text || !e || e.closest('option, script, style')) continue;
    if (!e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    const range = document.createRange(); range.selectNodeContents(node);
    for (const box of range.getClientRects()) add(text, box, e);
  }
  for (const e of document.querySelectorAll('select'))
    if (e.selectedOptions[0]) add(e.selectedOptions[0].text, e.getBoundingClientRect(), e);
  const guide = document.getElementById('wizard-progress');
  const steps = guide && guide.checkVisibility();
  const number = steps ? (guide.textContent.match(/\\d/) || [''])[0] : '';
  return [words.filter(w => texts.some(t => t.includes(w.toLowerCase()))), number]; }"""

# All the text of the page, and what is written in its fields.
READ = """() => [document.body.innerText, ...[...document.querySelectorAll('input')]
  .filter(e => e.checkVisibility()).map(e => e.value)].join('\\n')"""

COVERED = """e => { const r = e.getBoundingClientRect();
  const f = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
  return !f || !(f === e || e.contains(f) || f.contains(e)); }"""


def ease(t: float) -> float:
    return t * t * (3 - 2 * t)


def stamp(seconds: float) -> str:
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}.{ms % 1000:03}"


def vtt(cues: list[Cue], texts: list[str]) -> str:
    lines = ["WEBVTT", ""]
    for number, (cue, text) in enumerate(zip(cues, texts, strict=True), 1):
        lines += [str(number), f"{stamp(cue.start)} --> {stamp(cue.end)}", text, ""]
    return "\n".join(lines)


class Studio:
    def __init__(
        self,
        section: dict[str, Any],
        page: Page,
        out: Path | None = None,
        fps: int = FPS,
        card: Image.Image | None = None,
        lang: str = "it",
        words: dict[str, list[str]] | None = None,
        measure: bool = False,
        looked: Path | None = None,
        strange: list[str] | None = None,
    ) -> None:
        self.lang = lang
        self.words = words or {}
        self.measure = measure  # writes down how long each step needs, instead of stopping
        self.looked = looked  # where the picture of the middle of each step is kept
        self.strange = strange or []  # words of another language, that must not be read
        self.needs: list[tuple[float, float]] = []
        self.section = section
        self.shape = SHAPES[section["shape"]]
        self.page = page
        self.out = out
        self.fps = fps
        self.card = card
        self.frames = 0
        self.cues: list[Cue] = []
        self.poster: Image.Image | None = None
        self._slot = 0.0  # when the time of the step at hand (its pause too) began
        self._on = False  # whether a subtitle is on screen
        self._middle = -1  # the frame in the middle of it
        self._half: float | None = None  # when measuring: how long until ``middle`` is asked for
        self._shown = 0.0  # when measuring: how long until the picture reaches the subject
        self._subject: tuple[Locator, ...] = ()
        self._seen: set[str] = set()
        self._numbers: set[str] = set()
        width, height = self.shape.css
        self._view = View(width / 2, height / 2, 1.0)
        self._pointer = (width * 0.62, height * 0.7)
        self._window: tuple[float, float] | None = None  # the open window: its left and width
        self._picture: Image.Image | None = None
        self._last: tuple[Any, bytes] | None = None
        self._ffmpeg: subprocess.Popen[bytes] | None = None
        self._arrow = self._draw_arrow()

    # ----- the clock and the film -----------------------------------------------------------

    @property
    def now(self) -> float:
        return self.frames / self.fps

    def _open(self) -> None:
        assert self.out is not None
        width, height = self.shape.size
        # fmt: off
        command = [
            "ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{width}x{height}", "-r", str(self.fps), "-i", "-", "-an",
            "-c:v", "libx264", "-preset", "medium", "-tune", "animation", "-crf", "23",
            "-pix_fmt", "yuv420p", "-threads", "2", "-map_metadata", "-1",
            "-movflags", "+faststart", str(self.out),
        ]
        # fmt: on
        self._ffmpeg = subprocess.Popen(command, stdin=subprocess.PIPE)

    def _write(self, image: Image.Image) -> bytes:
        if self._ffmpeg is None:
            self._open()
            self.poster = image.copy()
        data = image.tobytes()
        assert self._ffmpeg is not None and self._ffmpeg.stdin is not None
        self._ffmpeg.stdin.write(data)
        return data

    def _frame(self, tap: float = 0.0, ring: Any = None, ring_on: float = 0.0) -> None:
        self.frames += 1
        if self._on and self.frames == self._middle:
            self._witness()
        if self.out is None:
            return
        key = (
            id(self._picture),
            self._view,
            self._pointer,
            tap,
            ring if ring_on else None,
            ring_on,
        )
        if self._last is not None and self._last[0] == key and self._ffmpeg is not None:
            assert self._ffmpeg.stdin is not None
            self._ffmpeg.stdin.write(self._last[1])
            return
        self._last = (key, self._write(self._compose(tap, ring, ring_on)))

    def _compose(self, tap: float, ring: Any, ring_on: float) -> Image.Image:
        assert self._picture is not None
        shape, view = self.shape, self._view
        width, height = shape.css
        half_w, half_h = width / view.zoom / 2, height / view.zoom / 2
        box = tuple(
            v * shape.dpr
            for v in (view.x - half_w, view.y - half_h, view.x + half_w, view.y + half_h)
        )
        limit = self._picture.size
        box = (max(0, box[0]), max(0, box[1]), min(limit[0], box[2]), min(limit[1], box[3]))
        picture = self._picture.resize(shape.picture, Image.Resampling.BICUBIC, box=box)
        frame = Image.new("RGB", shape.size, BAND)
        frame.paste(picture, (0, 0))
        pen = ImageDraw.Draw(frame, "RGBA")
        k = shape.scale * view.zoom

        def spot(x: float, y: float) -> tuple[float, float]:
            return (x - view.x + half_w) * k, (y - view.y + half_h) * k

        if ring is not None and ring_on > 0:
            x0, y0 = spot(ring[0] - 5, ring[1] - 5)
            x1, y1 = spot(ring[0] + ring[2] + 5, ring[1] + ring[3] + 5)
            pen.rounded_rectangle((x0, y0, x1, y1), 12 * k, outline=(*ACCENT, int(255 * ring_on)),
                                  width=max(3, round(3 * k)))  # fmt: skip
        x, y = spot(*self._pointer)
        if tap > 0:
            size = (10 + 26 * tap) * shape.scale
            pen.ellipse(
                (x - size, y - size, x + size, y + size),
                fill=(*ACCENT, int(95 * (1 - tap))),
                outline=(*ACCENT, int(255 * (1 - tap))),
                width=round(3 * shape.scale),
            )
        self._draw_pointer(frame, pen, x, y)
        # Which step this is: a small mark for each one, at the top of the band.
        steps, top = len(self.section["steps"]), shape.picture[1]
        gap, part = 6, (shape.size[0] - 6 * (steps + 1)) / steps
        for index in range(steps):
            left = gap + index * (part + gap)
            colour = ACCENT if index <= len(self.cues) else (51, 65, 85)
            pen.rectangle((left, top + 5, left + part, top + 8), fill=colour)
        return frame

    @staticmethod
    def _draw_arrow() -> Image.Image:
        big = Image.new("RGBA", (128, 176), (0, 0, 0, 0))
        points = [(8, 8), (8, 132), (40, 104), (62, 156), (86, 146), (64, 96), (106, 96)]
        ImageDraw.Draw(big).polygon(
            points, fill=(255, 255, 255, 255), outline=(15, 23, 42), width=9
        )
        return big.resize((32, 44), Image.Resampling.LANCZOS)

    def _draw_pointer(
        self, frame: Image.Image, pen: ImageDraw.ImageDraw, x: float, y: float
    ) -> None:
        if self.section["shape"] == "panel":
            frame.paste(self._arrow, (round(x) - 2, round(y) - 2), self._arrow)
            return
        pen.ellipse((x - 24, y - 24, x + 24, y + 24), fill=(*ACCENT, 90),
                    outline=(255, 255, 255, 230), width=4)  # fmt: skip

    def _photo(self) -> Image.Image:
        data = self.page.screenshot(type="png", animations="disabled", caret="hide")
        return Image.open(io.BytesIO(data)).convert("RGB")

    def _look(self) -> None:
        """What the page shows now."""
        if self.out is None:
            return
        self._picture = self._photo()
        self._last = None

    def _change(self, seconds: float = 0.2) -> None:
        """The page as it is now: a clean cut from the picture before."""
        self._look()
        self._sample()
        self.hold(seconds)

    def _move(self, seconds: float, view: View, pointer: tuple[float, float] | None = None) -> None:
        count = max(1, round(seconds * self.fps))
        from_view, from_pointer = self._view, self._pointer
        to = pointer or from_pointer
        for i in range(1, count + 1):
            t = ease(i / count)

            def mix(a: float, b: float, t: float = t) -> float:
                return a + (b - a) * t

            self._view = View(mix(from_view.x, view.x), mix(from_view.y, view.y),
                              mix(from_view.zoom, view.zoom))  # fmt: skip
            self._pointer = (mix(from_pointer[0], to[0]), mix(from_pointer[1], to[1]))
            self._frame()

    def _closer(self, box: tuple[float, float, float, float]) -> View:
        """A view near the box: closer, but the box and the window it is in are never cut at the
        sides."""
        width, height = self.shape.css
        most = 1.4 if self.section["shape"] == "panel" else 1.18
        zoom = max(1.0, min(most, 0.85 * width / max(box[2], 1), 0.85 * height / max(box[3], 1)))
        middle = box[0] + box[2] / 2
        if self._window is None and self.section["shape"] == "phone":
            zoom = 1.0  # a phone's page fills the picture already
        elif self._window is not None:
            left, wide = self._window
            zoom = max(1.0, min(zoom, width / (wide + 24)))
            middle = left + wide / 2
        half_w, half_h = width / zoom / 2, height / zoom / 2
        x = min(max(middle, half_w), width - half_w)
        y = min(max(box[1] + box[3] / 2, half_h), height - half_h)
        return View(x, y, zoom)

    def _uncut(self) -> None:
        """A window that a tap opened, and that the picture cuts at a side: goes to its middle."""
        window = self.page.evaluate(
            """() => { const all = [...document.querySelectorAll(
                  '.overlay:not([hidden]) :is(.dialog, .sheet), .menu, .timepick')]
                .map(e => e.getBoundingClientRect()).filter(r => r.width && r.height);
              const r = all.pop(); return r ? [r.x, r.width] : null; }"""
        )
        if window is None:
            return
        width, height = self.shape.css
        half = width / self._view.zoom / 2
        if self._view.x - half <= window[0] and window[0] + window[1] <= self._view.x + half:
            return
        zoom = max(1.0, min(self._view.zoom, width / (window[1] + 24)))
        half_w, half_h = width / zoom / 2, height / zoom / 2
        x = min(max(window[0] + window[1] / 2, half_w), width - half_w)
        y = min(max(self._view.y, half_h), height - half_h)
        self._move(0.35, View(x, y, zoom))

    def _reach(self, target: Locator) -> tuple[float, float, float, float]:
        """The target, on screen (scrolled to the middle when it is hidden or half covered)."""
        expect(target).to_be_visible(timeout=8000)
        there = target.evaluate(
            """e => { const r = e.getBoundingClientRect();
                const at = (x, y) => { const f = document.elementFromPoint(x, y);
                  return !!f && (f === e || e.contains(f) || f.contains(e)); };
                const x = r.x + r.width / 2;
                return r.top >= 0 && r.bottom <= innerHeight && at(x, r.top + 3)
                  && at(x, r.bottom - 3); }"""
        )
        if not there:
            self._scroll(target)
        self._window = target.evaluate(
            """e => { const w = e.closest('.dialog, .sheet, .menu, #filters.calendars-panel');
                if (!w) return null;
                const r = w.getBoundingClientRect(); return [r.x, r.width]; }"""
        )
        box = target.bounding_box()
        assert box is not None
        if self._on and not self._shown and any(target is one for one in self._subject):
            self.arrived()
        return box["x"], box["y"], box["width"], box["height"]

    def _scroll(self, target: Locator, seconds: float = 0.35) -> None:
        """Scrolls as a finger does, so that no picture shows two places at once."""
        moved = target.evaluate(
            """e => { const all = [];
                for (let p = e; p; p = p.parentElement) all.push([p, p.scrollTop]);
                e.scrollIntoView({block: 'center', inline: 'nearest'});
                window.__film = all.map(([p, from]) => [p, from, p.scrollTop])
                  .filter(([, from, to]) => from !== to);
                return window.__film.length; }"""
        )
        count = max(1, round(seconds * self.fps))
        if not moved or self.out is None:
            self.hold(seconds)
            return
        for i in range(1, count + 1):
            self.page.evaluate(
                """t => window.__film.forEach(([p, from, to]) => {
                    p.scrollTop = from + (to - from) * t; })""",
                ease(i / count),
            )
            self._look()
            self._frame()
        self._sample()

    # ----- what the picture shows ---------------------------------------------------------------

    def _box(self) -> tuple[float, float, float, float]:
        """The part of the page in the picture."""
        width, height = self.shape.css
        half_w, half_h = width / self._view.zoom / 2, height / self._view.zoom / 2
        view = self._view
        return view.x - half_w, view.y - half_h, view.x + half_w, view.y + half_h

    def _step(self) -> dict[str, Any]:
        step: dict[str, Any] = self.section["steps"][len(self.cues)]
        return step

    def _sample(self) -> tuple[list[str], str]:
        """Which of the words the step names can be read now, and the guide's step."""
        if not self._on:
            return [], ""
        words = named(self._step()[self.lang], self.lang)
        found, number = self.page.evaluate(SEEN, [words, list(self._box())])
        self._seen.update(found)
        self._numbers.add(number)
        return found, number

    def _shows(self, target: Locator) -> bool:
        """Whether most of it is in the picture, with nothing over it."""
        for one in target.all():
            box = one.bounding_box() if one.is_visible() else None
            if box is None:
                continue
            x0, y0, x1, y1 = self._box()
            wide = min(x1, box["x"] + box["width"]) - max(x0, box["x"])
            high = min(y1, box["y"] + box["height"]) - max(y0, box["y"])
            size = box["width"] * box["height"]
            if wide > 0 and high > 0 and wide * high >= 0.6 * size and not one.evaluate(COVERED):
                return True
        return False

    def dates(self) -> list[str]:
        """How the browser writes each date field: "day/month/year"."""
        if not self.page.locator("input[type=date]:visible").count():
            return []
        # Never detached while filming: the browser would forget that it is "without internet".
        session = self.page.context.new_cdp_session(self.page)
        root = session.send("DOM.getDocument", {"depth": -1, "pierce": True})["root"]
        found: list[str] = []

        def read(node: dict[str, Any], parts: list[str] | None) -> None:
            given = node.get("attributes", [])
            attributes = dict(zip(given[::2], given[1::2], strict=True))
            if node["nodeName"] == "INPUT" and attributes.get("type") == "date":
                parts = []
            field = re.match(
                r"-webkit-datetime-edit-(day|month|year)-", attributes.get("pseudo", "")
            )
            if parts is not None and field:
                parts.append(field[1])
            elif parts is not None and attributes.get("pseudo") == "-webkit-datetime-edit-text":
                parts.append(node["children"][0]["nodeValue"].strip())
            else:
                for child in [*node.get("shadowRoots", []), *node.get("children", [])]:
                    read(child, parts)
                if "contentDocument" in node:
                    read(node["contentDocument"], None)
            if parts and node["nodeName"] == "INPUT":
                found.append("".join(parts))

        read(root, None)
        return found

    def _witness(self) -> None:
        """Halfway through a subtitle: what it speaks of is in the picture, or the film is wrong."""
        step = self._step()
        name = f"{self.section['id']}, step {len(self.cues) + 1} ({self.lang})"
        if self.looked is not None:
            picture = self._photo()
            keep, self._picture = self._picture, picture
            file = self.looked / f"{self.section['id']}-{len(self.cues) + 1}-{self.lang}.jpg"
            self._compose(0, None, 0).save(file, quality=80)
            self._picture = keep
        found, number = self._sample()
        if self.measure:
            return
        if not any(self._shows(target) for target in self._subject):
            raise NotShown(f"{name}: what the step is about is not in the picture")
        words = named(step[self.lang], self.lang)
        if words and not found:
            raise NotShown(f"{name}: none of {words} is in the picture")
        for order in self.dates():
            if order != DATES[self.lang]:
                raise NotShown(f"{name}: a date is written {order}")
        shown = self.page.evaluate(READ)
        for word in self.strange:
            if re.search(rf"\b{re.escape(word)}\b(?!\.)", shown):
                raise NotShown(f"{name}: {word!r} is not in this language")
        first = re.match(NUMBERED[self.lang], step[self.lang], re.IGNORECASE)
        if first and number and number != first[1]:
            raise NotShown(f"{name}: the guide is at step {number}")

    # ----- what a scene does ----------------------------------------------------------------

    def between(self) -> None:
        """The subtitle goes away: what follows, until ``step``, is seen without one."""
        if not self._on:
            return
        step, name = self._step(), f"{self.section['id']}, step {len(self.cues) + 1} ({self.lang})"
        used = self.now - self._slot - step["lead"]
        if self.measure:
            # What waits for the middle has to fit in the second half.
            after = used - self._half if self._half is not None else 0.0
            step["seconds"] = max(used + SPARE, 2 * (after + SPARE), 2 * self._shown, reading(step))
            self.needs[-1] = (step["lead"], step["seconds"])
        elif used > step["seconds"] + 1e-6:
            raise OutOfTime(f"{name}: {used:.1f} s of {step['seconds']} (build.py --measure)")
        self._until(self._slot + step["lead"] + step["seconds"])
        if not self.measure:
            missing = set(named(step[self.lang], self.lang)) - self._seen
            if missing:
                raise NotShown(f"{name}: {sorted(missing)} never in the picture")
            wanted = re.findall(NUMBERED[self.lang], step[self.lang], re.IGNORECASE)
            seen = {n for n in self._numbers if n}
            if seen and not set(wanted) <= seen:
                raise NotShown(f"{name}: the guide's step {wanted} is never in the picture")
        start = self._slot + step["lead"]
        self.cues.append(Cue(start, self.now))
        self._slot, self._on = self.now, False

    def step(self, *subject: Locator) -> None:
        """The next step begins: its subtitle appears. ``subject``: what it is about; one of them
        is in the picture halfway through."""
        self.between()
        if self._picture is None:
            self._look()
        step = self._step()
        used = self.now - self._slot
        if self.measure:
            step["lead"] = max(LEAD, used)
            self.needs.append((step["lead"], 0.0))
        elif used > step["lead"] + 1e-6:
            name = f"{self.section['id']}, before step {len(self.cues) + 1} ({self.lang})"
            raise OutOfTime(f"{name}: {used:.1f} s of {step['lead']} (build.py --measure)")
        left = self._slot + step["lead"] - self.now
        if self._view.zoom > 1 and left >= 0.4:
            width, height = self.shape.css
            self._move(0.4, View(width / 2, height / 2, 1.0))
        self._until(self._slot + step["lead"])
        self._subject, self._seen, self._numbers = subject, set(), set()
        self._middle = self.frames + max(1, round(step["seconds"] * self.fps / 2))
        self._half, self._shown = None, 0.0
        self._on = True
        self._sample()

    def arrived(self) -> None:
        """What the step is about is here only now: its middle must not come before."""
        self._shown = self.now - self._slot - self._step()["lead"] + 0.8

    def middle(self) -> None:
        """Waits until the middle of the subtitle is past: what comes next may close the window."""
        if self.measure:
            self._half = self.now - self._slot - self._step()["lead"]
            return
        while self.frames <= self._middle:
            self._frame()

    def cut(self) -> None:
        """The page was changed off the film (between two subtitles, or by itself): shows it."""
        width, height = self.shape.css
        self._view = View(width / 2, height / 2, 1.0)
        self._look()
        self._sample()

    def _until(self, moment: float) -> None:
        while self.now < moment - 0.5 / self.fps:
            self._frame()

    def ui(self, text: str) -> re.Pattern[str]:
        """The Italian text of a button, in the language being filmed."""
        found = [*self.words.get(text, []), *([text] if self.lang == "it" else [])]
        assert found, f"no {self.lang} text for {text!r}"
        return re.compile(r"^\s*(?:" + "|".join(re.escape(t) for t in found) + r")\s*$")

    def hold(self, seconds: float) -> None:
        for _ in range(round(seconds * self.fps)):
            self._frame()

    def tap(self, target: Locator, wait: float = 0.25, quick: bool = False) -> None:
        """quick: the same button again, or one beside it."""
        box = self._reach(target)
        self._move(
            0.15 if quick else 0.6, self._closer(box), (box[0] + box[2] / 2, box[1] + box[3] / 2)
        )
        self.hold(0 if quick else 0.15)
        count = max(2, round((0.2 if quick else 0.3) * self.fps))
        for i in range(1, count):
            self._frame(tap=i / count)
        target.click()
        self.page.wait_for_timeout(int(wait * 1000))
        self._change()
        self._uncut()
        self.hold(0.15 if quick else 0.35)

    def write(self, target: Locator, text: str) -> None:
        self.tap(target, 0.05)
        parts = min(5, len(text))
        for i in range(1, parts + 1):
            target.fill(text[: round(len(text) * i / parts)])
            self._look()
            self.hold(0.12)
        self.hold(0.25)

    def choose(self, target: Locator, text: str | None = None, **option: str) -> None:
        """A list: chosen without opening the system's own list, which no picture can show.
        ``text``: the option's Italian words."""
        if text is not None:
            words = self.ui(text)
            option = {"label": next(t for t in target.locator("option").all_inner_texts()
                                    if words.match(t))}  # fmt: skip
        box = self._reach(target)
        self._move(0.6, self._closer(box), (box[0] + box[2] / 2, box[1] + box[3] / 2))
        count = max(2, round(0.3 * self.fps))
        for i in range(1, count):
            self._frame(tap=i / count)
        target.select_option(**option)  # type: ignore[arg-type]
        self.page.wait_for_timeout(200)
        self._change()
        self.hold(0.5)

    def colour(self, target: Locator, value: str) -> None:
        box = self._reach(target)
        self._move(0.6, self._closer(box), (box[0] + box[2] / 2, box[1] + box[3] / 2))
        count = max(2, round(0.3 * self.fps))
        for i in range(1, count):
            self._frame(tap=i / count)
        target.fill(value)
        self.page.wait_for_timeout(120)
        self._change()
        self.hold(0.5)

    def look(self, target: Locator, seconds: float = 1.4) -> None:
        """Shows where something is, with a ring around it."""
        box = self._reach(target)
        self._move(0.6, self._closer(box), (box[0] + box[2] / 2, box[1] + box[3] / 2))
        rise = max(1, round(0.2 * self.fps))
        for i in range(round(seconds * self.fps)):
            self._frame(ring=box, ring_on=min(1.0, (i + 1) / rise))

    def turn_to(self, page: Page) -> None:
        """Another page (the phone instead of the panel): same size, same film."""
        assert not self._on, "another device appears between two subtitles, never during one"
        self.page = page
        self.cut()

    def finish(self) -> None:
        self.between()
        steps = len(self.section["steps"])
        assert len(self.cues) == steps, f"{self.section['id']}: {len(self.cues)} of {steps} steps"
        count = round(END_SECONDS * self.fps)
        self.frames += count
        if self.out is None:
            return
        assert self.card is not None and self._ffmpeg is not None and self._ffmpeg.stdin is not None
        for _ in range(count):
            self._write(self.card)
        self._ffmpeg.stdin.close()
        if self._ffmpeg.wait() != 0:
            raise RuntimeError(f"ffmpeg failed for {self.section['id']}")

    def abandon(self) -> None:
        if self._ffmpeg is not None and self._ffmpeg.poll() is None:
            self._ffmpeg.kill()

    def subtitles(self) -> str:
        return vtt(self.cues, [step[self.lang] for step in self.section["steps"]])


CARD = """<!doctype html><meta charset="utf-8"><style>
body{margin:0;height:100vh;display:grid;place-content:center;text-align:center;gap:18px;
background:#0f172a;color:#fff;font-family:"Segoe UI","Noto Sans",system-ui,sans-serif}
b{font-size:52px}span{font-size:26px;color:#cbd5e1}</style>
<b>Family Hub</b><span>github.com/EdisonACDC/family-hub</span>
<span>☕ ko-fi.com/edisonacdc</span>"""


def end_card(page: Page, shape: Shape) -> Image.Image:
    page.set_viewport_size({"width": shape.size[0], "height": shape.size[1]})
    page.set_content(CARD)
    data = page.screenshot(type="png")
    return Image.open(io.BytesIO(data)).convert("RGB").resize(shape.size)


TIME = re.compile(r"^(\d\d):(\d\d):(\d\d)\.(\d{3}) --> (\d\d):(\d\d):(\d\d)\.(\d{3})$")


def read_vtt(text: str) -> list[tuple[float, float, str]]:
    """The cues of a WebVTT file. ValueError when it is not a valid one."""
    blocks = text.replace("\r\n", "\n").strip().split("\n\n")
    if blocks[0].strip() != "WEBVTT":
        raise ValueError("no WEBVTT header")
    cues: list[tuple[float, float, str]] = []
    for block in blocks[1:]:
        lines = block.split("\n")
        found = TIME.match(lines[1]) if len(lines) >= 3 else None
        if found is None or not "".join(lines[2:]).strip():
            raise ValueError(f"bad cue: {block!r}")
        n = [int(v) for v in found.groups()]
        start = n[0] * 3600 + n[1] * 60 + n[2] + n[3] / 1000
        end = n[4] * 3600 + n[5] * 60 + n[6] + n[7] / 1000
        if end <= start or (cues and start < cues[-1][1]):
            raise ValueError(f"cue out of order: {block!r}")
        cues.append((start, end, "\n".join(lines[2:])))
    if not cues:
        raise ValueError("no cues")
    return cues
