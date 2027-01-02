# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Make the Half Cat loop: one animated SVG, then films of that same file.

    python scripts/build_half_cat_motion.py            # half-cat-loop.svg
    python scripts/build_half_cat_motion.py --films    # also GIF, WebP and MP4 (Chromium, ffmpeg)
    python scripts/build_half_cat_motion.py --verify   # write nothing, report a stale SVG

The cat opens its eye, its nose tickles, and it sneezes its pixels off. They come home
column by column. The last one takes the long way round, and when it lands the cat
winks. That is the mark, so the loop starts and ends on brand/master.svg exactly.

The SVG needs no script. With reduced motion, or as half-cat-loop.svg#still, it is the mark.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import math
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.build_half_cat import LETTERS, MASTER, crayon_cat, rows, squeeze  # noqa: E402

PAGE = ROOT / "website" / "half-cat" / "media"
LOOP = PAGE / "half-cat-loop.svg"
HEADERS = ROOT / "website" / "_headers"
WORK = ROOT / "work" / "half-cat-motion"
LONG = 6.6                       # seconds
VIEW = (-288, -380, 1600, 1600)  # air for the sneeze
FIELD = "#FFE08A"
TICKLE, SNIFF, ACHOO, HOME, LATE, WINK = .9, 1.35, 1.95, 3.05, 4.35, 5.5
STRAGGLER = (5, 5)               # column, row: on the forehead, so its gap shows crayon
HOME_ALL = HOME + 7 * .105 + .48  # everyone but the straggler


def keys(name: str, steps) -> str:
    """@keyframes from (second, css[, easing into the next step])."""
    body = ""
    for second, css, *ease in steps:
        curve = f";animation-timing-function:{ease[0]}" if ease else ""
        body += f"{second / LONG * 100:.2f}".rstrip("0").rstrip(".") + "%{" + css + curve + "}"
    return f"@keyframes {name}{{{body}}}"


def shown(name: str, *spans) -> str:
    """Visible only between these seconds. Holds, never fades."""
    steps, now = [(0, "opacity:0", "step-end")], 0
    for start, end in spans:
        steps += [(start, "opacity:1", "step-end"), (end, "opacity:0", "step-end")]
        now = end
    return keys(name, steps + ([(LONG, "opacity:0")] if now < LONG else []))


def head_steps(until_sneeze: bool):
    still = "transform:none"
    steps = [(0, still), (TICKLE, still, "ease-in-out"),
             (TICKLE + .16, "transform:rotate(-1.2deg)", "ease-in-out"),
             (TICKLE + .30, "transform:rotate(.5deg)", "ease-in-out"),
             (SNIFF, "transform:rotate(-1.5deg)", "cubic-bezier(.3,0,.5,1)"),
             (ACHOO - .08, "transform:translate(-26px,-6px) rotate(-7deg) scale(.985,1.035)", "cubic-bezier(.6,0,1,1)")]
    if until_sneeze:
        return steps + [(ACHOO, "transform:translate(8px,6px) rotate(1deg)", "step-end"),
                        (ACHOO + .01, still), (LONG, still)]
    return steps + [(ACHOO + .07, "transform:translate(34px,26px) rotate(7deg) scale(1.05,.93)", "cubic-bezier(.2,.7,.3,1)"),
                    (ACHOO + .34, "transform:translate(-8px,0) rotate(-2.4deg) scale(.99,1.015)", "ease-in-out"),
                    (ACHOO + .58, "transform:rotate(.8deg)", "ease-in-out"), (ACHOO + .8, still),
                    (WINK - .02, still, "ease-out"),
                    (WINK + .08, "transform:translate(0,9px) scale(1.012,.985)", "cubic-bezier(.3,1.6,.5,1)"),
                    (WINK + .34, still), (LONG, still)]


def flight(place, hand):
    """Where one cell is blown to, in mark units from its seat; its turn and its size.

    The blast starts at the nose and keeps the order of the cells, but opens the fan."""
    column, row = place
    x, y = 544 + column * 64, 32 + row * 64
    angle, away = math.atan2(y - 660, x - 480), math.hypot(x - 480, y - 660)
    angle = -.25 + (angle + .25) * 1.5 + hand.uniform(-.16, .16)
    reach = 330 + away * .62 + 330 * hand.random()
    left, top, side, _ = VIEW
    tx = min(max(480 + reach * math.cos(angle), left + 70 + 60 * hand.random()), left + side - 60 - 90 * hand.random())
    ty = min(max(660 + reach * math.sin(angle), top + 60 + 90 * hand.random()), top + side - 70 - 90 * hand.random())
    near = hand.choice((.72, .85, 1, 1, 1.2, 1.5))
    return round(tx - x), round(ty - y), round(hand.choice((-1, 1)) * hand.uniform(50, 230)), near


def solid_half() -> str:
    """The pixel half again, each cell running a little under its neighbours.

    It lies below the loose cells whenever they are at home, so no seam opens between them.
    The straggler's place stays empty."""
    grid = rows()
    at = lambda column, row: grid[row][column] if 0 <= row < 16 and 0 <= column < 8 and (column, row) != STRAGGLER else "."
    merged: dict[str, str] = {}
    for row in range(16):
        for column in range(8):
            letter = at(column, row)
            if letter == ".":
                continue
            x, y = 512 + column * 64, row * 64
            for tone, same in (("o", lambda c: c != "."), (letter, lambda c: c == letter)):
                # Two bars, never a square corner: the cell diagonally below may be empty.
                wide, tall = 64 + 3 * same(at(column + 1, row)), 64 + 3 * same(at(column, row + 1))
                merged[tone] = merged.get(tone, "") + f"M{x} {y}h{wide}v64h-{wide}zM{x} {y}h64v{tall}h-64z"
    colours = {letter: colour for colour, letter in LETTERS.items()}
    return "".join(f'<path fill="{colours[letter]}" d="{path}"/>' for letter, path in merged.items())


def straggler_steps():
    """Up over the head, a look at the cat, a hop, and down into its own gap."""
    seat = (544 + STRAGGLER[0] * 64, 32 + STRAGGLER[1] * 64)
    stops = [(ACHOO + .5, (1120, -60), 150, "ease-out"), (HOME + .5, (1190, -190), 200, "ease-in-out"),
             (LATE, (1040, -250), 250, "ease-in-out"), (LATE + .34, (770, -190), 340, "ease-in-out"),
             (LATE + .62, (610, -60), 380, "ease-in-out"), (LATE + .80, (640, -96), 372, "cubic-bezier(.4,0,.7,.6)"),
             (WINK - .16, (790, -140), 360, "cubic-bezier(.5,0,1,.7)")]
    still = "transform:none"
    steps = [(0, still), (ACHOO, still, "cubic-bezier(.1,.7,.3,1)")]
    for second, (x, y), turn, ease in stops:
        steps.append((second, f"transform:translate({x - seat[0]}px,{y - seat[1]}px) rotate({turn}deg)", ease))
    return steps + [(WINK, "transform:rotate(360deg)", "step-end"), (WINK + .01, still), (LONG, still)]


def loop_svg() -> str:
    source = MASTER.read_text(encoding="utf-8")
    plate = re.sub(r"<!--.*?-->", "", source, flags=re.S)
    outline = re.search(r'<path id="iconflow-outline"[^>]*>', plate)[0].replace(' data-lod="glyph mark plate"', "")
    groups = re.findall(r'<g data-lod="mark plate">(.*?)\n  </g>', plate, re.S)
    wink, muzzle = re.search(r'<g id="iconflow-wink">(.*?)</g>(.*)', groups[1], re.S).groups()
    # The whole cat in crayon, right half only, clipped to the columns still waiting for pixels.
    other = re.search(r'(<g transform="translate\(1024 0\) scale\(-1 1\)">.*</g>)</svg>', crayon_cat(0), re.S)[1]
    # Where two edges share a line the lower one shows through. Here the ink stops short of
    # the wax and the muzzle runs past it, so the two crayon halves meet without a seam.
    other = re.sub(r"M524 192H512(.*?)960H524Z", r"M518 192H512\g<1>960H518Z", other)
    cut = other.rindex("</g><path")
    other = other[:cut] + re.sub(r"\b524 ", "530 ", other[cut:])
    hand = random.Random(16)
    colours = {letter: colour for colour, letter in LETTERS.items()}
    css, cells, columns = [], "", ""

    css += [keys("head", head_steps(False)), keys("held", head_steps(True)), keys("late", straggler_steps())]
    css.append(shown("open", (TICKLE, SNIFF), (ACHOO + .36, WINK)))
    css.append(shown("tight", (SNIFF, ACHOO + .36)))
    css.append(keys("rest", [(0, "opacity:1", "step-end"), (TICKLE, "opacity:0", "step-end"), (WINK, "opacity:1"), (LONG, "opacity:1")]))
    css.append(shown("gap", (HOME + 2 * .105 + .47, WINK)))
    css.append(keys("still", [(0, "opacity:1", "step-end"), (ACHOO, "opacity:0", "step-end"), (HOME_ALL, "opacity:1"), (LONG, "opacity:1")]))
    # The eye looks at its nose, then at the cloud, then follows the last pixel home.
    look = [(0, 0, 0), (TICKLE, 0, 0), (TICKLE + .2, 13, 22), (SNIFF, 13, 22), (ACHOO + .36, 15, -6), (HOME + .4, 17, -16),
            (LATE, 15, -26), (LATE + .34, 9, -32), (LATE + .62, 3, -31), (LATE + .80, 5, -32), (WINK, 17, -14), (LONG, 0, 0)]
    css.append(keys("look", [(t, f"transform:translate({x}px,{y}px)", "ease-in-out") for t, x, y in look]))
    still = "transform:none"
    for column in range(8):
        # Outside column first, so the crayon underneath can be put away behind it.
        for odd in (0, 1):
            leave = HOME + (7 - column) * .105 + odd * .05
            land = leave + .42
            css.append(keys(f"c{column}{'ab'[odd]}", [
                (0, still), (ACHOO, still, "cubic-bezier(.08,.72,.25,1)"),
                (ACHOO + .46, "transform:translate(var(--x),var(--y)) rotate(var(--r)) scale(var(--s))", "ease-in-out"),
                (leave, "transform:translate(calc(var(--x)*1.05),calc(var(--y)*1.05 + 26px)) rotate(calc(var(--r)*1.25)) scale(var(--s))", "cubic-bezier(.55,0,.9,.55)"),
                (land - .05, "transform:translate(calc(var(--x)*-.035),calc(var(--y)*-.035)) rotate(0deg)", "ease-out"),
                # A hair too large until everyone is home, so the ground stays hidden between them.
                (land, "transform:scale(1.03)", "step-end"), (HOME_ALL, still), (LONG, still)]))
        # One clip at a time, each a column narrower: clips side by side show a seam in the eye.
        gone = lambda c: HOME + (7 - c) * .105 + .47
        css.append(f".k{column}{{animation-name:k{column}}}")
        css.append(shown(f"k{column}", (gone(column + 1) if column < 7 else ACHOO, gone(column))))
        left, right = 480, 576 + column * 64 + (40 if column == 7 else 0)
        columns += (f'<clipPath id="col{column}"><path d="M{left} -40H{right}V1040H{left}z"/></clipPath>'
                    f'<g class="k k{column}"><g clip-path="url(#col{column})"><use href="#other"/>'
                    + ('<g class="open"><use href="#wide"/></g><g class="tight"><use href="#shut" transform="translate(1024 0) scale(-1 1)"/></g>' if column >= 2 else "")
                    + "</g></g>")
    for row, line in enumerate(rows()):
        for column, letter in enumerate(line):
            if letter == ".":
                continue
            x, y = 512 + column * 64, row * 64
            if (column, row) == STRAGGLER:
                continue
            tx, ty, turn, near = flight((column, row), hand)
            cells += (f'<path fill="{colours[letter]}" d="M{x} {y}h64v64h-64z"/>')
            # No style attributes: the site's policy allows this one <style> by its hash.
            css.append(f"#cells :nth-child({cells.count('<path')}){{--x:{tx}px;--y:{ty}px;--r:{turn}deg;--s:{near};"
                       f"animation-name:c{column}{'ab'[row % 2]}}}")
    column, row = STRAGGLER
    gx, gy = 512 + column * 64, row * 64
    last = f'<path id="late" fill="{colours[rows()[row][column]]}" d="M{gx} {gy}h64v64h-64z"/>'
    eye = ('<g class="open"><path fill="#1A1F4D" d="M258 440C304 440 330 482 330 536S304 632 258 632S186 590 186 536S212 440 258 440Z"/>'
           '<g class="look"><circle cx="270" cy="508" r="25" fill="#FFF"/></g></g>'
           '<g class="tight"><use href="#shut"/></g>')
    style = (f"g,path{{transform-box:view-box}}.a,.k,.open,.tight,.rest,.look,#late,#cells path{{animation:{LONG}s linear infinite}}"
             ".k,.open,.tight,.gap{opacity:0}"
             f".head{{transform-origin:{512 - VIEW[0]}px {940 - VIEW[1]}px;animation-name:head}}.held{{transform-origin:{512 - VIEW[0]}px {940 - VIEW[1]}px;animation-name:held}}"
             ".open{animation-name:open}.tight{animation-name:tight}.rest{animation-name:rest}.look{animation-name:look}.gap{animation-name:gap}.still{animation-name:still}"
             "#cells path,#late{transform-box:fill-box;transform-origin:center}#late{animation-name:late}"
             + "".join(css) + "#still:target *{animation:none!important}@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    x, y, w, h = VIEW
    return (f'<svg xmlns="http://www.w3.org/2000/svg" id="still" viewBox="{x} {y} {w} {h}" width="{w // 2}" height="{h // 2}" role="img" aria-labelledby="title">'
            '<title id="title">IconFlow: Half Cat sneezes its pixels off, and winks when the last one is home</title>'
            f"<style>{style}</style>"
            f'<defs><g id="other">{other}</g>{{right}}</defs>'
            f'<g class="a head">{squeeze(outline)}{squeeze(groups[0])}{eye}<g class="rest">{squeeze(wink)}</g>{squeeze(muzzle)}{columns}'
            f'<clipPath id="hole"><path d="M{gx} {gy}h64v64h-64z"/></clipPath><g class="a gap"><use href="#other" clip-path="url(#hole)"/></g></g>'
            f'<g class="a held"><g class="a still">{solid_half()}</g><path class="rest" fill="#2F5FE8" d="M{gx - 3} {gy - 3}h70v70h-70z"/><g id="cells">{cells}</g>{last}</g></svg>\n').replace(
        "{right}", '<path id="shut" fill="none" stroke="#1A1F4D" stroke-width="34" stroke-linecap="round" stroke-linejoin="round" d="M186 480L322 540L190 606"/><g id="wide"><path fill="#1A1F4D" d="M766 440C720 440 694 482 694 536S720 632 766 632S838 590 838 536S812 440 766 440Z"/><circle cx="782" cy="504" r="25" fill="#FFF"/></g>')


def allowed(text: str, headers: str) -> str:
    """website/_headers with the loop's one <style> allowed by hash, and nothing else."""
    digest = base64.b64encode(hashlib.sha256(re.search(r"<style>(.*?)</style>", text, re.S)[1].encode()).digest()).decode()
    found = re.subn(r"(/half-cat/media/\*\.svg\n.*?style-src )\S+", lambda m: f"{m[1]}'sha256-{digest}'", headers, flags=re.S)
    if found[1] != 1:
        raise ValueError("website/_headers has lost the rule for /half-cat/media/*.svg")
    return found[0]


def films() -> None:
    """Photograph the SVG at exact times. Nothing is animated twice."""
    from playwright.sync_api import sync_playwright
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise SystemExit("ffmpeg is needed for the films")
    rate = 50
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True)
    count = round(LONG * rate)
    svg = LOOP.read_text(encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1080})
        page.set_content(f"<style>body{{margin:0;background:transparent}}svg{{width:1080px;height:1080px;display:block}}</style>{svg}")
        page.evaluate("document.getAnimations().forEach((a) => a.pause())")
        for index in range(count):
            page.evaluate("(ms) => document.getAnimations().forEach((a) => { a.currentTime = ms; })", index * 1000 / rate)
            page.screenshot(path=str(WORK / f"{index:04d}.png"), omit_background=True)
        browser.close()
    run = lambda *args: subprocess.run([ffmpeg, "-v", "error", "-y", "-framerate", str(rate), "-i", str(WORK / "%04d.png"), *map(str, args)], check=True)
    ground = f"color=c={FIELD.replace('#', '0x')}:s=1080x1080:r={rate}[g];[g][0:v]overlay=shortest=1"
    run("-filter_complex", f"{ground},format=yuv420p", "-c:v", "libx264", "-crf", 16, "-preset", "slow", "-movflags", "+faststart",
        "-map_metadata", -1, PAGE / "half-cat-loop.mp4")
    for side, name, fps, shades in ((480, "half-cat-loop.gif", 25, 64), (128, "half-cat-128.gif", 20, 48)):
        run("-filter_complex", f"{ground},fps={fps},scale={side}:{side}:flags=lanczos,split[a][b];"
            f"[a]palettegen=max_colors={shades}:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle", "-loop", 0, PAGE / name)
    run("-vf", "fps=25,scale=480:480:flags=lanczos", "-c:v", "libwebp_anim", "-quality", 74, "-compression_level", 4,
        "-loop", 0, PAGE / "half-cat-loop.webp")
    for path in sorted(PAGE.glob("half-cat-*")):
        print(f"{path.name}: {path.stat().st_size / 1024:.0f} KB")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--films", action="store_true")
    args = parser.parse_args()
    text = loop_svg()
    rules = HEADERS.read_text(encoding="utf-8")
    if args.verify:
        stale = not LOOP.is_file() or LOOP.read_text(encoding="utf-8") != text or allowed(text, rules) != rules
        print("half cat loop: " + ("stale" if stale else "current"))
        return int(stale)
    LOOP.write_text(text, encoding="utf-8", newline="\n")
    HEADERS.write_text(allowed(text, rules), encoding="utf-8", newline="\n")
    print(f"half cat loop: {len(text) / 1024:.0f} KB")
    if args.films:
        films()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
