# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Draw the crayon cat and carry the mark's own pixels into the Half Cat page.

    python scripts/build_half_cat.py            # crayon frames and the toy's cells
    python scripts/build_half_cat.py --card     # also photograph the share card (needs Chromium)
    python scripts/build_half_cat.py --verify   # write nothing, report stale files

brand/master.svg owns both halves. The page mirrors them: a whole crayon cat under
a whole pixel cat. Frame 0 is the mark's own scribble; the other two are the same
hand again, so the line can shiver.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

MASTER = ROOT / "brand" / "master.svg"
PAGE = ROOT / "website" / "half-cat"
MARKS = ("  // cells:start\n", "  // cells:end\n")
CREAM, LIGHT, TANGERINE, EMBER, RUST, PINK = "#FFBC7C", "#FF9A3D", "#FF8420", "#F2690A", "#DB5A00", "#FF8FB0"
LETTERS = {"#2F5FE8": "o", "#5C8CFF": "h", "#2650CC": "s", "#FF9DB8": "p", "#1C3FB5": "d",
           "#1A1F4D": "k", "#FFFFFF": "w", "#FFF3E0": "m", "#FF3D6E": "t"}


def scribble(seed: int, count: int, colour: str, width: int, xs, ys, length: float, angle) -> str:
    """One crayon colour: short strokes that follow the form, top to bottom, in one path."""
    hand, path = random.Random(seed), ""
    for index in range(count):
        x = hand.uniform(*xs)
        y = ys[0] + (ys[1] - ys[0]) * ((index + hand.random()) / count)
        turn = (angle(x, y) if callable(angle) else angle) + hand.uniform(-.14, .14)
        reach = length * hand.uniform(.6, 1.35)
        dx, dy = reach * math.cos(turn), reach * math.sin(turn)
        x, y, bend = x - dx / 2, y - dy / 2, reach * hand.uniform(-.12, .12)
        path += (f"M{x:.0f} {y:.0f}q{dx / 2 - bend * math.sin(turn):.0f} "
                 f"{dy / 2 + bend * math.cos(turn):.0f} {dx:.0f} {dy:.0f}")
    return (f'<path fill="none" stroke="{colour}" stroke-width="{width}" stroke-linecap="round" '
            f'stroke-linejoin="round" d="{path}"/>')


def fan(_x: float, y: float) -> float:
    return -.95 + .5 * (y - 500) / 900


def face_scribble(seed: int) -> str:
    across = (-20, 540)
    return (scribble(seed + 1, 52, LIGHT, 30, across, (0, 980), 300, fan)
            + scribble(seed + 2, 71, TANGERINE, 24, across, (0, 980), 240, fan)
            + scribble(seed + 3, 25, EMBER, 17, across, (250, 980), 190, fan)
            + scribble(seed + 5, 9, RUST, 20, (470, 520), (190, 330), 130, 1.62)
            + scribble(seed + 6, 7, RUST, 18, (282, 312), (215, 280), 90, 1.5)
            + scribble(seed + 7, 12, PINK, 18, (140, 200), (130, 290), 110, 1.25))


def squeeze(text: str) -> str:
    return re.sub(r">\s+<", "><", text).strip()


def crayon_cat(seed: int) -> str:
    """Both sides in crayon. The eyes are left out: the page draws them, because they look around."""
    source = MASTER.read_text(encoding="utf-8")
    outline = re.search(r'id="iconflow-outline"[^>]* d="([^"]+)"', source)[1]
    edge = re.search(r'<clipPath id="crayon-edge">\s*<path d="([^"]+)"', source)[1]
    own = squeeze(re.search(r'<g id="iconflow-crayon"[^>]*>(.*?)</g>', source, re.S)[1])
    muzzle = squeeze(re.search(r'<g id="iconflow-wink">.*?</g>(.*?)</g>', source, re.S)[1])
    if face_scribble(0) != own:
        raise ValueError("brand/master.svg has another scribble than frame 0: redraw face_scribble")

    def half(edge_id: str) -> str:
        return (f'<path fill="#1A1F4D" d="{outline}"/><clipPath id="{edge_id}"><path d="{edge}"/></clipPath>'
                f'<path fill="{CREAM}" d="{edge}"/><g clip-path="url(#{edge_id})">{face_scribble(seed)}</g>{muzzle}')

    return ('<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024">'
            f'{half("a")}<g transform="translate(1024 0) scale(-1 1)">{half("b")}</g></svg>\n')


def rows() -> list[str]:
    """The right half of the 16px icon as sixteen rows of eight letters."""
    source = MASTER.read_text(encoding="utf-8")
    group = re.search(r'<g id="iconflow-pixels"[^>]*>(.*?)</g>', source, re.S)[1]
    grid = [["."] * 8 for _ in range(16)]
    for colour, path in re.findall(r'<path fill="(#[0-9A-F]{6})" d="([^"]+)"/>', group):
        for x, y, width in re.findall(r"M(\d+) (\d+)h(\d+)", path):
            for step in range(int(width) // 64):
                grid[int(y) // 64][int(x) // 64 - 8 + step] = LETTERS[colour]
    return ["".join(row) for row in grid]


def files() -> dict[Path, str]:
    result = {PAGE / f"crayon-{index}.svg": crayon_cat(index * 50) for index in range(3)}
    toy = (PAGE / "toy.js").read_text(encoding="utf-8")
    start, end = MARKS
    if toy.count(start) != 1 or toy.count(end) != 1:
        raise SystemExit("toy.js has lost its cell markers")
    head, rest = toy.split(start)
    result[PAGE / "toy.js"] = f"{head}{start}  const ROWS = {json.dumps(rows())};\n{end}{rest.split(end)[1]}"
    return result


def card() -> None:
    """The page as it stands in calm motion, without the site's furniture."""
    from playwright.sync_api import sync_playwright
    sys.path.insert(0, str(ROOT / "tests"))
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT / "website")))
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1200, "height": 630}, reduced_motion="reduce")
            page.goto(f"http://127.0.0.1:{server.server_port}/half-cat/")
            page.add_style_tag(content=".site-header,.skip-link{display:none!important}.toy{height:630px!important}"
                                       ".toy h1{top:26px!important}.shelf p{display:none}")
            page.evaluate("window.dispatchEvent(new Event('resize'))")
            page.wait_for_timeout(900)
            page.screenshot(path=str(PAGE / "card-1200x630.png"))
            browser.close()
    finally:
        server.shutdown()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--card", action="store_true")
    args = parser.parse_args()
    wanted = files()
    stale = [path for path, text in wanted.items()
             if not path.is_file() or path.read_text(encoding="utf-8") != text]
    if args.verify:
        print("half cat: " + (f"stale {', '.join(p.name for p in stale)}" if stale else f"{len(wanted)} files current"))
        return 1 if stale else 0
    for path in stale:
        path.write_text(wanted[path], encoding="utf-8", newline="\n")
    print(f"half cat: wrote {len(stale)} of {len(wanted)} files")
    if args.card:
        card()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
