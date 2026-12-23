"""Makes every video of the manual, with one command:

    python tools/tutorials/build.py                 # all of them, into build/tutorials/
    python tools/tutorials/build.py lists screen    # only these
    python tools/tutorials/build.py --check DIR     # checks what was made

Needs: pip install -r tools/tutorials/requirements.txt, ffmpeg, and Edge or Chromium
(FH_E2E_CHANNEL=chromium after "playwright install chromium").

Written: <out>/<minor>/<section>.mp4, .jpg and .<lang>.vtt, <out>/index.json and index.html, the
page that plays them (page.html). The texts are in manual.json (the panel shows the same ones), the
actions in scenes.py. Every person is invented.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from tools.tutorials.studio import LANGS, SHAPES, Studio, end_card, read_vtt  # noqa: E402

SITE = "https://edisonacdc.github.io/family-hub/tutorials/"
SHORTEST, LONGEST = 30.0, 90.0


def sections() -> list[dict[str, Any]]:
    data = json.loads((Path(__file__).parent / "manual.json").read_text("utf-8"))
    return list(data["sections"])


def minor() -> str:
    """ "0.13" of the version: the videos of a minor are replaced together."""
    manifest = ROOT / "custom_components" / "family_hub" / "manifest.json"
    return ".".join(json.loads(manifest.read_text("utf-8"))["version"].split(".")[:2])


def launch(playwright: Any) -> Any:
    channel = os.environ.get("FH_E2E_CHANNEL", "msedge")
    options = {} if channel == "chromium" else {"channel": channel}
    return playwright.chromium.launch(headless=True, **options)


def perform(browser: Any, section: dict[str, Any], out: Path | None, fps: int = 30) -> Studio:
    """Plays a section; with ``out``, films it there (video, poster and subtitles)."""
    from tools.tutorials.scenes import SCENES

    shape = SHAPES[section["shape"]]
    page = browser.new_page()
    card = end_card(page, shape) if out is not None else None
    name = section["id"]
    film = Studio(section, page, out / f"{name}.mp4" if out else None, fps, card)
    try:
        SCENES[name](film, browser)
        film.finish()
    finally:
        film.abandon()
        page.close()
    if out is not None:
        assert film.poster is not None
        film.poster.save(out / f"{name}.jpg", quality=82, optimize=True, progressive=True)
        for lang, text in film.subtitles().items():
            (out / f"{name}.{lang}.vtt").write_text(text, encoding="utf-8", newline="\n")
    return film


def make(name: str, out: str) -> tuple[str, float]:
    from playwright.sync_api import sync_playwright

    section = next(s for s in sections() if s["id"] == name)
    with sync_playwright() as playwright:
        browser = launch(playwright)
        try:
            film = perform(browser, section, Path(out))
        finally:
            browser.close()
    return name, film.now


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


def index(folder: Path, version: str) -> dict[str, Any]:
    """index.json of a version's folder: section -> title per language, duration, files."""
    result: dict[str, Any] = {}
    for section in sections():
        name = section["id"]
        video = folder / f"{name}.mp4"
        if not video.exists():
            continue
        result[name] = {
            "title": section["title"],
            "duration": round(float(probe(video)["format"]["duration"]), 1),
            "size": list(SHAPES[section["shape"]].size),
            "video": f"{version}/{name}.mp4",
            "poster": f"{version}/{name}.jpg",
            "subtitles": {lang: f"{version}/{name}.{lang}.vtt" for lang in LANGS},
        }
    return result


def check(out: Path, version: str) -> list[str]:
    """What is wrong with what was made: nothing, when every section is whole."""
    wrong: list[str] = []
    listed = json.loads((out / "index.json").read_text("utf-8"))["sections"]
    for section in sections():
        name, shape = section["id"], SHAPES[section["shape"]]
        folder = out / version
        files = [folder / f"{name}.mp4", folder / f"{name}.jpg"]
        files += [folder / f"{name}.{lang}.vtt" for lang in LANGS]
        missing = [f.name for f in files if not f.is_file() or not f.stat().st_size]
        if missing or name not in listed:
            wrong.append(f"{name}: missing {missing or 'in index.json'}")
            continue
        info = probe(files[0])
        length = float(info["format"]["duration"])
        streams = info["streams"]
        video = streams[0]
        if len(streams) != 1 or video["codec_name"] != "h264" or video["r_frame_rate"] != "30/1":
            wrong.append(f"{name}: not one H.264 stream at 30 fps with no sound")
        if (video["width"], video["height"]) != shape.size:
            wrong.append(f"{name}: {video['width']}x{video['height']}")
        if not SHORTEST <= length <= LONGEST:
            wrong.append(f"{name}: {length:.1f} s")
        for lang in LANGS:
            cues = read_vtt((folder / f"{name}.{lang}.vtt").read_text("utf-8"))
            if len(cues) != len(section["steps"]) or cues[-1][1] > length:
                wrong.append(f"{name}.{lang}.vtt: does not fit the video")
    return wrong


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0] if __doc__ else "")
    parser.add_argument("only", nargs="*", help="sections to make (default: all)")
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "tutorials")
    parser.add_argument("--jobs", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2)))
    parser.add_argument("--check", type=Path, metavar="DIR", help="only check a folder")
    args = parser.parse_args()
    version = minor()
    if args.check:
        wrong = check(args.check, version)
        print("\n".join(wrong) or "All videos, posters and subtitles are fine.")
        return 1 if wrong else 0
    names = [s["id"] for s in sections()]
    unknown = set(args.only) - set(names)
    if unknown:
        parser.error(f"unknown section: {', '.join(sorted(unknown))}")
    folder = args.out / version
    folder.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ProcessPoolExecutor(args.jobs) as pool:
        work = [pool.submit(make, name, str(folder)) for name in args.only or names]
        for done in concurrent.futures.as_completed(work):
            name, seconds = done.result()
            print(f"{name}: {seconds:.1f} s", flush=True)
    listed = {"version": version, "sections": index(folder, version)}
    text = json.dumps(listed, ensure_ascii=False, indent=2) + "\n"
    (args.out / "index.json").write_text(text, encoding="utf-8", newline="\n")
    shutil.copyfile(Path(__file__).parent / "page.html", args.out / "index.html")
    if args.only:
        return 0
    wrong = check(args.out, version)
    print("\n".join(wrong) or f"Done: {args.out}")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
