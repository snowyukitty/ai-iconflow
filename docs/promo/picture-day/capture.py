# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Capture picture day from the working homepage for local review.

Everything on screen is the real page. The pointer is drawn in, because a
headless browser has none. Needs ffmpeg. Output goes to the ignored work/:

    .venv\\Scripts\\python.exe docs/promo/picture-day/capture.py
"""
from __future__ import annotations

import base64
import functools
import http.server
import subprocess
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "work" / "picture-day-breach"
POINTER = """() => {
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg'); const path = document.createElementNS(NS, 'path');
  svg.setAttribute('width', 44); svg.setAttribute('height', 44); svg.setAttribute('viewBox', '0 0 22 22'); svg.id = 'pointer';
  path.setAttribute('d', 'M4 2 L4 17 L8 13.4 L10.6 19 L13.4 17.8 L10.9 12.4 L16 12 Z');
  path.setAttribute('fill', '#fff'); path.setAttribute('stroke', '#191a20'); path.setAttribute('stroke-width', '1.6');
  svg.append(path); document.body.append(svg);
  addEventListener('mousemove', (event) => { svg.style.transform = `translate(${event.clientX}px, ${event.clientY}px)`; });
}"""
STYLE = """#pointer { position: fixed; z-index: 99; top: 0; left: 0; pointer-events: none; }
.skip-link { display: none; }"""


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("f*.jpg"):
        old.unlink()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "website")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    frames: list[tuple[float, bytes]] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(f"http://127.0.0.1:{server.server_address[1]}/", wait_until="networkidle")
        page.add_style_tag(content=STYLE)
        page.evaluate(POINTER)
        session = page.context.new_cdp_session(page)

        def keep(event):
            frames.append((event["metadata"]["timestamp"], base64.b64decode(event["data"])))
            session.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})

        session.on("Page.screencastFrame", keep)

        def press(selector, steps=26):
            box = page.locator(selector).bounding_box()
            page.mouse.move(box["x"] + box["width"] * .55, box["y"] + box["height"] * .55, steps=steps)
            page.wait_for_timeout(180)
            page.mouse.down()
            page.mouse.up()

        page.mouse.move(1390, 830)
        session.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "everyNthFrame": 1})
        page.wait_for_timeout(900)
        press("[data-shutter]")
        page.mouse.move(1366, 800, steps=8)
        page.locator(".studio.has-print .sheet:not([inert])").wait_for(state="visible")
        page.wait_for_timeout(1150)
        for who in ("whale-breach", "shared-umbrella", "expanded-living-petal-haypile"):
            press(f'[data-face="{who}"]', 14)
            page.mouse.move(356, 824, steps=14)
            page.wait_for_timeout(1100)
            if not page.locator(f'[data-sitter="{who}"].is-called').count():
                raise RuntimeError(f"{who} did not answer")
        session.send("Page.stopScreencast")
        browser.close()
    server.shutdown()
    lines = []
    for n, (stamp, data) in enumerate(frames):
        (OUT / f"f{n:04}.jpg").write_bytes(data)
        length = (frames[n + 1][0] if n + 1 < len(frames) else stamp + .8) - stamp
        lines += [f"file 'f{n:04}.jpg'", f"duration {max(length, .001):.4f}"]
    # The concat demuxer needs a following frame to honour the last duration.
    lines.append(f"file 'f{len(frames) - 1:04}.jpg'")
    (OUT / "frames.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-i", str(OUT / "frames.txt"),
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "18", "-movflags", "+faststart",
                    str(OUT / "picture-day-1440x900.mp4")], check=True)
    print(len(frames), "frames ->", OUT / "picture-day-1440x900.mp4")


if __name__ == "__main__":
    main()
