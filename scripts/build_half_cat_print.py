# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Make the large print of Half Cat: real wax on one side, a hundred icons on the other.

    uv run --no-project --with numpy --with pillow python scripts/build_half_cat_print.py

The drawing is brand/master.svg and nothing else. At 4096 pixels one cell of the cat
is 192 pixels wide, which is room for a whole 16px icon, twelve pixels to each of its
own. The cat's half has 98 cells. The white of its eye holds the cat. The other 97,
and three pixels that are late, hold the gallery's hundred.

The crayon follows the mark's own strokes. Wax only reaches the high parts of the
paper, and where strokes cross it gets thick enough to catch the light.

Writes print-4096.webp, print-1536.webp and print.json to website/half-cat/media, and a
PNG of the whole sheet to work/half-cat-print. The masks come from
scripts/build_half_cat_print.py --masks, run with the project's own interpreter.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PAGE = ROOT / "website" / "half-cat" / "media"
WORK = ROOT / "work" / "half-cat-print"
SIDE, SCALE, LEFT, TOP = 4096, 3, 512, 620
CELL, DOT = 64 * SCALE, 4 * SCALE
#: Three pixels that missed the photograph: left edge, top edge and tilt, in mark units.
LATE = ((1058, 92, 9), (1096, 262, -14), (990, -108, 21))
PAPER = (255, 226, 148)


def masks() -> None:
    """Flat alpha masks of the drawn parts, from the browser that renders the mark."""
    from iconflow.rasterize import Rasterizer
    source = (ROOT / "brand" / "master.svg").read_text(encoding="utf-8")
    outline = re.search(r'id="iconflow-outline"[^>]* d="([^"]+)"', source)[1]
    edge = re.search(r'<clipPath id="crayon-edge">\s*<path d="([^"]+)"', source)[1]
    wink, rest = re.search(r'<g id="iconflow-wink">(.*?)</g>(.*?)</g>', source, re.S).groups()
    parts = [p for p in re.findall(r"<path [^>]+/>", rest)]
    layers = {"outline": f'<path d="{outline}"/>', "body": f'<path d="{edge}"/>',
              "milk": parts[0], "tongue": parts[1], "shine": parts[2], "ink": wink + parts[3] + parts[4]}
    WORK.mkdir(parents=True, exist_ok=True)
    size = 1024 * SCALE
    with Rasterizer() as rasterizer:
        for name, drawing in layers.items():
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
                   f'viewBox="0 0 1024 1024">{drawing}</svg>')
            image = Image.open(io.BytesIO(rasterizer.render(svg, size)))
            image.getchannel("A").save(WORK / f"{name}.png")
    print(f"half cat print: {len(layers)} masks")


def fingerprint() -> str:
    """Everything the print is made from: the mark and the gallery's 16px files."""
    gallery = ROOT / "website" / "assets" / "gallery"
    digest = hashlib.sha256((ROOT / "brand" / "master.svg").read_text(encoding="utf-8").encode())
    cases = json.loads((gallery / "catalog.json").read_text(encoding="utf-8"))["cases"]
    for case in cases:
        digest.update(case["id"].encode() + (gallery / case["id"] / "16.png").read_bytes())
    return digest.hexdigest()


def noise(np, rng, shape, step):
    """Smooth noise from 0 to 1 whose bumps are about ``step`` pixels wide."""
    small = rng.random((int(shape[0] / step) + 3, int(shape[1] / step) + 3)) * 255
    image = Image.fromarray(small.astype("uint8")).resize(
        (int(small.shape[1] * step), int(small.shape[0] * step)), Image.BICUBIC)
    return np.asarray(image, dtype="float32")[:shape[0], :shape[1]] / 255


def tooth(np, rng, shape):
    """Cold-pressed paper: pits of two sizes and a few long fibres, evened out to 0..1."""
    field = .40 * noise(np, rng, shape, 6.1) + .40 * noise(np, rng, shape, 3.2) + .20 * noise(np, rng, shape, 23)
    low, high = np.percentile(field, (1, 99))
    return np.clip((field - low) / (high - low), 0, 1)


def smooth(np, low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def strokes() -> list[tuple]:
    """(colour, width, [x, y, cx, cy, dx, dy]) for every line of the mark's scribble."""
    from scripts.build_half_cat import MASTER
    group = re.search(r'<g id="iconflow-crayon"[^>]*>(.*?)</g>', MASTER.read_text(encoding="utf-8"), re.S)[1]
    found = []
    for colour, width, path in re.findall(r'stroke="(#\w+)" stroke-width="(\d+)"[^>]* d="([^"]+)"', group):
        for line in re.findall(r"M(-?\d+) (-?\d+)q(-?\d+) (-?\d+) (-?\d+) (-?\d+)", path):
            found.append((colour, int(width), [float(n) for n in line]))
    return found


def rgb(np, colour):
    return np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)], dtype="float32")


def crayon(np, rng, base, grain):
    """Lay the strokes one by one. Returns colour and the height of the wax."""
    size = base.shape[0]
    colour, wax = base.copy(), np.zeros(base.shape[:2], dtype="float32")
    for tint, width, (x, y, cx, cy, dx, dy) in strokes():
        points = np.linspace(0, 1, 26)[:, None]
        start, bend, end = np.array([x, y]), np.array([x + cx, y + cy]), np.array([x + dx, y + dy])
        curve = ((1 - points) ** 2 * start + 2 * points * (1 - points) * bend + points ** 2 * end) * SCALE
        half = width * SCALE / 2 * rng.uniform(.92, 1.16)
        x0, y0 = (np.floor(curve.min(0) - half - 4)).astype(int).clip(0, size)
        x1, y1 = (np.ceil(curve.max(0) + half + 4)).astype(int).clip(0, size)
        x1 = min(x1, 528 * SCALE)
        if x1 <= x0 or y1 <= y0:
            continue
        gy, gx = np.mgrid[y0:y1, x0:x1].astype("float32")
        near = np.full(gx.shape, 1e9, dtype="float32")
        along, side = np.zeros_like(near), np.zeros_like(near)
        for index in range(len(curve) - 1):
            a, b = curve[index], curve[index + 1]
            ab = b - a
            length = float(np.hypot(*ab)) or 1.0
            t = np.clip(((gx - a[0]) * ab[0] + (gy - a[1]) * ab[1]) / length ** 2, 0, 1)
            away = np.hypot(gx - a[0] - t * ab[0], gy - a[1] - t * ab[1])
            closer = away < near
            near[closer] = away[closer]
            along[closer] = (index + t[closer]) / (len(curve) - 1)
            side[closer] = (((gx - a[0]) * -ab[1] + (gy - a[1]) * ab[0]) / length)[closer]
        reach = near / half
        # Ridges left by the worn tip run the length of the line.
        ridges = np.interp(side / half, np.linspace(-1.1, 1.1, 34), rng.random(34)).astype("float32")
        press = .80 + .20 * np.sin(np.pi * np.clip(along * 1.06, 0, 1)) - .22 * smooth(np, .72, 1, along)
        load = .86 * press * (1 - .30 * reach ** 3) + .34 * (ridges - .5) - .9 * smooth(np, .84, 1.05, reach)
        paper = grain[y0:y1, x0:x1] + .20 * wax[y0:y1, x0:x1]
        cover = smooth(np, 1 - load - .08, 1 - load + .13, paper) * (reach < 1.06)
        pigment = rgb(np, tint) * (1 + .07 * (ridges - .5) + .05 * rng.uniform(-1, 1))[..., None]
        amount = (cover * .93)[..., None]
        colour[y0:y1, x0:x1] = colour[y0:y1, x0:x1] * (1 - amount) + pigment * amount
        wax[y0:y1, x0:x1] = np.clip(wax[y0:y1, x0:x1] * (1 - .35 * cover) + cover * (.55 + .35 * ridges), 0, 1.6)
    return colour, wax


def relief(np, height, strength):
    """Light from the upper left on a height field: about -1 in shade to 1 on a crest."""
    dy, dx = np.gradient(height)
    return np.clip(-(dx + dy) * strength, -1, 1)


def icons():
    """(id, title, 16px picture) in gallery order."""
    gallery = ROOT / "website" / "assets" / "gallery"
    cases = json.loads((gallery / "catalog.json").read_text(encoding="utf-8"))["cases"]
    return [(c["id"], c["title"], Image.open(gallery / c["id"] / "16.png").convert("RGBA")) for c in cases]


def seat(np, cells):
    """One icon to a cell. Bright and dark cells choose first; the rest sit in gallery order."""
    waiting = icons()

    def average(picture):
        data = np.asarray(picture, dtype="float32")
        alpha = data[..., 3:] / 255
        return (data[..., :3] * alpha).sum((0, 1)) / max(alpha.sum(), 1)

    means = {key: average(picture) for key, _, picture in waiting}
    blue = {"#2F5FE8", "#5C8CFF", "#2650CC", "#1C3FB5"}
    seats = {}
    for place, colour in cells:
        if colour not in blue and colour != "#FFFFFF":
            best = min(waiting, key=lambda icon: float(np.abs(means[icon[0]] - rgb(np, colour)).sum()))
            waiting.remove(best)
            seats[place] = best
    for place, colour in cells:
        if colour in blue:
            seats[place] = waiting.pop(0)
    return seats


def tile(np, colour, picture, light_share=.42, hue_share=.36):
    """A flat cell with an icon in it, near enough to the cell's own colour to hide from afar."""
    base = rgb(np, colour)
    data = np.asarray(picture, dtype="float32")
    alpha = data[..., 3:] / 255
    ink = data[..., :3]
    light = ink @ np.array([.299, .587, .114], dtype="float32")
    own = float(base @ np.array([.299, .587, .114], dtype="float32"))
    shifted = np.clip(base + (light - own)[..., None] * light_share + (ink - light[..., None]) * hue_share, 0, 255)
    mixed = base + (shifted - base) * alpha
    return np.repeat(np.repeat(mixed, DOT, 0), DOT, 1)


def paint():
    import numpy as np
    from scripts.build_half_cat import LETTERS, rows
    rng = np.random.default_rng(16)
    size = 1024 * SCALE
    mask = {p.stem: np.asarray(Image.open(p), dtype="float32") / 255 for p in WORK.glob("*.png")
            if p.stem in ("outline", "body", "milk", "tongue", "shine", "ink")}
    if len(mask) != 6:
        raise SystemExit("run --masks with the project's interpreter first")

    grain = tooth(np, rng, (SIDE, SIDE))
    sheet = np.ones((SIDE, SIDE, 3), dtype="float32") * np.array(PAPER, dtype="float32")
    sheet *= (1 + .020 * relief(np, grain, 9) + .012 * (noise(np, rng, (SIDE, SIDE), 420) - .5))[..., None]
    near = grain[TOP:TOP + size, LEFT:LEFT + size] if TOP + size <= SIDE else None
    if near is None:
        near = np.pad(grain[TOP:, LEFT:LEFT + size], ((0, size - (SIDE - TOP)), (0, 0)), mode="reflect")

    # The crayon half: wax, then ink and gouache that also feel the paper.
    ground = np.ones((size, size, 3), dtype="float32") * rgb(np, "#FFC78F")
    ground *= (1 + .03 * relief(np, near, 9))[..., None]
    face, wax = crayon(np, rng, ground, near)
    shine = relief(np, np.asarray(Image.fromarray((np.clip(wax / 1.6, 0, 1) * 255).astype("uint8")).filter(
        ImageFilter.GaussianBlur(2.4)), dtype="float32") / 255 + .05 * near, 7)
    face += np.where(shine > 0, shine * 30, shine * 20)[..., None]

    slow = noise(np, rng, (size, size), 34)

    def dry(name, loss=.34, soft=2.2):
        """An edge that breaks up on the paper; solid a few pixels in."""
        flat = Image.fromarray((mask[name] * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(soft * 2))
        inside = np.asarray(flat, dtype="float32") / 255
        return smooth(np, .46, .60, inside + ((.35 * near + .65 * slow) - .5) * loss * (1 - np.abs(2 * inside - 1)) + (near - .5) * .05)

    def lay(picture, cover, colour, mottle=.05):
        tone = rgb(np, colour) * (1 + mottle * (noise(np, rng, (size, size), 26) - .5) + .05 * relief(np, near, 8))[..., None]
        return picture * (1 - cover[..., None]) + tone * cover[..., None]

    solid = dry("outline")
    picture = lay(face, np.ones_like(solid), "#1A1F4D", .25)
    body = dry("body", .5)
    picture = picture * (1 - body[..., None]) + face * body[..., None]
    for name, colour in (("milk", "#FFF3E0"), ("tongue", "#FF3D6E"), ("shine", "#FF7A9C"), ("ink", "#1A1F4D")):
        picture = lay(picture, dry(name), colour, .25 if name == "ink" else .06)
    solid[:, 524 * SCALE:] = 0

    # The pixel half sits on the paper, so it has a shadow. The crayon is in the paper and has none.
    grid = rows()
    colours = {letter: colour for colour, letter in LETTERS.items()}
    cells = [((column, row), colours[letter]) for row, line in enumerate(grid)
             for column, letter in enumerate(line) if letter != "."]
    seats = seat(np, cells + [(("late", index), "#2F5FE8") for index in range(len(LATE))])
    cat = Image.open(ROOT / "website" / "assets" / "proof" / "icon-16.png").convert("RGBA")
    found, pixels, here = [], np.zeros((size, size, 3), dtype="float32"), np.zeros((size, size), dtype="float32")
    for place, colour in cells:
        key, title, art = ("half-cat", "Half Cat", cat) if colour == "#FFFFFF" else seats[place]
        x, y = (512 + place[0] * 64) * SCALE, place[1] * 64 * SCALE
        pixels[y:y + CELL, x:x + CELL] = tile(np, colour, art, *((.50, .75) if key == "half-cat" else ()))
        here[y:y + CELL, x:x + CELL] = 1
        found.append({"x": LEFT + x, "y": TOP + y, "id": key, "title": title})

    canvas = sheet
    def place(layer, cover, x, y):
        h, w = cover.shape
        h, w = min(h, SIDE - y), min(w, SIDE - x)
        part = canvas[y:y + h, x:x + w]
        canvas[y:y + h, x:x + w] = part * (1 - cover[:h, :w, None]) + layer[:h, :w] * cover[:h, :w, None]

    place(picture, solid, LEFT, TOP)
    shade = Image.new("L", (SIDE, SIDE))
    shade.paste(Image.fromarray((here * 255).astype("uint8")), (LEFT + 16, TOP + 26))
    loose = []
    for index, (x, y, turn) in enumerate(LATE):
        key, title, art = seats["late", index]
        flat = Image.fromarray(tile(np, "#2F5FE8", art, .62, .62).astype("uint8")).convert("RGBA")
        turned = flat.rotate(turn, Image.BICUBIC, expand=True)
        px, py = LEFT + x * SCALE, TOP + y * SCALE
        loose.append((turned, px, py))
        drop = 46 + 18 * index
        shade.paste(Image.new("L", turned.size, 190), (px + drop // 2, py + drop), turned.getchannel("A"))
        found.append({"x": px + (turned.width - CELL) // 2, "y": py + (turned.height - CELL) // 2, "id": key, "title": title})
    soft = np.asarray(shade.filter(ImageFilter.GaussianBlur(20)), dtype="float32") / 255
    seam = np.ones(SIDE, dtype="float32")
    seam[:LEFT + 512 * SCALE] = np.clip(1 - (LEFT + 512 * SCALE - np.arange(LEFT + 512 * SCALE)) / 40, 0, 1)
    canvas *= 1 - (soft * seam[None] * .42)[..., None] * np.array([.55, .78, 1.0], dtype="float32")
    place(pixels, here, LEFT, TOP)
    image = Image.fromarray(np.clip(canvas, 0, 255).astype("uint8"))
    for turned, px, py in loose:
        image.paste(turned, (px, py), turned)
    return image, found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--masks", action="store_true")
    args = parser.parse_args()
    if args.masks:
        masks()
        return 0
    image, found = paint()
    WORK.mkdir(parents=True, exist_ok=True)
    PAGE.mkdir(parents=True, exist_ok=True)
    image.save(WORK / "half-cat-4096.png")
    image.save(PAGE / "print-4096.webp", quality=92, method=4)
    image.resize((1536, 1536), Image.LANCZOS).save(PAGE / "print-1536.webp", quality=86, method=4)
    lines = ",\n".join("  " + json.dumps(item, ensure_ascii=False) for item in found)
    (PAGE / "print.json").write_text(f'{{"source": "{fingerprint()}", "size": {SIDE}, "cell": {CELL}, "icons": [\n{lines}\n]}}\n',
                                     encoding="utf-8", newline="\n")
    print(f"half cat print: {image.size}, {len({f['id'] for f in found})} icons")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
