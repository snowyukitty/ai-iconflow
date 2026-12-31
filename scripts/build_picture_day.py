# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Build the homepage's class photo from the living archive.

The sitters are real: each one is an archive SVG with its background tile
lifted off and a die-cut rim put round it, and each face on the proof sheet is
that mark's own checked-in 16px PNG. Nothing is redrawn here.

    .venv\\Scripts\\python.exe scripts/build_picture_day.py            # needs Chromium
    .venv\\Scripts\\python.exe scripts/build_picture_day.py --verify-only

Writes ``website/assets/picture-day/``, ``website/picture-day-cast.css`` and
the blocks between the ``picture-day`` markers on the English homepage. Run
``scripts/build_i18n.py`` afterwards.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.site_chrome import write_text  # noqa: E402

SITE = ROOT / "website"
OUT = SITE / "assets" / "picture-day"
CSS = SITE / "picture-day-cast.css"
HOME = SITE / "index.html"
CATALOG = SITE / "assets" / "archive" / "catalog.json"
BACKDROP = ROOT / "docs" / "promo" / "picture-day" / "backdrop.html"
MARKS = {name: (f"<!-- picture-day:{name}:start -->", f"<!-- picture-day:{name}:end -->")
         for name in ("cast", "sheet")}
DARK_TILES = {"#191a20"}
SPRITE = 340                      # longest side in pixels; the largest sitter is 190 CSS px

# Wide stage 1600 x 720, tall stage 780 x 940. A row is (floor line, [(id, height)]).
WIDE = (1600, 720)
TALL = (780, 940)
ROWS = (
    (262, (290, 1310), (
        ("expanded-living-heart-sprout", 96), ("orchard-garden-mangosteen-keeper", 104),
        ("expanded-living-sand-bloom", 112), ("hidden-brand-shoebill-proof", 134),
        ("orchard-garden-artichoke-nest", 112), ("hidden-brand-leaf-ferry", 122),
        ("expanded-living-lantern-tail", 116), ("orchard-garden-pineapple-proof", 124),
        ("hidden-brand-beak-ledger", 128), ("orchard-garden-dragon-crown", 112))),
    (392, (262, 1338), (
        ("expanded-living-deep-canopy", 132), ("orchard-garden-radish-route", 132),
        ("hidden-brand-oven-keep", 128), ("organic-neko-chomp-orbit", 128),
        ("expanded-living-curator-crab", 118), ("living-care-otter-embrace-refined", 158),
        ("orchard-garden-strawberry-stitch", 124), ("expanded-living-grass-globe", 128),
        ("living-care-lop-heart", 142), ("orchard-garden-beet-thread", 128))),
    (528, (238, 1300), (
        ("living-care-acorn-mouse-refined", 132), ("hidden-brand-glass-pulse", 116),
        ("living-care-mender-cat-refined", 140), ("hidden-brand-scale-unfurl", 126),
        ("living-care-frill-friend-refined", 164), ("orchard-garden-pumpkin-clasp", 128),
        ("living-care-coral-beak", 142), ("expanded-living-velvet-hammock", 122),
        ("organic-neko-neko-in-the-fruit", 142), ("living-care-hoopoe-gift", 134))),
    (668, (300, 1130), (
        ("expanded-living-capybara-ferry", 138), ("hidden-brand-otter-proof", 126),
        ("organic-neko-taildraft-pounce", 138), ("", 150),
        ("living-care-wombat-home", 132), ("orchard-garden-pea-pod-parade", 116),
        ("hidden-brand-gharial-clasp", 122))),
)
PHOTOGRAPHER = "expanded-living-petal-haypile"
SHY = "hidden-brand-tapir-ford"          # stands outside the backdrop until the shutter goes
LATE = "canopy-cargo-strawberry-descent"  # arrives by parachute
# The tall stage keeps fewer sitters, five or so to a row.
TALL_ROWS = (
    (250, (96, 684), ("expanded-living-sand-bloom", "hidden-brand-shoebill-proof",
                      "orchard-garden-artichoke-nest", "orchard-garden-pineapple-proof",
                      "hidden-brand-beak-ledger")),
    (384, (74, 706), ("expanded-living-deep-canopy", "orchard-garden-radish-route",
                      "living-care-otter-embrace-refined", "orchard-garden-strawberry-stitch",
                      "living-care-lop-heart")),
    (522, (60, 720), ("living-care-acorn-mouse-refined", "living-care-mender-cat-refined",
                      "living-care-frill-friend-refined", "living-care-coral-beak",
                      "organic-neko-neko-in-the-fruit")),
    (662, (60, 720), ("expanded-living-capybara-ferry", "organic-neko-taildraft-pounce", "",
                      "hidden-brand-gharial-clasp")),
)


def esc(value: str) -> str:
    return html.escape(value, quote=True)


def entries() -> dict[str, dict]:
    return {e["id"]: e for e in json.loads(CATALOG.read_text(encoding="utf-8"))["entries"]}


def cast_ids() -> list[str]:
    ids = [who for _, _, row in ROWS for who, _ in row if who]
    return [*ids, SHY, LATE, PHOTOGRAPHER]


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


def render() -> dict[str, list[int]]:
    from PIL import Image
    from playwright.sync_api import sync_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    known, sizes = entries(), {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 800, "height": 800})
        for who in cast_ids():
            svg, tile = lift_tile((SITE / known[who]["svg"].lstrip("/")).read_text(encoding="utf-8"))
            image = cut_out(page, svg, tile)
            image.save(OUT / f"{who}.webp", quality=88, method=6)
            sizes[who] = list(image.size)
        page.set_viewport_size({"width": 1280, "height": 760})
        page.goto(BACKDROP.as_uri())
        cloth = Image.open(io.BytesIO(page.screenshot(omit_background=True)))
        cloth.save(OUT / "backdrop.webp", quality=74, method=6)
        browser.close()
    record = {"note": "Generated by scripts/build_picture_day.py", "sitters": {
        who: {"size": sizes[who], "source": known[who]["svg"], "source_sha256": digest(known[who]["svg"]),
              "sprite_sha256": hashlib.sha256((OUT / f"{who}.webp").read_bytes()).hexdigest()}
        for who in cast_ids()}}
    write_text(OUT / "cast.json", json.dumps(record, indent=1) + "\n")
    return sizes


def digest(path: str) -> str:
    return hashlib.sha256((SITE / path.lstrip("/")).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load_sizes() -> dict[str, list[int]]:
    return {k: v["size"] for k, v in json.loads((OUT / "cast.json").read_text(encoding="utf-8"))["sitters"].items()}


def seat(row, span, floor, sizes, seed):
    """Share the slack between neighbours, with a little human unevenness."""
    rng = random.Random(seed)
    widths = [height * (sizes[who][0] / sizes[who][1]) if who else height for who, height in row]
    gap = (span[1] - span[0] - sum(widths)) / max(1, len(row) - 1)
    x, seats = span[0], []
    for (who, height), width in zip(row, widths):
        seats.append((who, x, floor - height + rng.uniform(-5, 5), width, height))
        x += width + gap
    return seats


def layout(sizes):
    heights = {who: height for _, _, row in ROWS for who, height in row}
    wide, tall = {}, {}
    for n, (floor, span, row) in enumerate(ROWS):
        for who, *box in seat(row, span, floor, sizes, n):
            wide[who or PHOTOGRAPHER] = (*box, n)
    for n, (floor, span, row) in enumerate(TALL_ROWS):
        for who, *box in seat([(w, heights[w] * .96) for w in row], span, floor, sizes, n + 9):
            tall[who or PHOTOGRAPHER] = (*box, n)

    def fit(who, height, x, floor, depth):
        width = height * sizes[who][0] / sizes[who][1]
        return x, floor - height, width, height, depth
    wide[SHY] = fit(SHY, 116, 34, 92, 0)      # still hiding, on top of the lamp
    tall[SHY] = fit(SHY, 112, 640, 690, 3)
    wide[LATE] = fit(LATE, 168, 1150, 176, 0)
    tall[LATE] = fit(LATE, 128, 318, 142, 0)
    # The photographer's seat keeps its box; the sprite is wider than its slot.
    for stage, height in ((wide, 142), (tall, 134)):
        x, y, width, h, depth = stage[PHOTOGRAPHER]
        real = height * sizes[PHOTOGRAPHER][0] / sizes[PHOTOGRAPHER][1]
        stage[PHOTOGRAPHER] = (x + (width - real) / 2, y + h - height, real, height, depth)
    return wide, tall


def arrivals(wide, tall, sizes):
    """Where the three latecomers are before the shutter goes: x, floor line."""
    def at(who, stage, x, y):
        _, _, width, height, depth = stage[who]
        return x, y, width, height, depth
    before = ({PHOTOGRAPHER: at(PHOTOGRAPHER, wide, 1296, 222), SHY: at(SHY, wide, 30, 436),
               LATE: at(LATE, wide, 1150, -20)},
              {PHOTOGRAPHER: at(PHOTOGRAPHER, tall, 6, 764), SHY: at(SHY, tall, 664, 780),
               LATE: at(LATE, tall, 318, -40)})
    return before


def css(sizes) -> str:
    wide, tall = layout(sizes)

    def rule(who, box, stage, when=""):
        x, y, width, height, _ = box
        return (f"{when}#s-{who}{{left:{x / stage[0]:.2%};top:{y / stage[1]:.2%};width:{width / stage[0]:.2%};"
                f"height:{height / stage[1]:.2%}}}")
    lines = ["/* Generated by scripts/build_picture_day.py. Do not edit. */"]
    before = arrivals(wide, tall, sizes)
    away = ".stage:not(.is-shot) "
    lines += [rule(who, wide[who], WIDE) for who in wide]
    lines += [rule(who, box, WIDE, away) for who, box in before[0].items()]
    lines.append("@media (max-width:900px){")
    lines += [rule(who, tall[who], TALL) for who in tall]
    lines += [rule(who, box, TALL, away) for who, box in before[1].items()]
    lines += [f"#s-{who}{{display:none}}" for who in wide if who not in tall]
    lines.append("}")
    return "\n".join(lines) + "\n"


def cast_html(sizes) -> str:
    wide, _ = layout(sizes)
    rows = {}
    for who, box in wide.items():
        rows.setdefault(box[4], []).append((who, box))
    parts = []
    for depth in sorted(rows):
        parts.append(f'<div class="bench bench-{depth}"></div>')
        for who, _ in rows[depth]:
            role = {PHOTOGRAPHER: " data-photographer", SHY: " data-shy", LATE: " data-late"}.get(who, "")
            width, height = sizes[who]
            parts.append(
                f'<span class="sitter" id="s-{who}" data-sitter="{who}"{role}><img src="/assets/picture-day/{who}.webp" '
                f'width="{width}" height="{height}" alt="" decoding="async"></span>')
    return "\n".join(parts)


def sheet_html(sizes) -> str:
    known = entries()
    order = [who for _, _, row in ROWS for who, _ in row]
    order = [who or PHOTOGRAPHER for who in order] + [SHY, LATE]
    return "\n".join(
        f'<button type="button" class="face" data-face="{who}" aria-pressed="false" aria-label="{esc(known[who]["name"])}">'
        f'<img src="{known[who]["proof16"]}" width="16" height="16" alt=""></button>' for who in order)


def splice(text: str, name: str, body: str) -> str:
    start, end = MARKS[name]
    if start not in text or end not in text:
        raise SystemExit(f"homepage has no {name} marker")
    return text.split(start, 1)[0] + start + "\n" + body + "\n" + end + text.split(end, 1)[1]


def expected(text: str, sizes) -> str:
    return splice(splice(text, "cast", cast_html(sizes)), "sheet", sheet_html(sizes))


def verify() -> list[str]:
    problems, record = [], json.loads((OUT / "cast.json").read_text(encoding="utf-8"))["sitters"]
    if list(record) != cast_ids():
        problems.append("the cast list changed; rebuild the sprites")
        return problems
    for who, entry in record.items():
        if digest(entry["source"]) != entry["source_sha256"]:
            problems.append(f"{who}: the archive SVG changed since its cut-out was made")
        if hashlib.sha256((OUT / f"{who}.webp").read_bytes()).hexdigest() != entry["sprite_sha256"]:
            problems.append(f"{who}: the cut-out was edited by hand")
    sizes = load_sizes()
    if CSS.read_text(encoding="utf-8") != css(sizes):
        problems.append("picture-day-cast.css is stale")
    text = HOME.read_text(encoding="utf-8")
    if expected(text, sizes) != text:
        problems.append("the homepage cast or proof sheet is stale")
    return problems


CARD_CSS = """
html { scroll-behavior: auto !important; }
.site-header, .skip-link, .opening-side, main > :not(.opening) { display: none !important; }
.opening { position: relative; height: 100vh; padding: 0 !important; margin: 0; overflow: hidden; border: 0 !important; }
.opening-copy { position: static !important; }
.opening h1 { padding: 0; }
"""
CARDS = {
    "1200x630": """
      .opening h1 { position: absolute; z-index: 9; left: 48px; top: 34px; margin: 0; font-size: 60px !important; white-space: nowrap; line-height: 1.05; }
      .opening h1 br { display: none; }
      .studio { position: absolute !important; inset: auto 0 0 !important; width: 1200px; margin: 0 !important; transform: translateY(26px); }
      .card-name { position: absolute; z-index: 9; right: 48px; top: 22px; font: 700 28px/1.2 var(--sans); }""",
    "1080x1080": """
      .opening h1 { position: absolute; z-index: 9; left: 60px; top: 60px; margin: 0; font-size: 122px !important; line-height: 1.04; }
      .studio { position: absolute !important; inset: auto 0 0 !important; width: 1200px; margin: 0 0 0 -112px !important; }
      .card-name { position: absolute; z-index: 9; left: 64px; top: 338px; font: 700 36px/1.2 var(--sans); }""",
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
        return 0
    if args.verify_only:
        problems = verify()
        for problem in problems:
            print(f"picture day: {problem}", file=sys.stderr)
        if not problems:
            print(f"picture day: {len(cast_ids())} sitters match their archive sources")
        return bool(problems)
    sizes = load_sizes() if args.layout_only else render()
    write_text(CSS, css(sizes))
    write_text(HOME, expected(HOME.read_text(encoding="utf-8"), sizes))
    print(f"picture day: {len(sizes)} sitters")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
