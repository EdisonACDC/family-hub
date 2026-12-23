"""The studio: drives a real page and turns what it shows into a video with its subtitles.

Each action (tap, write, choose, look) takes a picture of the page, then draws the frames between
one picture and the next: the pointer moves, a tap makes a ring, the picture comes closer to the
point that matters. The clock is the number of frames, so the subtitles are always in time, also
when nothing is drawn (``out=None``: the tests check every step that way).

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
    ) -> None:
        self.section = section
        self.shape = SHAPES[section["shape"]]
        self.page = page
        self.out = out
        self.fps = fps
        self.card = card
        self.frames = 0
        self.cues: list[Cue] = []
        self.poster: Image.Image | None = None
        self._begun: float | None = None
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

    def _look(self) -> None:
        """What the page shows now."""
        if self.out is None:
            return
        data = self.page.screenshot(type="png", animations="disabled", caret="hide")
        self._picture = Image.open(io.BytesIO(data)).convert("RGB")
        self._last = None

    def _change(self, seconds: float = 0.2) -> None:
        """From the picture before to the page as it is now, fading."""
        before = self._picture
        self._look()
        count = max(1, round(seconds * self.fps))
        after = self._picture
        if before is None or after is None or before.size != after.size:
            for _ in range(count):
                self._frame()
            return
        for i in range(1, count):
            self._picture = Image.blend(before, after, i / count)
            self._last = None
            self._frame()
        self._picture = after
        self._last = None
        self._frame()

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
        if self._window is not None:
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
            target.evaluate("e => e.scrollIntoView({block: 'center', inline: 'nearest'})")
            self.page.wait_for_timeout(80)
            self._change(0.35)
        self._window = target.evaluate(
            """e => { const w = e.closest('.dialog, .sheet, .menu, #filters.calendars-panel');
                if (!w) return null;
                const r = w.getBoundingClientRect(); return [r.x, r.width]; }"""
        )
        box = target.bounding_box()
        assert box is not None
        return box["x"], box["y"], box["width"], box["height"]

    # ----- what a scene does ----------------------------------------------------------------

    def step(self) -> None:
        """The next step begins: its subtitle appears, the whole page is shown again."""
        self._finish_step()
        if self._picture is None:
            self._look()
        self._begun = self.now
        width, height = self.shape.css
        if self._view.zoom > 1:
            self._move(0.45, View(width / 2, height / 2, 1.0))

    def _finish_step(self) -> None:
        if self._begun is None:
            return
        texts = self.section["steps"][len(self.cues)]
        needed = max(SHORTEST_STEP, max(len(texts[lang]) for lang in LANGS) / READING + 1.0)
        self.hold(max(0.6, needed - (self.now - self._begun)))
        self.cues.append(Cue(self._begun + 0.05, self.now - 0.1))
        self._begun = None

    def hold(self, seconds: float) -> None:
        for _ in range(round(seconds * self.fps)):
            self._frame()

    def tap(self, target: Locator, wait: float = 0.25) -> None:
        box = self._reach(target)
        self._move(0.6, self._closer(box), (box[0] + box[2] / 2, box[1] + box[3] / 2))
        self.hold(0.15)
        count = max(2, round(0.3 * self.fps))
        for i in range(1, count):
            self._frame(tap=i / count)
        target.click()
        self.page.wait_for_timeout(int(wait * 1000))
        self._change()
        self._uncut()
        self.hold(0.35)

    def write(self, target: Locator, text: str) -> None:
        self.tap(target, 0.05)
        parts = min(5, len(text))
        for i in range(1, parts + 1):
            target.fill(text[: round(len(text) * i / parts)])
            self._look()
            self.hold(0.16)
        self.hold(0.25)

    def choose(self, target: Locator, **option: str) -> None:
        """A list: chosen without opening the system's own list, which no picture can show."""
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

    def show(self, seconds: float = 0.25) -> None:
        """The page changed by itself: shows it as it is now."""
        self._change(seconds)

    def turn_to(self, page: Page) -> None:
        """Another page (the phone instead of the panel): same size, same film."""
        self.page = page
        width, height = self.shape.css
        self._view = View(width / 2, height / 2, 1.0)
        self._change(0.4)

    def finish(self) -> None:
        self._finish_step()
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

    def subtitles(self) -> dict[str, str]:
        return {
            lang: vtt(self.cues, [step[lang] for step in self.section["steps"]]) for lang in LANGS
        }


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
