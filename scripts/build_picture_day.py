# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Stage the homepage photograph and its native 16px proof sheet.

The four gallery sitters use their published vectors directly. The photographer
is the cat from brand/master.svg with a body drawn by the same rule: it sits on
the camera, as cats do. Run scripts/build_site_mark.py first. CSS placement and the WebP scenery
come from this script. The paper, props, camera and lamp are hand-drawn SVGs
in website/assets/picture-day/. Run scripts/build_i18n.py after changes.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from iconflow.ladder import reduce_svg  # noqa: E402
from scripts.build_half_cat import scribble  # noqa: E402
from scripts.site_chrome import write_text  # noqa: E402

SITE = ROOT / "website"
OUT = SITE / "assets" / "picture-day"
CSS = SITE / "picture-day-cast.css"
HOME = SITE / "index.html"
SHARE_IMAGE = "/assets/marketing/picture-day-1200x630.png"
CATALOG = SITE / "assets" / "archive" / "catalog.json"
BACKDROP = ROOT / "docs" / "promo" / "picture-day" / "backdrop.html"
MARKS = {name: (f"<!-- picture-day:{name}:start -->", f"<!-- picture-day:{name}:end -->")
         for name in ("cast", "sheet")}
DARK_TILES = {"#191a20"}
SPRITE = 340

# Coordinates specify x, y, width and angle in the two stage grids. All drawings
# keep their natural aspect ratio. Layer order is the physical order on set.
WIDE = (1600, 660)
TALL = (780, 770)
WHALE = "whale-breach"
PENGUINS = "shared-umbrella"
CAT = "sourdough-score"
DOG = "corgi-bound"
PHOTOGRAPHER = "iconflow-half-cat"
BRAND = ROOT / "brand" / "master.svg"
PHOTOGRAPHER_ROW = {
    "name": "IconFlow’s half cat",
    "svg": "/assets/iconflow-mark.svg", "proof16": "/assets/proof/icon-16.png",
}
ABSENT = "hidden-brand-tapir-ford"  # The empty seat on the 404 still needs its sitter.
CAST = (WHALE, PENGUINS, CAT, DOG, PHOTOGRAPHER)
LABELS = {
    WHALE: "Breaching whale", PENGUINS: "Penguins under an umbrella",
    CAT: "Sourdough cat", DOG: "Leaping corgi",
}
RIP = ((291, 10, 845, 0), (-32, 6, 765, 0))
SCENE = {
    "clip-l": ((193, 2, 82, -8), (28, 4, 76, -8)),
    "clip-r": ((1305, 2, 82, 4), (661, 4, 76, 4)),
    "tear": RIP,
    "rostrum": ((167, 524, 1090, 0), (-4, 468, 808, 0)),
    WHALE: ((365, -18, 540, -3), (58, -10, 459, -3)),
    "fold": RIP,
    "splash": ((235, 282, 173, 0), (29, 242, 126, 3)),
    "drop": ((668, 382, 34, 0), (331, 335, 34, 0)),
    PENGUINS: ((255, 352, 216, 0), (55, 344, 163, 0)),
    CAT: ((636, 416, 158, 0), (311, 385, 124, 0)),
    DOG: ((940, 293, 245, 0), (526, 292, 192, 0)),
    PHOTOGRAPHER: ((1258, 118, 168, 0), (94, 556, 146, 0)),
}
# The timer leaves one seat free. The photographer runs to it before the flash.
SEAT = ((822, 404, 116, 0), (438, 374, 94, 0))


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def cast_ids() -> list[str]:
    return list(CAST)


def entries() -> dict[str, dict]:
    """Resolve the two collections independently. Both have their own real PNGs."""
    gallery = json.loads((SITE / "assets/gallery/catalog.json").read_text(encoding="utf-8"))["cases"]
    known = {
        row["id"]: {"name": LABELS[row["id"]], "svg": row["assets"]["svg"], "proof16": row["assets"]["native"]}
        for row in gallery if row["id"] in CAST
    }
    archive = json.loads(CATALOG.read_text(encoding="utf-8"))["entries"]
    known.update({row["id"]: row for row in archive if row["id"] == ABSENT})
    known[PHOTOGRAPHER] = PHOTOGRAPHER_ROW
    return known



#: The cat sits up for the picture, one eye shut. Same rule as the mark: crayon on the left,
#: whole 64-unit cells on the right, one drawing across the seam at x = 512.
BODY = "M524 940H262C196 1010 132 1110 120 1236C84 1262 58 1306 58 1360C58 1424 84 1472 130 1472H524Z"
BODY_CELLS = ("ddddo...", "ooooo...", "mooooo..", "mmoooooo", "mmooddoo", "mooooooo", "ooooooo.", "oodoodo.")
INK, CREAM, RUST, COBALT, SHADE, DEEP, MILK = "#1A1F4D", "#FFBC7C", "#DB5A00", "#2F5FE8", "#2650CC", "#1C3FB5", "#FFF3E0"


def cells(letters: str, rows: tuple[str, ...] = BODY_CELLS, top: int = 15) -> str:
    path = ""
    for y, row in enumerate(rows, start=top):
        for run in re.finditer(f"[{letters}]+", row):
            path += f"M{512 + run.start() * 64} {y * 64}h{len(run[0]) * 64}v64h-{len(run[0]) * 64}z"
    return path


def photographer() -> str:
    """The brand mark as a cast member: a body to sit on, and the cast's dark outline."""
    source = reduce_svg(BRAND.read_text(encoding="utf-8"), "mark")
    outline = re.search(r'id="iconflow-outline"[^>]* d="([^"]+)"', source)
    pixels = re.search(r'id="iconflow-pixels".*?<path fill="#2F5FE8" d="([^"]+)"', source, flags=re.S)
    face = re.search(r'</desc>(.*)</svg>', source, flags=re.S)
    if not (outline and pixels and face and 'd="M524 192' in source):
        raise ValueError("brand/master.svg changed shape: redraw the photographer")
    rim = "".join(f'<path d="{shape}"/>' for shape in (outline[1], pixels[1], BODY, cells("omd")))
    fur = (scribble(301, 30, "#FF9A3D", 30, (40, 540), (940, 1480), 300, 2.1)
           + scribble(302, 40, "#FF8420", 24, (40, 540), (940, 1480), 240, 2.0)
           + scribble(303, 14, "#F2690A", 17, (40, 540), (1000, 1480), 190, 1.9))
    collar = scribble(304, 9, RUST, 22, (350, 500), (965, 1005), 120, .25)
    bib = scribble(305, 13, "#FFFAF0", 20, (420, 520), (1110, 1330), 120, 1.9)
    edges = tuple("".join("s" if ch == "o" and (x == 7 or row[x + 1] == ".") else ch for x, ch in enumerate(row))
                  for row in BODY_CELLS)
    body = (
        f'<clipPath id="coat"><path d="{BODY}"/></clipPath>'
        f'<g clip-path="url(#coat)"><path fill="{CREAM}" d="{BODY}"/>{fur}{collar}'
        f'<path fill="{MILK}" d="M524 1088C440 1088 392 1140 396 1216C400 1296 450 1344 524 1344Z"/>{bib}'
        f'<path fill="none" stroke="{INK}" stroke-width="52" d="{BODY[:-1]}"/></g>'
        f'<path fill="none" stroke="{INK}" stroke-width="24" stroke-linecap="round" d="M352 1414V1456M160 1414V1456"/>'
        f'<path fill="{COBALT}" d="{cells("omd")}"/><path fill="{SHADE}" d="{cells("s", edges)}"/>'
        f'<path fill="{DEEP}" d="{cells("d")}"/><path fill="{MILK}" d="{cells("m")}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="1064" height="1512" viewBox="-20 -20 1064 1512">\n'
            f'  <g fill="{INK}" stroke="{INK}" stroke-width="40" stroke-linejoin="round">{rim}</g>\n'
            f'  <g>{body}</g>\n  <g>{face[1].rstrip()}\n  </g>\n</svg>\n')


def lift_tile(svg: str) -> tuple[str, str]:
    """Remove the full-card background and report its colour."""
    pattern = re.compile(r'<rect(?=[^>]*\bx="40")(?=[^>]*\by="40")(?=[^>]*\bwidth="944")[^>]*/>')
    match = pattern.search(svg)
    if not match:
        raise ValueError("no background tile")
    fill = re.search(r'fill="(#[0-9A-Fa-f]{6})"', match[0])[1].lower()
    return svg[:match.start()] + svg[match.end():], fill


def cut_out(page, svg: str, tile: str):
    """One sitter: the mark, its closed gaps, and a die-cut rim."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    page.set_content(f'<style>*{{margin:0}}svg{{display:block;width:680px;height:680px}}'
                     f'body{{padding:60px;width:680px}}</style>{svg}')
    mark = Image.open(io.BytesIO(page.screenshot(omit_background=True))).convert("RGBA")
    alpha = mark.getchannel("A").point(lambda a: 255 if a > 100 else 0)

    def grow(mask, radius: int):
        soft = mask.filter(ImageFilter.GaussianBlur(radius / 2))
        return soft.point(lambda a: 255 if a > 9 else 0)

    def filled(mask):
        outside = mask.copy()
        ImageDraw.floodfill(outside, (0, 0), 128)
        return outside.point(lambda a: 0 if a == 128 else 255)

    dark = tile in DARK_TILES
    base = filled(grow(alpha, 11 if dark else 9))
    rim = base if dark else grow(base, 12)
    tile_rgb = tuple(int(tile[i:i + 2], 16) for i in (1, 3, 5))
    sticker = Image.new("RGBA", mark.size, (0, 0, 0, 0))
    sticker.paste((255, 250, 240, 255), mask=rim.filter(ImageFilter.GaussianBlur(1)))
    sticker.paste((*tile_rgb, 255), mask=base.filter(ImageFilter.GaussianBlur(1)))
    sticker = Image.alpha_composite(sticker, mark)
    box = ImageChops.lighter(rim, alpha).getbbox()
    sticker = sticker.crop(tuple(v + d for v, d in zip(box, (-2, -2, 2, 2))))
    scale = SPRITE / max(sticker.size)
    return sticker.resize((round(sticker.width * scale), round(sticker.height * scale)), Image.LANCZOS)


def save_webp(image, path: Path, quality: int) -> None:
    """Finish encoding before touching a sprite a local preview may be serving."""
    data = io.BytesIO()
    image.save(data, format="WEBP", quality=quality, method=6)
    if not path.exists() or path.read_bytes() != data.getvalue():
        path.write_bytes(data.getvalue())


def render() -> None:
    from PIL import Image
    from playwright.sync_api import sync_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    known = entries()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 800, "height": 800})
        for who in (ABSENT,):
            svg, tile = lift_tile((SITE / known[who]["svg"].lstrip("/")).read_text(encoding="utf-8"))
            save_webp(cut_out(page, svg, tile), OUT / f"{who}.webp", 88)
        page.set_viewport_size({"width": 1280, "height": 760})
        page.goto(BACKDROP.as_uri())
        cloth = Image.open(io.BytesIO(page.screenshot(omit_background=True)))
        save_webp(cloth, OUT / "backdrop.webp", 74)
        browser.close()


def digest(path: str) -> str:
    data = (SITE / path.lstrip("/")).read_bytes()
    if path.endswith(".svg"):
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def url(path: str) -> str:
    return f"{path}?v={digest(path)[:12]}"


def register() -> dict:
    """The public proof manifest binds the displayed artwork to the named file."""
    from PIL import Image

    known = entries()
    sitters = {}
    for who in CAST:
        entry = known[who]
        small = entry["proof16"]
        with Image.open(SITE / small.lstrip("/")) as proof:
            if proof.size != (16, 16) or proof.format != "PNG":
                raise ValueError(f"{who} needs a native 16px PNG")
        sprite = "/assets/picture-day/photographer.svg" if who == PHOTOGRAPHER else entry["svg"]
        sitters[who] = {
            "source": entry["svg"], "source_sha256": digest(entry["svg"]),
            "proof16": small, "proof16_sha256": digest(small),
            "sprite": sprite, "sprite_sha256": digest(sprite),
        }
    return {
        "note": "Generated by scripts/build_picture_day.py",
        "backdrop_sha256": digest("/assets/picture-day/backdrop.webp"),
        "absent": {
            "source_sha256": digest(known[ABSENT]["svg"]),
            "sprite_sha256": digest(f"/assets/picture-day/{ABSENT}.webp"),
        },
        "sitters": sitters,
    }


def css() -> str:
    def rule(selector, box, grid):
        x, y, width, angle = box
        return (f"{selector}{{left:{x / grid[0]:.4%};top:{y / grid[1]:.4%};"
                f"width:{width / grid[0]:.4%};rotate:{angle}deg}}")

    lines = ["/* Generated by scripts/build_picture_day.py. Edit SCENE to move the cast. */"]
    proof = url(entries()[WHALE]["proof16"])
    lines.append(f'.studio{{--viewfinder:url("{proof}")}}')
    for frame, grid in enumerate((WIDE, TALL)):
        if frame:
            lines.append("@media (max-width:900px){")
        for name, boxes in SCENE.items():
            lines.append(rule(f"#s-{name}", boxes[frame], grid))
        lines.append(rule(f".stage.is-shot #s-{PHOTOGRAPHER}", SEAT[frame], grid))
    lines.append("}")
    return "\n".join(lines) + "\n"


def cast_html(record: dict) -> str:
    elements = []
    for name in SCENE:
        if name not in CAST:
            prop = "bulldog-clip" if name in ("clip-l", "clip-r") else name
            asset = url(f"/assets/picture-day/{prop}.svg")
            elements.append(f'<img class="prop" id="s-{name}" src="{asset}" alt="">')
        else:
            member = record["sitters"][name]
            role = " data-photographer" if name == PHOTOGRAPHER else ""
            priority = ' fetchpriority="high"' if name == WHALE else ""
            elements.append(
                f'<span class="sitter" id="s-{name}" data-sitter="{name}"{role}>'
                f'<img src="{url(member["sprite"])}" alt="" decoding="async"{priority}></span>')
    return "\n".join(elements)


def sheet_html() -> str:
    known = entries()
    return "\n".join(
        f'<button type="button" class="face" data-face="{who}" data-vector="{url(known[who]["svg"])}" '
        f'aria-pressed="false" aria-label="{esc(known[who]["name"])}">'
        f'<img src="{url(known[who]["proof16"])}" width="16" height="16" alt=""></button>' for who in CAST)



def splice(text: str, name: str, body: str) -> str:
    start, end = MARKS[name]
    if start not in text or end not in text:
        raise SystemExit(f"homepage has no {name} marker")
    return text.split(start, 1)[0] + start + "\n" + body + "\n" + end + text.split(end, 1)[1]


def version_share_image(text: str) -> str:
    """Both preview tags should load the photo from this sitting, even in a warm cache."""
    result, count = re.subn(re.escape(SHARE_IMAGE) + r'(?:\?v=[0-9a-f]+)?(?=")', url(SHARE_IMAGE), text)
    if count != 2:
        raise ValueError("Expected a Picture Day URL in each of og:image and twitter:image")
    return result


def expected(text: str, record: dict) -> str:
    return version_share_image(splice(splice(text, "cast", cast_html(record)), "sheet", sheet_html()))


def verify() -> list[str]:
    problems = []
    if (OUT / "photographer.svg").read_text(encoding="utf-8") != photographer():
        problems.append("the photographer is not the current brand mark")
    record = register()
    if tuple(name for name in SCENE if name in CAST) != CAST or len(set(CAST)) != len(CAST):
        problems.append("the stage and the proof strip disagree")
    if json.loads((OUT / "cast.json").read_text(encoding="utf-8")) != record:
        problems.append("the source, 16px proof or sprite has changed")
    if CSS.read_text(encoding="utf-8") != css():
        problems.append("picture-day-cast.css is stale")
    text = HOME.read_text(encoding="utf-8")
    if expected(text, record) != text:
        problems.append("the homepage cast, proof sheet or share URL is stale")
    return problems


CARD_CSS = """
html { scroll-behavior: auto !important; }
.site-header, .skip-link, .opening-side, main > :not(.opening) { display: none !important; }
.opening { position: relative; height: 100vh; padding: 0 !important; margin: 0; overflow: hidden; border: 0 !important; }
.opening-copy { position: static !important; }
.opening h1 { padding: 0; }
.studio { max-width: none !important; }
"""
CARDS = {
    "1200x630": """
      .opening h1 { position: absolute; z-index: 9; left: 48px; top: 34px; margin: 0; font-size: 60px !important; white-space: nowrap; line-height: 1.05; }
      .opening h1 br { display: none; }
      .studio { position: absolute !important; inset: auto 0 0 !important; width: 1200px; margin: 0 !important; }
      .card-name { position: absolute; z-index: 9; right: 48px; top: 22px; font: 700 28px/1.2 var(--sans); }""",
    "1080x1080": """
      .opening h1 { position: absolute; z-index: 9; left: 60px; top: 88px; margin: 0; font-size: 123px !important; line-height: 1.04; }
      .studio { position: absolute !important; inset: auto 0 166px !important; width: 1080px; margin: 0 !important; }
      .studio::before { bottom: -166px; height: calc(21% + 166px); }
      .studio .camera { bottom: -166px; width: 27%; right: 1.7%; }
      .studio #s-corgi-bound { left: 56.2%; top: 41.3%; }
      .studio .shutter { font-size: 22px; }
      .studio .camera img { clip-path: none !important; }
      .studio #s-iconflow-half-cat { top: 27.5%; left: 74.5%; width: 14%; }
      .card-name { position: absolute; z-index: 9; left: 64px; bottom: 31px; font: 700 36px/1.2 var(--sans); }""",
}


def cards() -> None:
    """Photograph the real homepage stage for the share images."""
    import functools
    import http.server
    import threading

    from playwright.sync_api import sync_playwright

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "website")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for size, style in CARDS.items():
                width, height = map(int, size.split("x"))
                page = browser.new_page(viewport={"width": width, "height": height}, reduced_motion="reduce")
                page.goto(f"http://127.0.0.1:{server.server_address[1]}/", wait_until="networkidle")
                page.add_style_tag(content=CARD_CSS + style)
                page.evaluate("""() => {
                    const name = document.createElement('p'); name.className = 'card-name'; name.textContent = 'ai-iconflow.com';
                    document.querySelector('.opening').append(name); return document.fonts.ready.then(() => null); }""")
                shot = page.screenshot()
                for folder in (ROOT / "website" / "assets" / "marketing", ROOT / "docs" / "assets" / "marketing"):
                    (folder / f"picture-day-{size}.png").write_bytes(shot)
                page.close()
            browser.close()
    finally:
        server.shutdown()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--layout-only", action="store_true", help="keep the sprites, rewrite CSS and markup")
    parser.add_argument("--cards", action="store_true", help="photograph the finished stage for the share images")
    args = parser.parse_args()
    if args.cards:
        cards()
        write_text(HOME, version_share_image(HOME.read_text(encoding="utf-8")))
        return 0
    if args.verify_only:
        problems = verify()
        for problem in problems:
            print(f"picture day: {problem}", file=sys.stderr)
        if not problems:
            print(f"picture day: {len(cast_ids())} sitters match their sources and native proofs")
        return bool(problems)
    if not args.layout_only:
        render()
    write_text(OUT / "photographer.svg", photographer())
    record = register()
    write_text(OUT / "cast.json", json.dumps(record, indent=2) + "\n")
    write_text(CSS, css())
    write_text(HOME, expected(HOME.read_text(encoding="utf-8"), record))
    print(f"picture day: {len(CAST)} sitters")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
