"""Makes every video of the manual, with one command:

    python tools/tutorials/build.py                 # all of them, into build/tutorials/
    python tools/tutorials/build.py lists screen    # only these
    python tools/tutorials/build.py --lang de       # only a language
    python tools/tutorials/build.py --finish DIR    # index.json and page, then checks everything
    python tools/tutorials/build.py --measure       # after changing a scene: how long its steps
                                                    # need, written in manual.json

Needs: pip install -r tools/tutorials/requirements.txt, ffmpeg, and Edge or Chromium
(FH_E2E_CHANNEL=chromium after "playwright install chromium").

Written: <out>/<minor>/<lang>/<section>.mp4, .jpg and .vtt (each language has its own film),
<out>/index.json and index.html, the page that plays them (page.html). The texts are in manual.json
(the panel shows the same ones), the actions in scenes.py. Every person is invented.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from tools.tutorials.studio import (  # noqa: E402
    FPS,
    LANGS,
    SHAPES,
    Studio,
    cues,
    end_card,
    length,
    read_vtt,
)

MANUAL = Path(__file__).parent / "manual.json"

SITE = "https://edisonacdc.github.io/family-hub/tutorials/"
SHORTEST, LONGEST = 30.0, 90.0


def sections() -> list[dict[str, Any]]:
    data = json.loads(MANUAL.read_text("utf-8"))
    return list(data["sections"])


def minor() -> str:
    """ "0.13" of the version: the videos of a minor are replaced together."""
    manifest = ROOT / "custom_components" / "family_hub" / "manifest.json"
    return ".".join(json.loads(manifest.read_text("utf-8"))["version"].split(".")[:2])


def launch(playwright: Any, lang: str = "it") -> Any:
    """The browser in the film's language: a date field follows the browser, not the page."""
    from tools.tutorials.world import LOCALES

    channel = os.environ.get("FH_E2E_CHANNEL", "msedge")
    options = {} if channel == "chromium" else {"channel": channel}
    code = LOCALES[lang]
    system = code.replace("-", "_") + ".UTF-8"
    return playwright.chromium.launch(
        headless=True,
        args=[f"--lang={code}"],
        env={**os.environ, "LANGUAGE": code.replace("-", "_"), "LANG": system, "LC_ALL": system},
        **options,
    )


def perform(
    browser: Any,
    section: dict[str, Any],
    out: Path | None,
    fps: int = FPS,
    lang: str = "it",
    **options: Any,
) -> Studio:
    """Plays a section; with ``out``, films it there (video, poster and subtitles)."""
    from tools.tutorials.scenes import SCENES
    from tools.tutorials.world import strange, ui_words

    shape = SHAPES[section["shape"]]
    page = browser.new_page()
    card = end_card(page, shape) if out is not None else None
    name = section["id"]
    words = ui_words(browser, lang)
    video = out / f"{name}.mp4" if out else None
    film = Studio(
        section, page, video, fps, card, lang=lang, words=words, strange=strange(lang), **options
    )
    try:
        SCENES[name](film, browser)
        film.finish()
    finally:
        film.abandon()
        page.close()
    if out is not None:
        assert film.poster is not None
        film.poster.save(out / f"{name}.jpg", quality=82, optimize=True, progressive=True)
        (out / f"{name}.vtt").write_text(film.subtitles(), encoding="utf-8", newline="\n")
    return film


def _named(name: str) -> dict[str, Any]:
    return next(s for s in sections() if s["id"] == name)


def make(name: str, lang: str, out: str) -> tuple[str, float]:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        browser = launch(playwright, lang)
        try:
            film = perform(browser, _named(name), Path(out), lang=lang)
        finally:
            browser.close()
    return f"{lang}/{name}", film.now


def need(name: str, lang: str) -> tuple[str, list[tuple[float, float]]]:
    """How long each step of a section takes."""
    from playwright.sync_api import sync_playwright

    section = _named(name)
    for step in section["steps"]:
        step.update(lead=0.0, seconds=0.0)
    with sync_playwright() as playwright:
        browser = launch(playwright, lang)
        try:
            needs = perform(browser, section, None, lang=lang, measure=True).needs
        finally:
            browser.close()
    return name, needs


def measure(names: list[str], jobs: int) -> None:
    longest: dict[str, list[tuple[float, float]]] = {}
    with concurrent.futures.ProcessPoolExecutor(jobs) as pool:
        work = [pool.submit(need, name, lang) for name in names for lang in LANGS]
        for done in concurrent.futures.as_completed(work):
            name, found = done.result()
            kept = longest.get(name, found)
            longest[name] = [
                (max(a, c), max(b, d)) for (a, b), (c, d) in zip(kept, found, strict=True)
            ]
    data = json.loads(MANUAL.read_text("utf-8"))
    for section in data["sections"]:
        for step, (lead, seconds) in zip(
            section["steps"], longest.get(section["id"], []), strict=False
        ):
            step.update(lead=math.ceil(lead * 10) / 10, seconds=math.ceil(seconds * 10) / 10)
        if section["id"] in longest:
            print(f"{section['id']}: {length(section):.1f} s", flush=True)
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    MANUAL.write_text(text, encoding="utf-8", newline="\n")


def probe(video: Path) -> dict[str, Any]:
    # fmt: off
    done = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt",
         "-of", "json", str(video)],
        check=True, capture_output=True, text=True,
    )
    # fmt: on
    return dict(json.loads(done.stdout))


def index(out: Path, version: str) -> dict[str, Any]:
    """index.json: section -> its title and, for each language, the film and its files."""
    result: dict[str, Any] = {}
    for section in sections():
        name, films = section["id"], {}
        for lang in LANGS:
            video = out / version / lang / f"{name}.mp4"
            if video.exists():
                films[lang] = {
                    "duration": round(float(probe(video)["format"]["duration"]), 1),
                    "video": f"{version}/{lang}/{name}.mp4",
                    "poster": f"{version}/{lang}/{name}.jpg",
                    "subtitles": f"{version}/{lang}/{name}.vtt",
                }
        if films:
            size = list(SHAPES[section["shape"]].size)
            result[name] = {"title": section["title"], "size": size, "films": films}
    return result


def finish(out: Path, version: str) -> None:
    """index.json and the page that plays the films."""
    listed = {"version": version, "languages": list(LANGS), "sections": index(out, version)}
    text = json.dumps(listed, ensure_ascii=False, indent=2) + "\n"
    (out / "index.json").write_text(text, encoding="utf-8", newline="\n")
    shutil.copyfile(Path(__file__).parent / "page.html", out / "index.html")


def check(out: Path, version: str) -> list[str]:
    """What is wrong with what was made: nothing, when every section is whole."""
    wrong: list[str] = []
    listed = json.loads((out / "index.json").read_text("utf-8"))["sections"]
    for section in sections():
        shape, wanted = SHAPES[section["shape"]], length(section)
        if not SHORTEST <= wanted <= LONGEST:
            wrong.append(f"{section['id']}: {wanted:.1f} s")
        for lang in LANGS:
            name = f"{lang}/{section['id']}"
            files = [out / version / f"{name}.{kind}" for kind in ("mp4", "jpg", "vtt")]
            missing = [f.name for f in files if not f.is_file() or not f.stat().st_size]
            if missing or lang not in listed.get(section["id"], {}).get("films", {}):
                wrong.append(f"{name}: missing {missing or 'in index.json'}")
                continue
            info = probe(files[0])
            streams = info["streams"]
            video = streams[0]
            if (
                len(streams) != 1
                or video["codec_name"] != "h264"
                or video["r_frame_rate"] != "30/1"
            ):
                wrong.append(f"{name}: not one H.264 stream at 30 fps with no sound")
            if (video["width"], video["height"]) != shape.size:
                wrong.append(f"{name}: {video['width']}x{video['height']}")
            # The app shows the subtitles at the times of manual.json: the film must follow them.
            if abs(float(info["format"]["duration"]) - wanted) > 0.2:
                wrong.append(f"{name}: {info['format']['duration']} s instead of {wanted:.1f}")
            shown = [
                (round(a, 1), round(b, 1)) for a, b, _ in read_vtt(files[2].read_text("utf-8"))
            ]
            if shown != [(round(c.start, 1), round(c.end, 1)) for c in cues(section)]:
                wrong.append(f"{name}.vtt: not the times of manual.json")
    return wrong


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0] if __doc__ else "")
    parser.add_argument("only", nargs="*", help="sections to make (default: all)")
    parser.add_argument("--lang", choices=LANGS, help="only this language (default: all)")
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "tutorials")
    parser.add_argument("--jobs", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2)))
    parser.add_argument("--finish", type=Path, metavar="DIR", help="index and check a folder")
    parser.add_argument("--measure", action="store_true", help="write the times in manual.json")
    args = parser.parse_args()
    version = minor()
    if args.finish:
        finish(args.finish, version)
        wrong = check(args.finish, version)
        print("\n".join(wrong) or "All videos, posters and subtitles are fine.")
        return 1 if wrong else 0
    names = [s["id"] for s in sections()]
    unknown = set(args.only) - set(names)
    if unknown:
        parser.error(f"unknown section: {', '.join(sorted(unknown))}")
    if args.measure:
        measure(args.only or names, args.jobs)
        return 0
    langs = [args.lang] if args.lang else list(LANGS)
    for lang in langs:
        (args.out / version / lang).mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ProcessPoolExecutor(args.jobs) as pool:
        work = [
            pool.submit(make, name, lang, str(args.out / version / lang))
            for name in args.only or names
            for lang in langs
        ]
        for done in concurrent.futures.as_completed(work):
            name, seconds = done.result()
            print(f"{name}: {seconds:.1f} s", flush=True)
    finish(args.out, version)
    if args.only or args.lang:
        return 0
    wrong = check(args.out, version)
    print("\n".join(wrong) or f"Done: {args.out}")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
