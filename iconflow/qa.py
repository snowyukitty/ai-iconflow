# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Automated, fast sanity checks. These catch the failure modes that AI-authored
SVG icons most often hit; they do NOT replace the agent's visual review of the
contact sheet. Returns a list of human-readable warnings (empty == clean).

Every warning is a :class:`Finding`: a plain ``str`` for human output that also
carries the stable machine ``code`` published in ``docs/AGENT_CONTRACT.md``.
"""
from __future__ import annotations

import hashlib
import io
import math
import re
from collections import deque
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

from . import assemble, ladder, neighbours, shapefield
from .findings import Finding
from .rasterize import Rasterizer, load_svg

__all__ = [
    "Finding", "check", "maskable_identity_findings", "neighbourhood_audit",
    "tray_template_warnings", "warning_code",
]


# Fallback classification for warnings that arrive as plain strings (for
# example from an older receipt or a mocked check). First match wins.
_CODE_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"^SVG (?:contains|references)", "svg-safety"),
    (r"^SVG uses a live <text>", "distinctiveness-text"),
    (r"^SVG has no viewBox|^viewBox is not square", "viewbox"),
    (r"^stroke-width=", "stroke-floor"),
    (r"^At 16px the mark", "coverage-16"),
    (r"^Low contrast on", "contrast"),
    (r"^Final maskable asset audit", "maskable-detail"),
    (r"^The linked maskable source is not the same mark", "maskable-drift"),
    (r"^The macOS tray template keeps none", "tray-template-featureless"),
    (r"tray template cannot be derived", "tray-template-underivable"),
    (r"^At 16px this mark is the same shape as", "neighbour-collision"),
    (r"^At 16px this mark (?:reads as|sits within)", "neighbour-familiar"),
    (r"previous marks sit within the collision radius", "neighbour-house-rut"),
    (r"^iOS dark icon: .* paints almost nothing", "ios-dark-empty"),
    (r"^iOS dark icon: only", "ios-dark-contrast"),
    (r"^iOS tinted icon: .* become the same grey", "ios-tinted-merge"),
    (r"^iOS tinted icon:", "ios-tinted-faint"),
    (r"^iOS app icon cannot be built", "ios-underivable"),
)


def warning_code(warning: str) -> str:
    """Return the stable machine code for a warning message."""
    code = getattr(warning, "code", None)
    if code:
        return str(code)
    for pattern, known in _CODE_PATTERNS:
        if re.search(pattern, warning):
            return known
    return "qa-warning"


_VIEWBOX_RE = re.compile(
    r'viewBox\s*=\s*["\']\s*[-\d.]+\s+[-\d.]+\s+([\d.]+)\s+([\d.]+)\s*["\']',
    re.I,
)
_SVG_SPACE = " \t\n\r\f"
_FLT_MAX_EXPONENT10 = 38


def _f32(number: float) -> float:
    """``number`` rounded to a C ``float``; past its range, an infinity."""
    import struct

    try:
        return struct.unpack("<f", struct.pack("<f", number))[0]
    except OverflowError:
        return math.copysign(math.inf, number)


def _blink_number(value: str, position: int) -> tuple[float, int] | None:
    """One number as Blink's ``GenericParseNumber`` reads it, and where it ends.

    A line-by-line port, because the result must be Chromium's own (F7-01,
    F8-01): the integer part is summed right to left and the fraction left to
    right, every step rounded to a 32-bit float; an exponent above 38 is
    refused before it is applied; an infinite result is refused.
    """
    end = len(value)
    ptr = position
    sign = 1.0
    if ptr < end and value[ptr] == "+":
        ptr += 1
    elif ptr < end and value[ptr] == "-":
        ptr += 1
        sign = -1.0
    if ptr == end or (not value[ptr].isdigit() and value[ptr] != "."):
        return None
    digits_start = ptr
    while ptr < end and "0" <= value[ptr] <= "9":
        ptr += 1
    integer = 0.0
    if ptr != digits_start:
        multiplier = 1.0
        scan = ptr
        while scan > digits_start:
            scan -= 1
            integer = _f32(integer + _f32(multiplier * (ord(value[scan]) - 48)))
            multiplier = _f32(multiplier * 10)
        if not math.isfinite(integer):
            return None
    decimal = 0.0
    if ptr < end and value[ptr] == ".":
        ptr += 1
        if ptr >= end or not "0" <= value[ptr] <= "9":
            return None
        fraction = 1.0
        tenth = _f32(0.1)
        while ptr < end and "0" <= value[ptr] <= "9":
            fraction = _f32(fraction * tenth)
            decimal = _f32(decimal + _f32((ord(value[ptr]) - 48) * fraction))
            ptr += 1
    number = _f32(_f32(integer + decimal) * sign)
    if ptr + 1 < end and value[ptr] in "eE" and value[ptr + 1] not in "xm":
        ptr += 1
        negative = False
        if value[ptr] == "+":
            ptr += 1
        elif value[ptr] == "-":
            ptr += 1
            negative = True
        if ptr >= end or not "0" <= value[ptr] <= "9":
            return None
        exponent = 0.0
        while ptr < end and "0" <= value[ptr] <= "9":
            exponent = _f32(_f32(exponent * 10) + (ord(value[ptr]) - 48))
            ptr += 1
        if negative:
            exponent = -exponent
        if exponent > _FLT_MAX_EXPONENT10:
            return None
        if exponent:
            # std::pow on the float itself, as Blink does: an exponent that
            # overflowed to -inf scales to 0, never an error (F9-01).
            number = _f32(number * _f32(10.0 ** exponent))
    if not math.isfinite(number):
        return None
    return number, ptr


def _viewbox_numbers(value: str) -> list[float] | None:
    """Four numbers, parsed and separated as Blink's ``SVGRect::Parse`` does, or None.

    Between numbers: optional spaces, at most one comma — or nothing at all
    when the next number starts with its own sign (``0 0 24+24``). Anything
    left over, or a number Blink refuses, makes the value unusable (F6-02).
    """
    numbers: list[float] = []
    position = len(value) - len(value.lstrip(_SVG_SPACE))
    while len(numbers) < 4:
        parsed = _blink_number(value, position)
        if parsed is None:
            return None
        number, position = parsed
        numbers.append(number)
        while position < len(value) and value[position] in _SVG_SPACE:
            position += 1
        if position < len(value) and value[position] == "," and len(numbers) < 4:
            position += 1
            while position < len(value) and value[position] in _SVG_SPACE:
                position += 1
    return numbers if position == len(value) else None


def _root_viewbox(text: str) -> tuple[str | None, tuple[float, float] | None]:
    """The root element's ``viewBox`` as written, and its width and height.

    Read from the root, the way the renderer reads it: a nested element's
    viewBox is not the icon's, and SVG numbers may be comma-separated or use
    an exponent (PF10). The SVG is rendered inline in HTML, whose parser
    accepts the attribute name in any case, so ``viewbox`` counts (IR07).
    ``(None, None)``: no viewBox; ``(value, None)``: one Chromium cannot use.
    """
    import xml.etree.ElementTree as ET

    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        # Not reached for validated sources; keep the 0.10 reading.
        match = _VIEWBOX_RE.search(text)
        if match is None:
            return (None, None) if not re.search(r"\bviewBox\s*=", text, re.I) else ("", None)
        return match.group(0), (float(match.group(1)), float(match.group(2)))
    value = next((item for name, item in root.attrib.items() if name.lower() == "viewbox"), None)
    if value is None:
        return None, None
    numbers = _viewbox_numbers(value)
    if numbers is None:
        return value, None
    width, height = numbers[2], numbers[3]
    if width <= 0 or height <= 0:
        return value, None
    return value, (width, height)
_STROKE_WIDTH_RE = re.compile(
    r'(?:stroke-width\s*=\s*["\']([\d.]+)|stroke-width\s*:\s*([\d.]+))',
    re.I,
)
# An optional namespace prefix (``<s:script xmlns:s="...svg">``) is still the
# element: the browser resolves the namespace, so the check must too.
_ACTIVE_ELEMENT_RE = re.compile(
    r"<(?:[\w.-]+:)?(?:script|iframe|object|embed|audio|video|foreignObject|animate"
    r"|animateMotion|animateTransform|set)\b",
    re.I,
)
_EVENT_HANDLER_RE = re.compile(r"\s+(?:[\w.-]+:)?on[a-z]+\s*=", re.I)
_EXTERNAL_ATTR_RE = re.compile(
    r"\b(?:href|src)\s*=\s*([\"'])(?!\s*(?:#|data:|blob:))[^\"']+\1",
    re.I,
)
_CSS_URL_RE = re.compile(r"url\(\s*([^)]+?)\s*\)", re.I)
_CSS_IMPORT_RE = re.compile(
    r"@import\s+(?:url\(\s*)?[\"']?(?!data:|blob:|#)([^\s\"') ;]+)", re.I
)
# A live <text>/<tspan> glyph is almost always a typed-letter monogram — the
# laziest and least distinctive icon (the "monogram trap", see docs/CONCEPTING.md)
# — and it also renders via the build machine's fonts, so it is non-deterministic.
# This is the ONE distinctiveness signal that is mechanically safe: empirically, a
# path-DRAWN letter (e.g. an "H") is raster-indistinguishable from a good abstract
# mark (e.g. a route node), so path monograms are left to the human name-the-thing
# gate; only live text is flagged here.
_LIVE_TEXT_RE = re.compile(r"<text[\s>]|<tspan[\s>]", re.I)


_ACTIVE_LOCAL_NAMES = {
    "script", "foreignobject", "iframe", "object", "embed", "audio", "video",
    "animate", "animatemotion", "animatetransform", "set", "handler", "listener",
}


def _parsed_active_content(svg_text: str) -> str | None:
    """Active content found by namespace, not by spelling: "element", "handler", or None.

    A prefix may use any XML name character (``s·:script``), so no pattern over
    the raw text can be complete; the parsed tree names every element by its
    local name. Text that does not parse is left to the renderer's own
    validation and the patterns above.
    """
    import xml.etree.ElementTree as ET

    if "<" not in svg_text:
        return None
    try:
        root = ET.fromstring(re.sub(r"^\s*<\?xml[^>]*\?>", "", svg_text))
    except ET.ParseError:
        return None
    for element in root.iter():
        if not isinstance(element.tag, str):
            continue
        if element.tag.rsplit("}", 1)[-1].lower() in _ACTIVE_LOCAL_NAMES:
            return "element"
        if any(key.rsplit("}", 1)[-1].lower().startswith("on") for key in element.attrib):
            return "handler"
    return None


def _renderer_safety_warnings(svg_text: str) -> list[Finding]:
    """Explain content that the deterministic renderer intentionally disables."""
    warnings: list[Finding] = []
    if _ACTIVE_ELEMENT_RE.search(svg_text) or _parsed_active_content(svg_text) == "element":
        warnings.append(Finding(
            "svg-safety",
            "SVG contains script, embedded active content, or animation; "
            "IconFlow disables it for safe deterministic rendering.",
        ))
    elif _EVENT_HANDLER_RE.search(svg_text) or _parsed_active_content(svg_text) == "handler":
        warnings.append(Finding(
            "svg-safety",
            "SVG contains event-handler JavaScript; IconFlow disables it for safe rendering.",
        ))
    css_urls = (
        value.strip().strip("\"'").strip().lower()
        for value in _CSS_URL_RE.findall(svg_text)
    )
    external_css = any(
        value and not value.startswith(("#", "data:", "blob:"))
        for value in css_urls
    )
    if _EXTERNAL_ATTR_RE.search(svg_text) or external_css or _CSS_IMPORT_RE.search(svg_text):
        warnings.append(Finding(
            "svg-safety",
            "SVG references an external resource; IconFlow blocks all network/file "
            "resources. Inline it (data URI or SVG definition) before shipping.",
        ))
    return warnings


def _distinctiveness_warnings(svg_text: str) -> list[Finding]:
    """Flag the mechanically-detectable form of the monogram trap (gating).

    ``check`` adds these to its warnings, so they gate like any other (PF11);
    the word that matters is *mechanically*: only a live ``<text>`` is caught.

    A live ``<text>`` glyph is a typed-letter monogram — the most common way an
    AI icon is legible yet generic. The deeper distinctiveness call (a path-drawn
    letter, a generic silhouette) is not mechanically separable from good marks,
    so it stays with the human name-the-thing gate in the review rubric.
    """
    warnings: list[Finding] = []
    if _LIVE_TEXT_RE.search(svg_text):
        warnings.append(Finding(
            "distinctiveness-text",
            "SVG uses a live <text>/<tspan> glyph. A bare letter on a tile is the "
            "monogram trap — legible but low on distinctiveness (see "
            "docs/CONCEPTING.md 'Distinctiveness = specificity') — and live text "
            "renders via the build machine's fonts, so it is non-deterministic. "
            "Fuse the letter into an object (fado's plate-F) or use a specific "
            "object silhouette; if the letterform is intentional, convert it to a "
            "<path>.",
        ))
    return warnings


def _pixels(im: Image.Image):
    if hasattr(im, "get_flattened_data"):
        return im.get_flattened_data()
    return im.getdata()


def _alpha_coverage(im: Image.Image) -> float:
    a = im.getchannel("A")
    px = list(_pixels(a))
    return sum(1 for v in px if v > 16) / len(px)


def _corners_opaque(im: Image.Image, thresh: int = 200) -> bool:
    """True if all four extreme corner pixels are (near-)opaque, i.e. the artwork
    is a hard square reaching the corners. Any rounded container (squircle /
    rounded-rect) leaves the very corner pixel transparent — even a small radius
    at 16px — so this returns False for app-icon style backgrounds, letting us
    skip the safe-area warning for those."""
    w, h = im.size
    a = im.getchannel("A")
    pts = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
    return all(a.getpixel(p) >= thresh for p in pts)


def _luma_spread(im: Image.Image, bg=(255, 255, 255)) -> float:
    """Std-dev of luminance after compositing on bg, 0..1. Low spread at 16px
    means the mark collapses into a featureless blob — a legibility red flag."""
    flat = Image.new("RGB", im.size, bg)
    flat.paste(im, (0, 0), im)
    px = list(_pixels(flat))
    lum = [(0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 for r, g, b in px]
    mean = sum(lum) / len(lum)
    var = sum((v - mean) ** 2 for v in lum) / len(lum)
    return var ** 0.5


def _detail_outside_safe_zone(im: Image.Image) -> float:
    """Ratio of high-frequency visual detail outside the maskable safe circle.

    The safe-zone rule is about essential content, not full-bleed background
    color. Comparing the icon to a blurred copy catches glyphs, cuts, text and
    strokes while mostly ignoring smooth app-card backgrounds. The outer 12%
    frame is ignored so rounded-card edges do not dominate the warning.
    """
    im = im.convert("RGBA")
    flat = Image.new("RGB", im.size, (255, 255, 255))
    flat.paste(im.convert("RGB"), (0, 0), im.getchannel("A"))
    radius = max(2, min(im.size) // 48)
    detail = ImageChops.difference(flat, flat.filter(ImageFilter.GaussianBlur(radius))).convert("L")

    # A maskable asset may contain a large app-card/container whose outside edge
    # is intentionally non-essential. Find the flat canvas connected to the
    # image border, then suppress only the outer boundary of a large enclosed
    # region. Internal cuts and marks remain auditable; a small edge glyph does
    # not qualify as a container and is therefore never hidden by this rule.
    w, h = im.size
    corner_colors = [
        flat.getpixel((0, 0)), flat.getpixel((w - 1, 0)),
        flat.getpixel((0, h - 1)), flat.getpixel((w - 1, h - 1)),
    ]
    canvas_color = tuple(
        sorted(color[channel] for color in corner_colors)[2]
        for channel in range(3)
    )

    def is_canvas(x: int, y: int) -> bool:
        return max(abs(value - canvas_color[index])
                   for index, value in enumerate(flat.getpixel((x, y)))) <= 8

    exterior = bytearray(w * h)
    queue: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            index = y * w + x
            if not exterior[index] and is_canvas(x, y):
                exterior[index] = 1
                queue.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            index = y * w + x
            if not exterior[index] and is_canvas(x, y):
                exterior[index] = 1
                queue.append((x, y))
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if nx < 0 or ny < 0 or nx >= w or ny >= h:
                continue
            index = ny * w + nx
            if not exterior[index] and is_canvas(nx, ny):
                exterior[index] = 1
                queue.append((nx, ny))

    enclosed_ratio = 1 - sum(exterior) / (w * h)
    container_edge = Image.new("L", (w, h), 0)
    if enclosed_ratio >= 0.30:
        edge = container_edge.load()
        for y in range(1, h - 1):
            for x in range(1, w - 1):
                index = y * w + x
                if exterior[index]:
                    continue
                if (exterior[index - 1] or exterior[index + 1]
                        or exterior[index - w] or exterior[index + w]):
                    edge[x, y] = 255
        filter_size = radius * 2 + 1
        container_edge = container_edge.filter(ImageFilter.MaxFilter(filter_size))

    cx, cy = w / 2, h / 2
    safe_r = min(w, h) * 0.40
    margin = min(w, h) * 0.12
    total = 0
    outside = 0
    for y in range(h):
        for x in range(w):
            value = detail.getpixel((x, y))
            if value <= 22:
                continue
            if container_edge.getpixel((x, y)):
                continue
            if x < margin or y < margin or x >= w - margin or y >= h - margin:
                continue
            total += 1
            if (x - cx) ** 2 + (y - cy) ** 2 > safe_r ** 2:
                outside += 1
    return outside / total if total else 0.0


# A tray source whose interior is opaque everywhere renders a perfectly good
# colour icon and a featureless black blob in the macOS menu bar: the colour
# reduction keeps hue, the alpha reduction keeps only the outline and whatever
# is genuinely cut through it (docs/LEARNINGS.md L42, L48). These thresholds
# separate "the template lost the mark's features" from "the mark never had
# interior features", measured on the exact 32px bytes the build emits.
_TEMPLATE_PROBE_SIZE = 32
_TEMPLATE_MIN_INTERIOR = 32        # px of interior; below this there is nothing to judge
_TEMPLATE_COLOUR_STRUCTURE = 0.15  # interior edge ratio that counts as "has features"
_TEMPLATE_MAX_BLOB_HOLES = 2       # enclosed transparent px that still reads as a blob


def _erode(mask: Image.Image, passes: int = 2) -> Image.Image:
    """Shrink a binary mask so its own outer contour stops counting as detail."""
    for _ in range(passes):
        mask = mask.filter(ImageFilter.MinFilter(3))
    return mask


def _interior_edge_ratio(gray: Image.Image, interior: Image.Image) -> tuple[float, int]:
    """Fraction of interior pixels carrying a visible edge, plus the sample size."""
    edges = _pixels(gray.filter(ImageFilter.FIND_EDGES))
    inside = [value for value, keep in zip(edges, _pixels(interior)) if keep >= 128]
    if not inside:
        return 0.0, 0
    return sum(1 for value in inside if value > 40) / len(inside), len(inside)


def _enclosed_transparent_pixels(alpha: Image.Image) -> int:
    """Transparent pixels the border cannot reach — the mark's real holes.

    A macOS template carries no colour, so everything it can still say lives in
    its outer contour and in the cuts punched clean through it. Counting the
    enclosed transparent pixels is therefore a direct measure of how much the
    template has left to say.
    """
    width, height = alpha.size
    solid = [value >= 128 for value in _pixels(alpha)]
    seen = [False] * (width * height)
    queue: deque[int] = deque()

    def push(index: int) -> None:
        if not solid[index] and not seen[index]:
            seen[index] = True
            queue.append(index)

    for x in range(width):
        push(x)
        push((height - 1) * width + x)
    for y in range(height):
        push(y * width)
        push(y * width + width - 1)
    while queue:
        index = queue.popleft()
        x, y = index % width, index // width
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < width and 0 <= ny < height:
                push(ny * width + nx)
    return sum(1 for index, filled in enumerate(solid) if not filled and not seen[index])


def tray_template_warnings(
    tray_svg: str | Path, *, template_mode: str = "auto",
    rasterizer: Rasterizer | None = None, text: str | None = None,
) -> list[Finding]:
    """Advisory: does the macOS template keep anything the colour tray shows?

    Colour reduction and alpha reduction discard different information, so a
    tray source can pass every other check and still ship a black lozenge to the
    menu bar. This audits the two reductions the build actually emits from one
    source and reports when the second one keeps none of the first one's
    features.

    Deliberately NOT part of :func:`check`: it needs a tray source rather than
    the master, and it is a heuristic about a linked variant, so it advises the
    designer instead of gating ``ship``.
    """
    if template_mode not in {"auto", "alpha", "contrast", "knockout"}:
        raise ValueError("template mode must be 'auto', 'alpha', 'contrast', or 'knockout'")
    if text is None:
        text = load_svg(tray_svg)

    def audit(active: Rasterizer) -> list[Finding]:
        colour_png = active.render(text, _TEMPLATE_PROBE_SIZE)
        try:
            template_png = assemble.to_template(colour_png, template_mode)
        except ValueError as exc:
            return [Finding(
                "tray-template-underivable",
                f"The '{template_mode}' tray template cannot be derived from this "
                f"source: {exc}",
            )]
        colour = Image.open(io.BytesIO(colour_png)).convert("RGBA")
        template_alpha = (
            Image.open(io.BytesIO(template_png)).convert("RGBA").getchannel("A")
        )
        footprint = colour.getchannel("A").point(lambda v: 255 if v >= 128 else 0)
        flat = Image.new("RGB", colour.size, (128, 128, 128))
        flat.paste(colour, (0, 0), colour)
        structure, interior = _interior_edge_ratio(flat.convert("L"), _erode(footprint))
        holes = _enclosed_transparent_pixels(template_alpha)
        if (
            interior >= _TEMPLATE_MIN_INTERIOR
            and structure >= _TEMPLATE_COLOUR_STRUCTURE
            and holes <= _TEMPLATE_MAX_BLOB_HOLES
        ):
            return [Finding(
                "tray-template-featureless",
                f"The macOS tray template keeps none of this source's features: "
                f"{structure * 100:.0f}% of the colour mark's interior carries visible "
                f"detail, but the derived template has {holes} enclosed transparent "
                "pixel(s) and reads as a featureless silhouette on the menu bar. "
                "Colour and alpha are two different reductions of one source "
                "(docs/LEARNINGS.md L42): cut the one feature that identifies the mark "
                "— an eye, a counter, a seam — clean through the tray source as a broad "
                "transparent hole, placed away from any join between two shapes.",
            )]
        return []

    if rasterizer is None:
        with Rasterizer() as owned:
            return audit(owned)
    return audit(rasterizer)


#: A linked maskable source must be the master's mark: the share of the two
#: normalised figures that overlap. The ladder's adjacent-rung floor, because
#: it answers the same question — is this still the same drawing?
MASKABLE_IDENTITY_IOU = ladder.IOU_FLOOR
_IDENTITY_SIZE = 256
_IDENTITY_GRID = 64



#: A plate (a card or tile) fills at least this share of its own box, spans
#: at least _PLATE_SPAN of the canvas in both directions, and is close to
#: square. A dense glyph — a capsule, a bar — fails the span or the aspect
#: and stays a glyph, so its own outline is compared, never only its counter.
_PLATE_FILL = 0.85
_PLATE_SPAN = 0.6
_PLATE_ASPECT = 1.25
#: What is drawn on a card spans most of it; a glyph's counter does not. A
#: "mark" under this share of the plate in either direction is read as a
#: counter, and the shape is compared by its outline only (as in 0.7).
_PLATE_MARK_SPAN = 0.5
#: The linked composition is the master itself when no more than this share of
#: its pixels has a colour the other drawing lacks there, by more than this much
#: in any channel, at the same proportions. Measured on IconFlow's own mark at 0.625:
#: a true copy half a pixel off strays by 1.0%, with its large-size details by 1.3%,
#: without one eye by 2.7%.
_PICTURE_STRAYS, _PICTURE_COLOUR = 0.02, 24
_PICTURE_ASPECT = 0.05


def _fitted(figure: Image.Image) -> tuple[Image.Image | None, float]:
    box = figure.getbbox()
    if not box:
        return None, 0.0
    left, top, right, bottom = box
    width, height = right - left, bottom - top
    side = max(width, height)
    square = Image.new("L", (side, side), 0)
    square.paste(figure.crop(box), ((side - width) // 2, (side - height) // 2))
    fitted = square.resize((_IDENTITY_GRID, _IDENTITY_GRID), Image.Resampling.BOX)
    return fitted.point(lambda v: 255 if v >= 128 else 0), width / height


def _figure_of(image: Image.Image) -> Image.Image:
    opaque = image.getchannel("A").point(lambda a: 255 if a >= 24 else 0)
    return ImageChops.multiply(ladder.figure_mask(image, ladder.figure_policy(image)), opaque)


def _figure_candidates(png: bytes) -> list[tuple[Image.Image | None, float]]:
    """How the mark can be read: its figure and, on a plate, the mark drawn on it.

    A card master's figure is the card; the same mark composed full-bleed for a
    maskable crop has no card left, only the mark. Reading the mark *on* the
    plate as well lets the two be compared like for like (see
    :func:`maskable_identity_findings` for when that reading may be used).
    """
    return [(mask, aspect) for mask, aspect, _ground in _readings(png)]


def _readings(png: bytes) -> list[tuple[Image.Image | None, float, tuple | None]]:
    """``(mask, aspect, plate colour)``: the outline, then the mark on a plate if any."""
    image = Image.open(io.BytesIO(png)).convert("RGBA")
    readings = [(*_fitted(_figure_of(image)), None)]
    plate = _on_plate(image)
    if plate is not None:
        mark, ground = plate
        readings.append((*_fitted(mark), ground))
    return readings


def _surround(png: bytes) -> tuple:
    """The colour the composition sits on: its corner."""
    image = Image.open(io.BytesIO(png)).convert("RGBA")
    return image.getpixel((0, 0))


def _same_colour(a, b, tolerance: int = 24) -> bool:
    return a is not None and b is not None and all(abs(x - y) <= tolerance for x, y in zip(a, b))


def _on_plate(image: Image.Image) -> tuple[Image.Image, tuple] | None:
    """The mark drawn on a plate, as a mask, or None when there is no plate.

    "Outside" is what is connected to the canvas corners in their colour; the
    plate is everything else. A mark whose ink matches the surround (paper
    mark, paper margin) is still inside the plate, because it is not
    connected to the corners. On the plate the mark is whatever is not the
    plate's own colour — by area it may well be the majority (a large body on
    a small card), so the minority rule the figure policy uses does not apply.
    """
    from PIL import ImageDraw

    width, height = image.size
    sentinel = (1, 254, 3, 7)
    marked = image.copy()
    for corner in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)):
        if marked.getpixel(corner) != sentinel:
            ImageDraw.floodfill(marked, corner, sentinel, thresh=24)
    outside = Image.new("L", image.size, 0)
    outside.putdata([255 if pixel == sentinel else 0 for pixel in _pixels(marked)])
    plate = ImageChops.invert(outside)
    box = plate.getbbox()
    if not box or box == (0, 0, width, height):
        return None
    plate_w, plate_h = box[2] - box[0], box[3] - box[1]
    if (plate_w < _PLATE_SPAN * width or plate_h < _PLATE_SPAN * height
            or max(plate_w, plate_h) > _PLATE_ASPECT * min(plate_w, plate_h)):
        return None
    area = plate_w * plate_h
    if sum(1 for value in _pixels(plate.crop(box)) if value) / area < _PLATE_FILL:
        return None
    # Shrunk a little: the plate's antialiased edge is neither plate nor mark.
    from PIL import ImageFilter

    inside = plate.filter(ImageFilter.MinFilter(5)).crop(box)
    cut = image.crop(box)
    pixels = [pixel for pixel, keep in zip(_pixels(cut), _pixels(inside)) if keep]
    # The plate's colour is the commonest colour along its own rim, which the
    # mark (inside the safe area) does not reach.
    rim = [cut.getpixel((x, y)) for x, y in _rim(cut.size) if inside.getpixel((x, y))]
    if not (rim or pixels):
        return None  # eroded away: too small to be a plate
    ground = max(set(rim or pixels), key=(rim or pixels).count)
    mark = Image.new("L", cut.size, 0)
    mark.putdata([
        255 if keep and sum(abs(a - b) for a, b in zip(pixel[:3], ground[:3])) > 60 else 0
        for pixel, keep in zip(_pixels(cut), _pixels(inside))
    ])
    drawn = mark.getbbox()
    if (not drawn or drawn[2] - drawn[0] < _PLATE_MARK_SPAN * cut.width
            or drawn[3] - drawn[1] < _PLATE_MARK_SPAN * cut.height):
        return None  # a counter in a glyph, not a mark on a card
    return mark, ground


def _rim(size: tuple[int, int]) -> list[tuple[int, int]]:
    """Points a little inside a box's edge, where a plate shows its own colour."""
    width, height = size
    if width < 3 or height < 3:
        return []
    inset = max(1, min(width, height) // 12)
    xs = range(inset, width - inset, max(1, width // 32))
    ys = range(inset, height - inset, max(1, height // 32))
    return ([(x, inset) for x in xs] + [(x, height - 1 - inset) for x in xs]
            + [(inset, y) for y in ys] + [(width - 1 - inset, y) for y in ys])


def _mask_iou(a: Image.Image, b: Image.Image) -> float:
    both = sum(1 for x, y in zip(_pixels(a), _pixels(b)) if x and y)
    either = sum(1 for x, y in zip(_pixels(a), _pixels(b)) if x or y)
    return both / either if either else 1.0


def _off_field(image: Image.Image) -> Image.Image | None:
    """What is drawn on one flat field, as a mask; None without such a field."""
    from PIL import ImageDraw

    width, height = image.size
    corners = ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1))
    field = image.getpixel(corners[0])
    if any(not _same_colour(image.getpixel(corner), field) for corner in corners):
        return None
    sentinel = (1, 254, 3, 7)
    marked = image.copy()
    # A mark that reaches an edge cuts the field into pieces, such as the notch
    # between two ears, so every stretch of field along the border is a start.
    border = [(x, y) for x in range(width) for y in (0, height - 1)]
    border += [(x, y) for y in range(height) for x in (0, width - 1)]
    for start in border:
        pixel = marked.getpixel(start)
        if pixel != sentinel and _same_colour(pixel, field):
            ImageDraw.floodfill(marked, start, sentinel, thresh=24)
    drawn = Image.new("L", image.size, 0)
    drawn.putdata([0 if pixel == sentinel else 255 for pixel in _pixels(marked)])
    return drawn


def _same_picture(master_png: bytes, maskable_png: bytes) -> bool:
    """Is the linked composition the master itself, moved and scaled on its field?

    The figure readings split an image by light and dark. A free-standing mark
    in two mid tones has no such split: its figure is its eyes, and at another
    scale it is something else again, so an exact copy read as another mark.
    Here both drawings are cropped to their own outline and compared colour by
    colour, the empty field included. A pixel agrees when its colour lies within
    the range its neighbours have in the other drawing, which forgives the soft
    edge of another scale. A missing eye, another outline and another colour are
    refused; a change smaller than ``_PICTURE_STRAYS`` of the picture is not seen.
    """
    from PIL import ImageChops, ImageFilter

    drawings, aspects = [], []
    for png in (master_png, maskable_png):
        image = Image.open(io.BytesIO(png)).convert("RGBA")
        drawn = _off_field(image)
        box = drawn.getbbox() if drawn and drawn.getextrema()[0] == 0 else None
        if not box:
            return False
        clean = Image.new("RGB", image.size)
        clean.paste(image.convert("RGB"), mask=drawn)
        size = (_IDENTITY_GRID, _IDENTITY_GRID)
        drawings.append([channel.crop(box).resize(size, Image.Resampling.BOX)
                         for channel in (*clean.split(), drawn)])
        aspects.append((box[2] - box[0]) / (box[3] - box[1]))
    if abs(math.log(aspects[1] / aspects[0])) > _PICTURE_ASPECT:
        return False
    for one, other in (drawings, drawings[::-1]):
        strays = Image.new("L", one[0].size, 0)
        for channel, against in zip(one, other):
            for out in (ImageChops.subtract(channel, against.filter(ImageFilter.MaxFilter(3))),
                        ImageChops.subtract(against.filter(ImageFilter.MinFilter(3)), channel)):
                strays = ImageChops.lighter(strays, out.point(
                    lambda value: 255 if value > _PICTURE_COLOUR else 0))
        if strays.histogram()[255] > _PICTURE_STRAYS * _IDENTITY_GRID ** 2:
            return False
    return True


def maskable_identity_findings(
    master_png: bytes, maskable_png: bytes, *, source_label: str,
) -> list[Finding]:
    """Is the linked maskable composition still the master's mark?

    A linked ``maskable.svg`` exists so a brand mark never has to deform to
    pass a crop; it must not become a different mark instead. Both figures
    are cropped to their own bounds, so scale and padding are free, and then
    compared by overlap and aspect.
    """
    if _same_picture(master_png, maskable_png):
        return []
    best = None
    # Pairs: outline with outline, or one side's mark-on-plate with the other
    # side's outline — and only when that other side sits on the plate's own
    # colour, which is what a card composed full-bleed is: the card became the
    # field. A glyph's counter is never on a field of the glyph's colour, so it
    # cannot approve a standalone shape; and mark-on-plate is never compared
    # with mark-on-plate.
    master_readings, linked_readings = _readings(master_png), _readings(maskable_png)
    master_surround, linked_surround = _surround(master_png), _surround(maskable_png)
    for master, master_aspect, master_plate in master_readings:
        for linked, linked_aspect, linked_plate in linked_readings:
            if master is None or linked is None or (master_plate and linked_plate):
                continue
            if master_plate is not None and not _same_colour(master_plate, linked_surround):
                continue
            if linked_plate is not None and not _same_colour(linked_plate, master_surround):
                continue
            iou = _mask_iou(master, linked)
            drift = (abs(math.log(linked_aspect / master_aspect))
                     if master_aspect and linked_aspect else 0.0)
            if best is None or (iou, -drift) > (best[0], -best[1]):
                best = (iou, drift, master_aspect, linked_aspect)
    master = linked = None if best is None else True
    if master is None or linked is None:
        return [Finding(
            "maskable-drift",
            f"The linked maskable source is not the same mark as the master: "
            f"{'the master' if master is None else source_label} has no visible figure "
            f"at {_IDENTITY_SIZE}px. Draw the master's mark in the maskable source.",
        )]
    iou, aspect_drift, master_aspect, linked_aspect = best
    if iou < MASKABLE_IDENTITY_IOU or aspect_drift > 0.15:
        return [Finding(
            "maskable-drift",
            f"The linked maskable source is not the same mark as the master: "
            f"{source_label} composed at {_IDENTITY_SIZE}px overlaps the master's figure by "
            f"{iou:.2f} (floor {MASKABLE_IDENTITY_IOU:.2f}) with aspect "
            f"{linked_aspect:.2f} against {master_aspect:.2f}. Reuse the master's paths "
            "and change only scale, padding and background in the maskable source.",
        )]
    return []


def check(
    master_svg: str | Path, *, maskable: bool = True,
    maskable_bg: str = "#ffffff", rasterizer: Rasterizer | None = None,
    maskable_scale: float | None = None,
    maskable_svg: str | Path | None = None,
    color_scheme: str = "light",
    metrics: dict | None = None,
    android: bool = False,
    text: str | None = None,
    maskable_text: str | None = None,
    plan=None,
    provenance: dict | None = None,
    square_ok: bool = False,
) -> list[Finding]:
    """Run every automated check on the bytes the configured build will ship.

    ``maskable_bg``, ``maskable_scale`` and ``maskable_svg`` describe the one
    maskable composition (``build.maskable_png``) that web, PWA and Android
    all ship; ``color_scheme`` is the scheme the build renders in. Callers
    normally reach this through :func:`iconflow.audit.run_audit`, which takes
    every one of those from the project configuration so ``check``, ``review``
    and ``ship`` cannot disagree.

    ``text`` and ``maskable_text`` are the captured sources (read from the
    paths when absent). With a ``plan``, every probe that has a shipped
    counterpart measures the plan's own file -- the 16, 32 and 512 px master
    frames and the maskable composition -- instead of rendering one, and
    ``provenance`` (when given) records where each probe's pixels came from.
    A plan rendered from another source or in another scheme is refused.

    ``square_ok`` is set when no selected target crops the artwork (``ios``
    alone, which iOS masks itself): a full-bleed hard square is then the
    contract, not a defect (C-F14). Every other selection is checked as in 0.9.
    """
    from .build import (
        _FrozenCache, android_native_sizes, maskable_png, resolve_maskable_scale,
    )

    warnings: list[Finding] = []
    if text is None:
        text = load_svg(master_svg)
    warnings.extend(_renderer_safety_warnings(text))
    warnings.extend(_distinctiveness_warnings(text))
    if maskable:
        bg_rgba = assemble.opaque_color(maskable_bg, "maskable background color")
        bg_label = "#{:02X}{:02X}{:02X}".format(*bg_rgba[:3])
        linked_text = (
            maskable_text if maskable_text is not None
            else load_svg(maskable_svg) if maskable_svg is not None else None
        )
        effective_scale = resolve_maskable_scale(maskable_scale, linked=linked_text is not None)
        maskable_label = (
            f"maskable_svg {Path(maskable_svg).name}" if linked_text is not None else "the master"
        )

    written, viewbox = _root_viewbox(text)
    if written is None:
        warnings.append(Finding(
            "viewbox", "SVG has no viewBox — it will not scale cleanly. Add one.",
        ))
    elif viewbox is None:
        warnings.append(Finding(
            "viewbox", f"SVG has no viewBox Chromium can use (viewBox=\"{written}\") — "
            "it will not scale cleanly. Give it four numbers with a positive size.",
        ))
    if viewbox:
        w, h = viewbox
        if abs(w - h) > 0.5:
            warnings.append(Finding(
                "viewbox", f"viewBox is not square ({w}x{h}) — icons must be 1:1.",
            ))
    else:
        w = h = 1024.0

    # Very thin strokes vanish at 16px. Rule of thumb from the playbook:
    # keep line marks at least about 2.3% of the viewBox width. Scanned on the
    # glyph rung, because a hairline that only exists at 512px cannot disappear
    # at 16px — it was never there. A flat source reduces to itself.
    stroke_floor = w * 0.023
    for stroke_match in _STROKE_WIDTH_RE.findall(ladder.reduce_svg(text, "glyph")):
        sw = next(value for value in stroke_match if value)
        if float(sw) and float(sw) < stroke_floor:
            warnings.append(Finding(
                "stroke-floor",
                f"stroke-width={sw} is very thin for a {w:.0f}px viewBox and may disappear at 16px.",
            ))
            break

    # Every probe renders from the rung that size actually ships from, so a
    # laddered source is checked as it will be seen: the 16px coverage test
    # measures the glyph rung, the maskable audit measures the plate rung.
    source = ladder.RungSource(text)
    warnings.extend(ladder.annotation_findings(text))

    laddered = ladder.has_ladder(text)

    identity: list[Finding] = []

    plan_frames: dict = {}
    plan_maskable = None
    origins: dict = {}
    if plan is not None:
        from .plan import audit_evidence

        _require_plan_source(plan, text, color_scheme)
        # Complete before it is used: a plan missing a file its targets ship
        # is refused, never measured around (R03).
        plan_frames, shipped_maskable = audit_evidence(plan)
        if maskable:
            plan_maskable = shipped_maskable
            if plan_maskable is not None:
                _require_plan_maskable(plan, bg_label, effective_scale, linked_text)

    def master_frame(r, size: int) -> bytes:
        shipped = plan_frames.get(size)
        if shipped is not None:
            origins[f"master-{size}"] = dict(shipped.origin)
            return shipped.png
        origins[f"master-{size}"] = {
            "from": "render", "size": size,
            "reason": "no render plan" if plan is None else "no shipped frame at this size",
        }
        return source.render(r, size)

    def render_checks(r: Rasterizer):
        im16 = Image.open(io.BytesIO(master_frame(r, 16))).convert("RGBA")
        im32 = Image.open(io.BytesIO(master_frame(r, 32))).convert("RGBA")
        if maskable:
            linked_source = ladder.RungSource(linked_text) if linked_text is not None else None
            master512 = None
            if plan_maskable is not None:
                composed = plan_maskable.png
                origins["maskable-512"] = dict(plan_maskable.origin)
            else:
                master512 = master_frame(r, 512)
                linked_cache = None
                if linked_source is not None:
                    linked_cache = _FrozenCache({512: linked_source.render(r, 512)})
                composed = maskable_png(
                    _FrozenCache({512: master512}), maskable_bg,
                    scale=maskable_scale, maskable_cache=linked_cache,
                )
                origins["maskable-512"] = {
                    "from": "render", "size": 512,
                    "reason": ("no render plan" if plan is None
                               else "no selected target ships the maskable composition"),
                }
            im512 = Image.open(io.BytesIO(composed)).convert("RGBA")
            if linked_source is not None:
                if master512 is None:
                    master512 = master_frame(r, 512)
                flat = assemble.flatten(master512, maskable_bg)
                identity.extend(maskable_identity_findings(
                    _resize_png(flat, _IDENTITY_SIZE),
                    _resize_png(composed, _IDENTITY_SIZE),
                    source_label=maskable_label,
                ))
                # Android renders the linked source natively at much smaller
                # sizes, where a ladder rung or a size query can draw another
                # mark. Hold each of those renders to the same identity.
                if not identity and android:
                    sizes = android_native_sizes(maskable_scale, linked=True)
                    for size in sizes:
                        master_small = assemble.flatten(source.render(r, size), maskable_bg)
                        linked_small = assemble.flatten(linked_source.render(r, size), maskable_bg)
                        found = maskable_identity_findings(
                            _resize_png(master_small, _IDENTITY_SIZE),
                            _resize_png(linked_small, _IDENTITY_SIZE),
                            source_label=f"{maskable_label} at {size}px",
                        )
                        if found:
                            identity.extend(found)
                            break
        else:
            im512 = None
        # Three more renders, and only for a source that opted into the ladder:
        # a flat icon has one rung and nothing to stay consistent with.
        rungs = ladder.render_rungs(text, r) if laddered else {}
        return im16, im32, im512, rungs

    if rasterizer is None:
        # Lazy: a check whose every probe reads the plan starts no browser.
        from .rasterize import LazyRasterizer

        with LazyRasterizer(color_scheme=color_scheme, factory=Rasterizer) as owned_rasterizer:
            im16, im32, im512, rung_renders = render_checks(owned_rasterizer)
    else:
        im16, im32, im512, rung_renders = render_checks(rasterizer)
    if plan is not None:
        from .plan import PlanError, audit_origins

        # The record evidence validation will hold this audit to (R04).
        expected = audit_origins(plan, maskable=maskable, linked=maskable and linked_text is not None)
        if origins != expected:
            raise PlanError("the audit's frame origins disagree with the plan's "
                            f"({sorted(origins)} against {sorted(expected)})")
    if provenance is not None:
        provenance.update(origins)
    warnings.extend(identity)
    rung16 = f", {ladder.rung_for_size(16)} rung" if laddered else ""
    rung32 = f", {ladder.rung_for_size(32)} rung" if laddered else ""

    if rung_renders:
        identity, _steps = ladder.identity_findings(rung_renders)
        warnings.extend(identity)

    cov = _alpha_coverage(im16)
    measured: dict = {"coverage_16": round(cov, 4), "contrast": {}}
    if cov < 0.06:
        warnings.append(Finding(
            "coverage-16",
            f"At 16px the mark fills only {cov*100:.0f}% of the canvas "
            f"(transparent, {color_scheme} scheme{rung16}) — too small/thin. "
            "Fix: enlarge the mark toward the 1024 grid's edges (L28) or thicken its strokes.",
        ))
    # Edge-to-edge only matters when the artwork is a HARD square reaching the
    # corners — a maskable/adaptive (circle) crop will clip it. A rounded
    # full-bleed container (app-icon squircle) leaves the corners transparent
    # and is intentional, so don't flag it.
    if cov > 0.97 and _corners_opaque(im16) and not square_ok:
        warnings.append(Finding(
            "coverage-16",
            f"At 16px the mark is a hard square reaching the corners ({color_scheme} "
            f"scheme{rung16}) — a maskable/adaptive (circle) crop will clip it. Fix: round "
            "the container corners, or set build.maskable_scale / link a maskable_svg so "
            "the crop has its own composition.",
        ))

    for ground, label, image, floor, fix in (
        ((255, 255, 255), "WHITE (#FFFFFF) at 16px", im16, 0.06,
         "mark may be invisible on light UI. Fix: darken one tone, or add a keyline "
         "under the mark (L49)."),
        ((11, 13, 18), "DARK (#0B0D12) at 16px", im16, 0.06,
         "mark may be invisible on dark UI/taskbar. Fix: lift one tone, or add a light "
         "keyline under the mark (L49)."),
        ((128, 128, 128), "MID-GRAY (#808080) at 32px", im32, 0.04,
         "weak on neutral backgrounds. Fix: split the mark into a deep and a light "
         "tone so one half contrasts on any ground."),
    ):
        spread = _luma_spread(image, ground)
        measured["contrast"][label.split(" (")[0].lower().replace("-", "_")] = {
            "spread": round(spread, 4), "floor": floor,
        }
        if spread < floor:
            rung = rung32 if image is im32 else rung16
            warnings.append(Finding(
                "contrast",
                f"Low contrast on {label} ({color_scheme} scheme{rung}): luminance "
                f"spread {spread:.3f} < {floor:.2f} — {fix}",
            ))

    if im512 is not None:
        outside_ratio = _detail_outside_safe_zone(im512)
        measured["maskable"] = {
            "outside_safe_circle": round(outside_ratio, 4), "limit": 0.08,
            "scale": effective_scale, "background": bg_label,
            "source": "maskable_svg" if linked_text is not None else "master",
        }
        if outside_ratio > 0.08:
            fix = (
                "Fix without deforming the mark: lower build.maskable_scale "
                f"(now {effective_scale:g}), or link a maskable_svg composed for the crop."
                if linked_text is None else
                f"Fix: pull the detail in {maskable_label} toward the centre or lower "
                f"build.maskable_scale (now {effective_scale:g})."
            )
            warnings.append(Finding(
                "maskable-detail",
                "Final maskable asset audit (512px, "
                f"{maskable_label} at scale {effective_scale:g} on background {bg_label}, "
                f"{color_scheme} scheme): visible detail sits outside the central 40% "
                f"safe-zone circle ({outside_ratio*100:.0f}% of detected detail, limit 8%). "
                f"Android's 66dp safe circle is the same circle. {fix}",
            ))

    if metrics is not None:
        metrics.update(measured)
    return warnings


def _normalised_sha256(text: str) -> str:
    """``config.svg_sha256`` of already-decoded text (line endings normalised)."""
    normalised = text.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(normalised.encode("utf-8")).hexdigest()


def _require_plan_source(plan, text: str, color_scheme: str) -> None:
    """Refuse a plan that was not rendered from this source in this scheme."""
    from .plan import PlanError

    master = (plan.inputs or {}).get("master") or {}
    if master.get("sha256") != _normalised_sha256(text):
        raise PlanError("the render plan was not rendered from the master being audited")
    planned = (plan.parameters or {}).get("color_scheme")
    if planned != color_scheme:
        raise PlanError(
            f"the render plan was rendered in the {planned!r} scheme, "
            f"not the {color_scheme!r} scheme being audited"
        )


def _require_plan_maskable(plan, bg_label: str, scale: float, linked_text: str | None) -> None:
    """Refuse a plan whose maskable file is another composition than the one audited."""
    from .plan import PlanError

    parameters = plan.parameters or {}
    try:
        planned = assemble.opaque_color(parameters.get("background_color"), "plan background")
    except (TypeError, ValueError) as exc:
        raise PlanError(f"the render plan's background colour is unreadable: {exc}") from exc
    if "#{:02X}{:02X}{:02X}".format(*planned[:3]) != bg_label:
        raise PlanError("the render plan's maskable composition uses another background")
    if parameters.get("maskable_scale") != scale:
        raise PlanError("the render plan's maskable composition uses another scale")
    linked = (plan.inputs or {}).get("maskable")
    if (linked is None) != (linked_text is None):
        raise PlanError("the render plan and the audit disagree on a linked maskable source")
    if linked_text is not None and linked.get("sha256") != _normalised_sha256(linked_text):
        raise PlanError("the render plan's maskable source is not the one being audited")


def _resize_png(png: bytes, size: int) -> bytes:
    image = Image.open(io.BytesIO(png)).convert("RGBA")
    out = io.BytesIO()
    image.resize((size, size), Image.Resampling.LANCZOS).save(out, "PNG")
    return out.getvalue()


# --------------------------------------------------------------------------
# The neighbourhood
# --------------------------------------------------------------------------


def neighbourhood_audit(
    master_svg: str | Path, *,
    avoid=(), family=(), portfolio=(),
    base: Path | None = None,
    radius: float = neighbours.COLLISION_RADIUS,
    nearest: int = neighbours.NEAREST,
    color_scheme: str = "light",
    rasterizer: Rasterizer | None = None,
    text: str | None = None,
) -> neighbours.Neighbourhood:
    """Rank the candidate against the bundled corpus and the declared sets.

    Deliberately NOT part of :func:`check`: it needs a project's declarations
    to mean anything, and the bundled corpus must only ever *advise*. The CLI
    runs it beside ``check`` whenever ``iconflow.toml`` carries a
    ``[neighbours]`` table and merges ``neighbour-collision`` into the gate;
    a project that never wrote the table renders nothing extra and sees no new
    finding (docs/NEIGHBOURHOOD.md).

    Only the candidate and the declared files are rendered — the corpus is
    pre-indexed — so the audit costs a handful of renders, the way the ladder's
    invariant costs three.
    """
    path = Path(master_svg)
    base = Path(base) if base is not None else path.resolve().parent
    if text is None:
        text = load_svg(path)
    index = neighbours.load_index()

    def audit(active: Rasterizer) -> neighbours.Neighbourhood:
        candidate = neighbours.Entry(
            id="candidate",
            set="candidate",
            title=neighbours.svg_title(text, path.stem),
            source=str(path),
            # The text measured, not the path reopened: one snapshot (F01).
            source_sha256=_normalised_sha256(text),
            field=shapefield.field_from_svg(text, active),
            svg=text,
        )
        declared = {
            name: neighbours.resolve_set(
                specs, set_name=name, base=base, index=index, rasterizer=active,
            )
            for name, specs in (
                ("avoid", avoid), ("family", family), ("portfolio", portfolio),
            )
        }
        return neighbours.neighbourhood(
            candidate, index=index, radius=radius, nearest=nearest, **declared,
        )

    if rasterizer is None:
        with Rasterizer(color_scheme=color_scheme) as owned:
            return audit(owned)
    return audit(rasterizer)
