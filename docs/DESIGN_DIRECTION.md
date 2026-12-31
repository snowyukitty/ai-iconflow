<!-- SPDX-License-Identifier: CC-BY-SA-4.0
     SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
     Reusing this prose requires attribution and the same license.
     Applying the methods it describes requires nothing: icons you design
     with IconFlow are entirely yours. See LICENSES.md section 1. -->
# Design direction: picture day

This page is the bar for the website, the share images, the Review Lab and the
proof sheets. The toolkit's rules for *icons* stay in
[`DESIGN_PLAYBOOK.md`](DESIGN_PLAYBOOK.md). It replaces "quiet precision"
(August to December 2026), which was correct, dark and easy to forget.

## The idea

**It is picture day, and everybody came.** IconFlow drew 137 marks while
looking for its own. They are the best thing the project has, and the old site
showed them as rows of dark tiles. Now 39 of them stand on benches in front of
a painted backdrop, and the visitor takes the photo.

Shrinking a face until only its shape is left is what the product does, so the
photo explains it without a diagram:

1. The visitor presses the camera's screen. It counts down 64, 32, 16.
2. Three are late: the photographer (the brand mark) runs round to get into its
   own photo, one arrives by parachute, and the shy one hides on the lamp.
3. The proof sheet that comes out holds everybody's **real 16px PNG**.
4. Press a face and the big one answers. The visitor's own browser tab, and the
   phone, dock and launcher further down, wear that mark until reload.

Three tests decide any change:

1. **Is it real?** The sheet shows files the tool rendered. The tab is the
   visitor's tab. Do not draw a picture of evidence that exists.
2. **Would somebody show it to a friend?** Correct and forgettable is a failure.
3. **Is it still itself small?** Check at 390px wide and in all five languages.

## System

| Part | Rule |
|---|---|
| Ground | Daylight. Each page opens on its own painted wall, edge to edge: sun yellow for home and emotes, sea green for the guide, violet for the method, sky for the archive, coral for the gallery, pale blue for the references. |
| Darkroom | X-ray, Forge and the remix lab keep a dark ground, because they are tools for looking at colour. Code is dark everywhere. |
| Line | Ink outlines, 3 to 6px, on things that belong to the studio. The marks keep their own artwork; the die-cut rim is added outside it. |
| Type | Dela Gothic One for headings in English, Spanish and Japanese; Chiron GoRound TC Black for Chinese. Both are self-hosted subsets under the SIL OFL. Reading text uses system faces. |
| Text colour | Three tokens: primary, secondary, tertiary. All meet 4.5:1 on their ground. A dark panel restores its own three. |
| Colour | Yellow, coral, blue, sea green and violet come from the marks. Red text means a signal and green text means passed. |
| Motion | Hops and runs, on short springs, only after somebody acts, plus a few seconds of fidgeting at the start. Reduced motion gets the finished photo at once. |
| Copy | Say what happens in plain words. No small label above every heading. |

## Refusals

No content hidden until scroll. No blur glows, gradients behind text or
floating ornaments. No invented numbers, quotes or customer logos. No promise
that a passed icon is a good one: the tool can only show that somebody looked.
No remote fonts or scripts (the CSP and `tests/test_website.py` hold that line).

## Past sittings

A mark that was drawn again shows its first version beside it. The badges below
are real products by the same author, with their own art direction, and each one
opens the product. They are not customers and the copy must not suggest it.

## Where it comes from

- **The one bold decision:** the archive poses for a class photo and the
  visitor is the one who takes it.
- **Learned from:** the crowded, waiting character scenes the owner likes, where
  somebody small answers when touched, rather than from other developer tools.
- **Material:** `scripts/build_picture_day.py` cuts the stickers from the
  archive's SVG sources and checks their hashes. The backdrop is painted by
  `docs/promo/picture-day/backdrop.html`; the camera and lamp are drawn by hand
  in SVG.
