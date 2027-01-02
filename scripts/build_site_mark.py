# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Copy IconFlow's own shipped mark to every place that shows it.

``brand/build`` is the only source. The website favicons, the header mark, the
native proof strip and the packaged ``demo/`` family are outputs of this file,
so a change of mark is one command and cannot leave an old copy behind.

Run from the repository root, after ``iconflow ship --config brand/iconflow.toml``::

    .venv\\Scripts\\python.exe scripts/build_site_mark.py
    .venv\\Scripts\\python.exe scripts/build_site_mark.py --check
"""
from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402

from iconflow.build import RenderCache  # noqa: E402
from iconflow.rasterize import Rasterizer, load_svg  # noqa: E402

BRAND = ROOT / "brand"
BUILD = BRAND / "build"
SITE = ROOT / "website"
DEMO = ROOT / "demo"
PROOF_SIZES = (16, 24, 32, 48, 64, 128, 256)
COPIES = ("favicon.svg", "favicon.ico", "icon-192.png", "icon-512.png", "icon-512-maskable.png")
DEMO_COPIES = ("master.svg", "tray.svg", "maskable.svg")
#: The mark fills its canvas for 16px weight. iOS rounds the tile itself, so the
#: home-screen icon is this much of the maskable composition, not the bare mark.
APPLE_CROP = 0.86


def demo_config() -> bytes:
    """The brand contract without the lockups and the neighbour check.

    The package carries no wordmark, and the demo proves the pipeline, not the
    uniqueness of IconFlow's own mark.
    """
    text = (BRAND / "iconflow.toml").read_text(encoding="utf-8")
    start, end = text.index("[brand]"), text.index("[review]")
    return (text[:start] + text[end:]).replace('"../casebook"', '"casebook"').encode("utf-8")


def bind() -> None:
    """Carry a fresh ``iconflow score`` receipt into the brand configuration.

    The receipt's render plan is dropped: a plan binds one machine's pixels, and
    this receipt is shipped on every contributor's machine and by the packaged
    demo. Scores, rationale, hashes and reviewer are copied, never changed.
    """
    path = BRAND / "master-review.json"
    receipt = json.loads(path.read_text(encoding="utf-8"))
    receipt.pop("plan", None)
    path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8", newline="\n")
    config = BRAND / "iconflow.toml"
    text = config.read_text(encoding="utf-8")
    scores = ", ".join(f"{axis} = {value}" for axis, value in receipt["scores"].items())
    table = (
        "[review]\n"
        f'status = "{"approved" if receipt["status"] == "ready" else "pending"}"\n'
        f'source_sha256 = "{receipt["source_sha256"]}"\n'
        f'contract_sha256 = "{receipt["contract_sha256"]}"\n'
        "# Written by scripts/build_site_mark.py --bind from master-review.json.\n"
        f"scores = {{{scores}}}\n"
        f"notes = {json.dumps(receipt['notes'], ensure_ascii=False)}\n"
    )
    config.write_text(text[:text.index("[review]")] + table, encoding="utf-8", newline="\n")


def png(image: Image.Image) -> bytes:
    out = io.BytesIO()
    image.save(out, "PNG", optimize=True)
    return out.getvalue()


def copies() -> dict[Path, bytes]:
    files = {SITE / name: (BUILD / name).read_bytes() for name in COPIES}
    files[SITE / "assets" / "iconflow-mark.svg"] = (BUILD / "favicon.svg").read_bytes()
    files.update({DEMO / name: (BRAND / name).read_bytes() for name in DEMO_COPIES})
    files[DEMO / "iconflow.toml"] = demo_config()
    files[DEMO / "master-review.json"] = (BRAND / "master-review.json").read_bytes()
    with Image.open(BUILD / "icon-512-maskable.png") as source:
        edge = round(source.width * (1 - APPLE_CROP) / 2)
        tile = source.convert("RGB").crop((edge, edge, source.width - edge, source.height - edge))
        files[SITE / "apple-touch-icon.png"] = png(tile.resize((180, 180), Image.LANCZOS))
    return files


def proofs() -> dict[Path, bytes]:
    with Rasterizer() as rasterizer:
        cache = RenderCache(load_svg(BRAND / "master.svg"), rasterizer)
        return {SITE / "assets" / "proof" / f"icon-{size}.png": cache.png(size)
                for size in PROOF_SIZES}


def same(path: Path, payload: bytes) -> bool:
    if not path.is_file():
        return False
    current = path.read_bytes()
    if path.suffix == ".png":
        with Image.open(io.BytesIO(current)) as a, Image.open(io.BytesIO(payload)) as b:
            return a.size == b.size and a.convert("RGBA").tobytes() == b.convert("RGBA").tobytes()
    if path.suffix == ".ico":
        return current == payload
    return current.replace(b"\r\n", b"\n") == payload.replace(b"\r\n", b"\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="report stale copies, render nothing, write nothing")
    parser.add_argument("--bind", action="store_true",
                        help="first carry a new master-review.json into brand/iconflow.toml")
    args = parser.parse_args()
    if args.bind and not args.check:
        bind()
    files = copies()
    if args.check:
        stale = [path for path, payload in files.items() if not same(path, payload)]
        for path in stale:
            print(f"stale mark: {path.relative_to(ROOT).as_posix()}", file=sys.stderr)
        print(f"site mark: {len(files) - len(stale)} of {len(files)} copies current")
        return 1 if stale else 0
    files.update(proofs())
    for path, payload in files.items():
        path.write_bytes(payload)
    print(f"site mark: wrote {len(files)} files from brand/build")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
