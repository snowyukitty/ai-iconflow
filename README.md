<div align="center">

<a href="https://ai-iconflow.com/half-cat/">
  <img src="website/half-cat/media/half-cat-loop.svg" width="260" height="260" alt="Half Cat, IconFlow's mark. Crayon on the left, its own 16px icon on the right. It sneezes its pixels off and winks when the last one is home.">
</a>

# IconFlow

**Still itself at 16 pixels.**<br>
A free, open-source toolkit for app icons and favicons.<br>
You, or your coding agent, draw one SVG. IconFlow looks at it small, says what breaks,<br>
and builds the favicon, PWA, Tauri, Electron, Android, iOS and tray files after a review passes.

<a href="https://ai-iconflow.com/">
  <img src="docs/assets/marketing/picture-day-1200x630.png" width="1200" alt="A whale bursts through the paper during IconFlow's class photo. Still itself at 16 pixels.">
</a>

[Meet the cat](https://ai-iconflow.com/half-cat/): drag its crayon, or find a hundred icons inside its pixels.<br>
[Take the photo](https://ai-iconflow.com/). Pick a frame to try the icon in your tab or save its 16px PNG.

[![PyPI](https://img.shields.io/pypi/v/iconflow?logo=pypi&logoColor=white&label=PyPI)](https://pypi.org/project/iconflow/)
[![Python](https://img.shields.io/pypi/pyversions/iconflow?logo=python&logoColor=white)](https://pypi.org/project/iconflow/)
[![CI](https://img.shields.io/github/actions/workflow/status/snowyukitty/ai-iconflow/ci.yml?branch=main&logo=githubactions&logoColor=white&label=CI)](https://github.com/snowyukitty/ai-iconflow/actions/workflows/ci.yml)
[![Licenses](https://img.shields.io/badge/licenses-Apache--2.0%20·%20CC0%20·%20CC--BY--SA-blue)](LICENSES.md)
[![Your icons are yours](https://img.shields.io/badge/your%20icons-yours-brightgreen)](LICENSES.md#1-the-icons-you-make-with-iconflow-are-yours)

[Get started](https://ai-iconflow.com/getting-started/) ·
[Browse 100 reviewed cases](https://ai-iconflow.com/gallery/) ·
[See how the gate works](https://ai-iconflow.com/how-icons-are-made/) ·
[Try the free 16px X-ray](https://ai-iconflow.com/xray/)

<sub>The X-ray runs in your browser: drop an SVG, PNG, or ICO and see its real 16px pixels and its menu-bar template. No install, no account, nothing uploaded.</sub>

</div>

## What it catches before your users do

| Failure | Where it bites | What IconFlow does |
|---|---|---|
| Detail merges into mush | Browser tabs, bookmarks, taskbars — all 16px | Renders the real 16px pixels and a colour-free silhouette so a generic or illegible shape cannot hide behind colour |
| Menu-bar icon is a black square | macOS tray (Electron, Tauri) | Audits the alpha a template image keeps, and builds tray files from a separate transparent `tray.svg` |
| Logo cropped by the launcher | Android / PWA maskable icons | Checks the maskable safe zone before the manifest ships |
| Mark vanishes on the dark home screen | iOS 18+ dark and tinted icons | Derives them from the master's declared layers and refuses a mark the dark screen would swallow (0.10+) |
| An approval that outlived its icon | Every later build | `ship` refuses when the reviewed SVG has changed since the review |

One editable SVG goes in; favicon, ICO, ICNS, PWA, Tauri, Electron, Android, iOS and tray
files come out, only after the checks pass.

<a href="https://ai-iconflow.com/#film">
  <img src="docs/assets/marketing/film-poster-1280.jpg" width="1200" alt="Watch the 45-second IconFlow film: sixteen real gallery icons on a sunlit desk">
</a>

**[▶ Watch the 45-second film](https://ai-iconflow.com/#film)** — every pixel in it is real IconFlow output.

<a href="https://ai-iconflow.com/how-icons-are-made/">
  <img src="docs/assets/marketing/workflow-1200x630.png" width="1200" alt="IconFlow decision workflow: one semantic SVG is inspected at native 16px and shipped as exact favicon, PWA, desktop, and tray outputs">
</a>

```bash
pip install iconflow          # or: uv tool install iconflow
iconflow setup                # one-time pinned Chromium download — the only network step
iconflow demo --out demo      # doctor → check → review → ship, on a real review
```

**No image model. No API key. No upload.** You author the SVG (or your coding
agent does), a pinned Chromium renders it exactly as a browser would, and `ship`
fails closed unless automated QA is clean and a human has scored the review
sheet at 4/5 or better on all six axes.

**The icons you make with it are yours** — no attribution, no share-alike,
commercial use unrestricted. Run `iconflow license` for the whole answer.

```text
app intent → distinct concepts → SVG master → 16px proof → target family → casebook
```

## Find your next icon design

Start with the job your icon needs to do, then inspect the evidence:

| Your goal | Start here |
|---|---|
| Find a distinctive app icon idea | [100 SVG icon design examples](https://ai-iconflow.com/gallery/) — compare color, silhouette, and actual 16px pixels. |
| Free chat emotes, or a set of your own | [IconFlow emotes](https://ai-iconflow.com/emotes/) — 55 public-domain reactions with Twitch, Discord and Slack packs; `--targets emote` and `iconflow family` for yours (IconFlow 0.6+). |
| Sketch an idea by hand, no install | [Icon Forge](https://ai-iconflow.com/forge/) — build it from 3D pieces, stamp it to an SVG master, and watch its 16px pixels and generic-form neighbours while you build. |
| Explore a different visual style | [20 techniques across 400 practice specimens](https://ai-iconflow.com/gallery/emoji-matrix/all/) — compare the same meaning across construction methods. |
| Generate favicon, ICO, ICNS, or PWA assets | [Icon sizes and output formats](https://ai-iconflow.com/reference/icon-sizes/) — exact target files and commands. |
| Make a legible menu-bar or tray icon | [Tray icon design guide](https://ai-iconflow.com/reference/tray-icons/) — alpha, template modes, and real failure examples. |
| Build your first reviewed icon family | [Getting started](https://ai-iconflow.com/getting-started/) — install, run the demo, and inspect its proof. |

### Watch the quality gate work

![One command ships 23 reviewed icon files; nudging one control point in the master SVG makes the same command refuse, because the review receipt no longer matches the source.](docs/assets/demo.gif)

<sup>This is a real capture, not a mock-up. Its
[checked-in transcript](docs/assets/demo-transcript.txt) and deterministic
renderer make the demonstration reproducible.</sup>

### One source. Every surface.

<img src="docs/assets/promo/one-source-every-surface.png" width="1000" alt="The exact IconFlow app icon entering a physical inspection frame, with the words One SVG enters and Editable source, Exact intent">

One editable SVG enters, its real pixels are proven at 16px, and the reviewed
source ships to favicon, PWA, desktop, and tray.

Browse the gallery in [English](https://ai-iconflow.com/gallery/),
[日本語](https://ai-iconflow.com/ja/gallery/),
[中文](https://ai-iconflow.com/zh-hant/gallery/),
[Español](https://ai-iconflow.com/es/gallery/) or
[Français](https://ai-iconflow.com/fr/gallery/).
The toolkit and its documentation stay in English.

IconFlow is a local design-and-release workflow for agents, designers, and
small product teams. It is not a stock-glyph generator or a one-off conversion
script: it provides the design constraints, browser-faithful rendering,
silhouette-driven bake-off, target previews, hard quality gate, and casebook
loop needed to make an icon specific to what an app actually does — and prove
that it still works at 16px before shipping it everywhere.

A wire hanger needs a line you can bend. A spare key needs a hole you can cut.
Each of the twenty SVG starters pairs a technique with a subject that uses it.

![Twenty IconFlow technique scaffolds with native 16px proof](docs/assets/style-gallery.png)

[Try the starters](https://ai-iconflow.com/how-icons-are-made/#svg) or run
`iconflow styles --gallery style-gallery.png` to see the drawings in your
installed version. The [style catalog](docs/STYLE_CATALOG.md) includes swap
ideas, tray strategies and clean-room research provenance.

## Why IconFlow

Most icon pipelines begin after the important decision has already been made.
They resize an image, but do not tell you whether the idea is generic, whether a
counter closed at 16px, or whether a
[menu-bar template became a black square](https://ai-iconflow.com/reference/tray-icons/).

![IconFlow native-size proof: editable SVG, exact 16px pixels, and a source-bound review gate](docs/assets/marketing/proof-at-16-1200x630.png)

IconFlow makes those questions part of the build:

| Stage | What IconFlow adds |
|---|---|
| **Intent** | A portable `iconflow.toml` records the user job, essence, personality, palette, clichés, signature device, and targets. |
| **Explore** | A concepting playbook forces 4+ genuinely different lenses and a *specific object* silhouette (distinctiveness = specificity, not a letter on a tile) before SVG work begins. |
| **Compare** | `compare` renders finalists at real sizes plus visual silhouettes, so color cannot hide a generic shape. |
| **Inspect** | `check` catches mechanical risks; `review` produces a contact sheet and a self-contained Review Lab with actual-size, pixel, adaptive-crop, and target previews. |
| **Ship** | `ship` fails closed unless automated QA is clean and all six human rubric scores are at least 4/5 — and, from 0.8, for a receipt that carries its render plan, unless the pixels it would write are the pixels that were reviewed (`docs/RENDER_PLAN.md`); `ship --plan` publishes the reviewed bytes themselves on another machine. A receipt without a plan (older, or kept portable on purpose) is still bound to its source and settings, and ship says the pixels were not compared. From 0.9 the automated audit measures those same plan files, in one render session, so what was audited is what was reviewed and what ships. A receipt proves consistency, not who reviewed: [`docs/TRUST.md`](docs/TRUST.md) says what it does not prove and how a repository supplies the anchor. |
| **Learn** | Every shipped design becomes structured casebook evidence; `case stats` reveals recurring weaknesses and house clichés. |

The working path is local after dependencies and Chromium are installed. There
is no image-model call or API key: an agent or designer authors editable SVG,
and a pinned toolchain renders repeatable target assets without network access.
Unlike a generic favicon converter, IconFlow starts before conversion—with the
product job and competing concepts—and refuses to ship an icon nobody reviewed;
with a plan-bound receipt, it also refuses any pixel that differs from the reviewed ones.

## Five-minute proof

Python 3.10+ is required. The one-time `setup` step downloads Playwright
Chromium; everything after it is local.

<!-- adoption:portable:start -->
```bash
pip install iconflow          # or: uv tool install iconflow / pipx install iconflow
iconflow demo --setup --out iconflow-demo
```
<!-- adoption:portable:end -->

`demo --setup` fetches Chromium once, copies a real, already-reviewed family,
then runs `doctor` → `check` → `review` → `ship` against its packaged
source-bound receipt. Your first success is a genuine gated ship rather than a
render. Edit the copied
`master.svg` and re-run `ship` to watch it refuse the stale receipt.

Working from a checkout instead — contributors, or anyone who wants the brand
sources — no activation is required:

```bash
git clone https://github.com/snowyukitty/ai-iconflow.git
cd ai-iconflow
python -m venv .venv
```

```powershell
# Windows PowerShell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup.ps1
.venv\Scripts\python.exe -m iconflow doctor
.venv\Scripts\python.exe -m iconflow ship `
  --config brand/iconflow.toml --review brand/master-review.json `
  --out work/quick-start/icon-out
```

```bash
# macOS / Linux
sh ./scripts/setup.sh
.venv/bin/python -m iconflow doctor
.venv/bin/python -m iconflow ship \
  --config brand/iconflow.toml --review brand/master-review.json \
  --out work/quick-start/icon-out
```

That last command re-validates IconFlow's checked-in, source-bound review
receipt and builds 23 web, Tauri desktop, Electron, and tray files. It is a
reproducible engine proof, not a claim that a distinctive new identity can be
designed in five minutes.

The same proof is packaged as one command, `iconflow demo --out iconflow-demo`.
It copies the reviewed brand family — `master.svg`, `tray.svg`,
`iconflow.toml`, `master-review.json` — into that directory and runs `doctor` →
`check` → `review` (sheet + Review Lab) → `ship` against the bundled receipt; add
`--setup` to install Chromium first and `--json` for the machine-readable result.
Edit the copied `master.svg` and re-run `ship` to watch it refuse the stale receipt.

## Design and ship your own icon

Create the project brief and build contract first:

```bash
python -m iconflow init \
  --name "My App" \
  --app-intent "turn scattered research into a decision" \
  --user-job "compare evidence without losing context" \
  --essence proof \
  --personality precise --personality calm \
  --cliche sparkle --cliche checkmark \
  --targets web,tauri,electron,tray
```

Leave `--targets` out and `init` (0.7+) detects them from the project —
`src-tauri/`, a tray in the Tauri config or Electron main process, `android/`,
Capacitor, a web manifest or framework — and prints the evidence for each.

Then follow the design loop instead of jumping straight to export:

```bash
# Start from a technique family—not a finished stock logo.
python -m iconflow new flat-geometric --out work/my-app/a.svg

# After diverging, compare 2–3 real finalists and LOOK at the sheet.
# compare also prints each finalist's 16px budget (0.7+): cuts under 128 units,
# gaps that fuse, thin accents, and what survives at 16px.
python -m iconflow compare \
  work/my-app/a.svg work/my-app/b.svg work/my-app/c.svg \
  --out work/my-app/bake.png

# Promote the winner to master.svg, then prove it. With --config, check runs
# exactly the audit review and ship run (targets, background, scheme, sources).
python -m iconflow check --config iconflow.toml
python -m iconflow review --config iconflow.toml \
  --out work/my-app/review.png \
  --html work/my-app/review.html
```

No browser — a headless agent session, a managed browser that blocks the Lab?
`review --evidence` writes the same evidence as sheets plus `findings.json`,
and `score` walks the six axes into the receipt, refusing stale evidence and
requiring a reason per axis (0.7+, [`docs/REVIEW_CHECKLIST.md`](docs/REVIEW_CHECKLIST.md)):

```bash
python -m iconflow review --config iconflow.toml --evidence work/my-app/evidence
python -m iconflow score --config iconflow.toml --evidence work/my-app/evidence \
  --scores "legibility=4 distinctiveness=4 balance=4 color=4 scalability=4 craft=4" \
  --rationale legibility="16px zoom: one shape, the cut stays open" ... \
  --notes "weakest axis and the decisive change" --reviewer-name "<you>" \
  --out master-review.json
```

Read the 16px pixel zoom, visual silhouette, maskable crops, and target previews.
Score the six axes in the Review Lab only after looking, then export its
`master-review.json` receipt. The receipt binds the decision to the current SVG
and tray-source hashes, project name, selected targets, visual build transforms,
automated-warning state, scores, and notes.

The high-level ship command rejects stale/mismatched receipts, re-runs QA, and
refuses incomplete or sub-4 scores:

```bash
python -m iconflow ship --config iconflow.toml \
  --review master-review.json
```

For non-interactive automation, an explicitly `approved` `[review]` table in
`iconflow.toml` with the reviewed `source_sha256`, full `contract_sha256`, and
all six scores ≥4 remains a supported fallback. Any source, project, target,
color, Electron, color-scheme, tray-mode, or tray-source change invalidates it.

`build` remains available as a low-level, deterministic exporter when a caller
already owns its quality gate:

```bash
python -m iconflow build master.svg --out ./icon-out \
  --targets web,tauri,electron,tray \
  --name "My App" --theme "#191a20" --bg "#fff4e8" \
  --tray-svg tray.svg
```

Finish by recording the design. This is part of shipping, not optional cleanup:

```bash
python -m iconflow case new --slug my-app \
  --project "My App" --targets web,tauri,electron,tray \
  --essence proof --style flat-geometric \
  --device-family ownable-geometry \
  --device "one app-specific signature device" \
  --concept-lens verb-system \
  --cliche "sparkle / checkmark" \
  --first "legibility=3 distinctiveness=4 balance=4 color=5 scalability=3 craft=4" \
  --final "legibility=4 distinctiveness=4 balance=4 color=5 scalability=4 craft=4" \
  --iterations 2 \
  --lesson "Write one reusable, testable rule from the failed pass."

python -m iconflow case lint
python -m iconflow case stats
```

## The proof is visible

IconFlow's own mark is **Half Cat**: one cat in two halves. The left is crayon.
The right is its own 16px icon, drawn cell for cell, and it is the same drawing
at every size. At 16px the two sides match. Its editable master, linked tray and
launcher sources, receipt and built files live in [`brand/`](brand/).

The bake-off below puts it beside a finished flamingo, its own first drawing, a
cat with other plans and the pika it replaces, at every native size, in
silhouette and on dark:

![IconFlow brand bake-off: Half Cat beside a flamingo, its first drawing, a cat pushing a pixel off a desk and the earlier pika](docs/assets/concept-bake.png)

Its review sheet is the same artifact every consuming project gets from
`iconflow review`: actual-size renders on three surfaces, pixel zoom, alpha
footprint, visual silhouette, and adaptive crops. What failed on the way is in
[`casebook/2027-01-02-iconflow-half-cat.md`](casebook/2027-01-02-iconflow-half-cat.md).
The eleven drawings that did not become the mark are round eight of the
[Living Archive](https://ai-iconflow.com/archive/).

<img src="docs/assets/review-proof.png" width="760" alt="IconFlow review sheet for the Half Cat mark with actual-size, pixel, alpha, silhouette, and adaptive-crop evidence">

Its rubric, scored by the designer: 5 for legibility and scalability, 4 on the other four axes, `check` clean. The
previous mark, **Petal Haypile**, is kept in
[`brand/history/`](brand/history/petal-haypile/) and in the archive; the homepage
photographer is now the cat, sitting on the camera. The earlier **Flow Gate /
Proofed Flow** identity remains historical evidence and the fixed specimen used
for controlled technique comparisons; its case is
[`casebook/2026-07-13-iconflow-brand.md`](casebook/2026-07-13-iconflow-brand.md)
(historical rubric: legibility 4, distinctiveness 4, balance 4, color 5,
scalability 5, craft 5).

## Review Lab

`review --html` writes a self-contained artifact with no remote dependencies.
It brings the product brief and the thing being judged into one place:

- real 16–256px actual-size renders plus exact higher-size target transforms,
  on switchable light, dark, gray, and custom surfaces;
- pixel-zoom views that expose anti-aliasing and closed counters;
- alpha footprint and visual silhouette strips;
- adaptive circle, squircle, rounded, and safe-zone crops;
- browser, PWA, Tauri, Electron, tray, macOS template, and Android launcher
  (circle, squircle, themed, legacy) contexts;
- automated warnings beside the six-axis human rubric;
- a JSON review receipt for a gated workflow.

The static `review.png` remains useful in terminals, PRs, and agent sessions.
The Review Lab is the deeper decision surface—not a decorative gallery.

## What gets built

Targets can be combined; shared sizes render once.

| Target | Key output |
|---|---|
| `web` / `pwa` | `favicon.svg`, multi-frame `favicon.ico`, Apple touch icon, 192/512 and maskable PNGs, manifest, head snippet |
| `tauri` | Tauri desktop `icons/` PNG ladder plus multi-size ICO and ICNS |
| `electron` | `build/icon.png`, `.ico`, and `.icns`, with the same corner transform applied to native frames |
| `tray` | Color 16/32px PNGs, macOS monochrome template pair, optional TypeScript data URL module |
| `android` (0.7+) | Adaptive foreground and colour-resource background, Android 13 themed layer, legacy square and round icons in five densities, `mipmap-anydpi-v26` XML, Play Store icon |
| `ios` (0.10+) | Xcode `AppIcon.appiconset` with light, dark and tinted 1024 px icons derived from the master's `iconflow-background` layer (or a linked `ios_dark_svg`), an Icon Composer foreground layer, and install notes for Xcode, Expo, Capacitor and Flutter; compiled with Xcode's `actool` in CI |

`all` means the first five; `android`, `emote` and `ios` are asked for by name. One
maskable composition serves the PWA and Android crops, and `check`, `review` and
`ship` audit it on the configured background. A full-bleed mark that a circle
would crop does not have to deform: set `maskable_scale` or link a
`maskable_svg` in `iconflow.toml` (0.7+).

Web builds also support relative/static-site paths, richer manifest metadata,
Windows tiles, custom manifest keys, and additional head metadata. See
[`docs/OUTPUT_TARGETS.md`](docs/OUTPUT_TARGETS.md) for exact file sets.

For products with a full-card app icon, provide a semantic mark-only tray SVG
or stable foreground groups. IconFlow's template conversion can separate a
contrasting mark from a card, but an explicit tray source is the strongest
contract. [`brand/tray.svg`](brand/tray.svg) demonstrates the pattern.

## Moving a whole identity: the brand kit

A product's mark lives beyond its favicons. `iconflow brand build` (0.7+)
refuses an unapproved mark and, from `master.svg` plus an outlined wordmark,
writes lockups for dark and light grounds, app tiles, a clear-space and
minimum-size guide, and Open Graph, GitHub and banner cards, recording every
file in `brand-manifest.json`. When the mark changes, `iconflow brand sync
--project ../my-site` lists every file still carrying the old one — including
PNGs inlined as data URLs. See [`docs/BRAND_KIT.md`](docs/BRAND_KIT.md).

## Designing bigger: the detail ladder

Every rule IconFlow distilled is a compression rule — survive 16px, own two
pixels, one idea. That is why the marks are good, and it is also the ceiling:
the drawing that wins a 16px bake-off is, on a 1024px store plate, an
under-drawn 16px icon.

The ladder removes the ceiling without forking the source. A group says which
size regimes it belongs to, and nothing else changes:

```svg
<g data-lod="glyph mark plate"> the one idea, and the whole silhouette </g>
<g data-lod="mark plate">       the second reading                    </g>
<g data-lod="plate">            material: coursing, rim light, glow    </g>
```

| Rung | Sizes | Budget |
|---|---|---|
| `glyph` | ≤48px | one idea, and the entire outer contour |
| `mark` | 49–256px | a second reading inside that contour |
| `plate` | ≥257px | material, depth, surface |

Every built size is then rendered from its own rung — structurally, by deleting
what does not belong before the renderer sees it. The shipped `favicon.svg`
carries a generated `@media` layer that does the same thing in a browser, keyed
to the size the SVG is actually *drawn* at, so one vector file shows its plate
in a 512px preview and its glyph in a 16px tab. The two paths are asserted to
produce **identical PNG bytes** at every size, including both rung boundaries.

Adding detail must never become redrawing the logo, so `check` gates it: the
three rungs are rendered at one size and measured for outer footprint, visible
shape, optical centre and dominant hue. The one rule the gate enforces is
**the ladder grows inward** — every trait that defines the outer contour stays
on the `glyph` rung.

```bash
python -m iconflow ladder master.svg --sheet work/my-app/ladder.png
```

The proof sheet shows every delivered size beside its rung, the three rungs
compared with resolution removed, and a same-mark overlay where coral is
geometry the smaller rung invented. A source with no `data-lod` is *flat* —
a valid answer that behaves exactly as it did before, byte for byte.

Read [`docs/DETAIL_LADDER.md`](docs/DETAIL_LADDER.md) and the worked example in
[`examples/detail-ladder/`](examples/detail-ladder/), whose README records the
chimney collar the overlay caught and why it was removed rather than tuned.

## Distinguishable, not merely distinctive: the neighbourhood

Distinctiveness is a ship gate and the worst first-pass axis in the casebook,
and it is judged entirely by a human eye — because "is this mark distinctive?"
is not a question a tool can answer. "Is this mark distinguishable at 16px
from *these specific other marks*?" is, and it is exactly the test L9 asks a
person to run by squinting at a bake sheet: does the silhouette already mean
search, settings, home, a bar chart, a letter?

```bash
python -m iconflow neighbours master.svg --config iconflow.toml \
  --sheet work/my-app/neighbours.png
```

Every mark is reduced to a deterministic 16px **shape field** — a 16×16 grid
of occupancy plus pieces, holes, coverage and aspect — and compared by
normalised distance against a checked-in, content-addressed index of two
corpora: a **collision set** of deliberately plain generic forms (gear, bell,
folder, bar chart, `+ ✓ # π`, letterforms), and IconFlow's own published
marks. The radius was calibrated on collisions the casebook had already
recorded, not chosen by taste; the docs table also lists what it misses.

A project declares its own sets in `iconflow.toml`:

```toml
[neighbours]
avoid = ["../other-app/master.svg", "@collision"]   # the only set that gates
family = ["../suite/*/master.svg"]                   # supposed to be close; never compared
portfolio = ["../shipped/**/master.svg"]             # three inside the radius is a rut
```

`neighbour-collision` gates and names the mark it hit. The bundled corpus can
only advise (`neighbour-familiar`): the house corpus is a mirror, not a wall.
The sheet puts the candidate beside its nearest neighbours at real 16px, at
32px, and as the occupancy fields the distance was summed over. It is not a
trademark or clearance check, it does not measure distinctiveness, and the
human ≥4/5 gate stays exactly where it is.

Read [`docs/NEIGHBOURHOOD.md`](docs/NEIGHBOURHOOD.md) and the worked example in
[`examples/neighbourhood/`](examples/neighbourhood/), whose first draft measured
0.07 from a bar chart and was redesigned rather than re-thresholded.

## Start with a technique

```bash
iconflow styles
iconflow styles --gallery style-gallery.png
iconflow new cut-paper --out work/my-app/cut-paper.svg
```

Open the SVG. Three short comments tell you what the user is doing
(`Job`), which shape has to read at 16px (`Keep`) and where to start
drawing (`Swap`). In `cut-paper`, the centre fold of a book lifts a pair of
butterfly wings. For a field guide, try cutting a fern from the pages.

Each drawing is CC0. Change the subject to fit your product, add one
recognisable detail and review the result on its actual surfaces.
`new` keeps existing files unless you pass `--force`.
See the [twenty techniques](docs/STYLE_CATALOG.md) for examples.

## The casebook closes the loop

![Six distinct reviewed IconFlow cases with their exact native 16px assets](docs/assets/marketing/many-worlds-1200x630.png)

Each case stores the brief, concept lens, device family/detail, clichés avoided,
first and final rubric scores, review count, and reusable lessons. Aggregation
answers design-system questions that a directory of PNGs cannot:

- Which axis is repeatedly weak on the first pass?
- Is one signature-device family becoming IconFlow's own cliché?
- Are projects improving by the final review?
- Which lessons have not yet been distilled into the playbook or code?

```bash
python -m iconflow case list
python -m iconflow case lint --strict
python -m iconflow case stats
python -m iconflow case atlas --out case-atlas.html
```

The protocol is documented in [`docs/EVOLUTION.md`](docs/EVOLUTION.md). Raw
experience lives in `casebook/`; distilled rules live in `docs/LEARNINGS.md`;
mechanically enforceable lessons belong in the engine and its tests.

## Repository map

```text
brand/                      IconFlow's own master, tray source, review, and outputs
showcase/                   approved cross-theme masters, receipts, and web builds
website/                    static Cloudflare Pages launch site and reviewed assets
  i18n/                     translation catalogs and the binding glossary (5 languages)
website-redirect/           permanent compatibility redirect for the former host
casebook/                   structured evidence from shipped icons
docs/
  README.md                 the index: every document, grouped by the question it answers
  ARCHITECTURE.md           module layers, the review-to-ship chain, invariants a change keeps
  DESIGN_PLAYBOOK.md        geometry, color, 16px discipline, critique loop
  STYLE_CATALOG.md          20 technique families, selection, provenance
  LAUNCH_SITE.md            promotional-site narrative and acceptance contract
  PROMO_VIDEO.md            evidence-led film production contract
  promo/                    source-bound HyperFrames 60/30/15 storyboards
  SHOWCASE_PLAN.md          cross-theme icon production queue
  CONCEPTING.md             divergence, cliché filter, signature devices, bake-off
  REVIEW_CHECKLIST.md       six-axis shipping rubric
  SVG_TECHNIQUES.md         browser-tested SVG construction patterns
  DETAIL_LADDER.md          one source, three size regimes, and the gate that binds them
  OUTPUT_TARGETS.md         exact platform asset contracts
  WORKFLOW.md               config → receipt → gated ship contract
  RENDER_PLAN.md            reviewed pixels are shipped pixels
  TRUST.md                  what a receipt proves, and where trust comes from
  AGENT_CONTRACT.md         exit codes, the --json envelope, warning codes
  LEARNINGS.md              distilled rules from shipped cases
  EVOLUTION.md              record → measure → distill protocol
examples/                   end-to-end usage patterns
iconflow/                   renderer, QA, review, packaging, config, and CLI
templates/presets/          check-clean technique scaffolds
skills/                     the agent front door — installed by `iconflow skill install`
  iconflow/                 canonical open Agent Skill + Codex client metadata
  commands/                 /iconflow:icon and /iconflow:setup slash commands
  .claude-plugin/           Claude Code plugin manifest
.claude-plugin/             marketplace catalog for `/plugin marketplace add`
work/                       gitignored design-session evidence
AGENTS.md                   required procedure for agent designers
LICENSES.md                 the tier map: your output, tool, method, works
licenses/                   full CC0 / CC BY / CC BY-SA / CC BY-NC-ND texts
```

## Use IconFlow from your AI agent

IconFlow is built to be handed to an agent. The design procedure, the reference
documents it cites, and the gates that stop a generic mark from shipping all
travel with the package — so a session in *your* repository follows the same
rules this one does, without cloning anything.

**Claude Code — two commands.** The plugin carries the skill plus the
`/iconflow:icon` and `/iconflow:setup` slash commands:

```
/plugin marketplace add snowyukitty/ai-iconflow
/plugin install iconflow@iconflow
```

Then just ask for an icon, or run `/iconflow:icon a tool that turns scattered
research into a decision`. The agent installs the toolkit itself the first time.

**Codex, Copilot, and other open Agent Skills clients — one command.** From any
install of the package:

```bash
iconflow skill install
```

That deploys `SKILL.md` from the installed wheel into `~/.agents/skills/`,
`~/.claude/skills/`, and `~/.copilot/skills/`, and removes the superseded
`~/.codex/skills/iconflow/` copy (current Codex scans both user roots and does
not merge same-named skills, so keeping it would show a duplicate). Add
`--project` to install into the current repository instead, or `--dir` to name a
location. Automatic discovery remains client-dependent.

**Any other agent.** `iconflow skill print` writes the whole procedure to
stdout, `iconflow docs` lists every reference document, and
`iconflow docs CONCEPTING` prints one. Nothing requires a checkout:

```bash
iconflow docs                        # what is available
iconflow docs DESIGN_PLAYBOOK        # read one
iconflow docs --out ./iconflow-docs  # export the set
```

The canonical skill source is [`skills/iconflow/SKILL.md`](skills/iconflow/SKILL.md)
with Codex interface metadata in
[`skills/iconflow/agents/openai.yaml`](skills/iconflow/agents/openai.yaml) and
the Claude Code plugin manifest in `skills/.claude-plugin/plugin.json`. All
three version with the toolkit, and `iconflow skill install` is the single code
path the setup scripts use too, so a deployed copy cannot drift from the
source. Edit the canonical file and rerun the installer; never hand-edit a
deployed copy.

Agents that prefer a machine surface get the `--json` envelopes and the 0/1/2
exit codes in [`docs/AGENT_CONTRACT.md`](docs/AGENT_CONTRACT.md), and can prove
the whole engine in one command with `iconflow demo --out iconflow-demo`.

## Calling IconFlow from another project

Install this repository once into the toolkit venv:

```powershell
path\to\iconflow\.venv\Scripts\python.exe -m pip install -e path\to\iconflow
```

Then invoke the module from the consuming repository and keep its editable
`master.svg`, `iconflow.toml`, and case record with that project.

For a Windows shortcut that launches PowerShell, use the high-level helper; it
handles nested quoting and verifies CJK paths by reading the `.lnk` back:

```bash
python -m iconflow shortcut \
  --powershell-script "D:\app\launch.ps1" \
  --icon "D:\app\icon-out\build\icon.ico" \
  --workdir "D:\app" --name "My App" \
  --out desktop --content-address-icon
```

The content-addressed mode installs a SHA-256-named icon alias and implies
`--verify`, so changed icon bytes also change the shortcut's `IconLocation`
instead of relying on Explorer cache invalidation.

## Development

```bash
python -m pip install -e ".[dev]"
python -m iconflow doctor
python -m unittest discover -s tests
python -m iconflow case lint
python -m build
python scripts/verify_distribution.py dist/*
```

The engine uses `playwright` and `Pillow`; no external service or API key is
required. Runtime rendering validates bounded SVG/XML, blocks network and file
resources, disables JavaScript and service workers, and freezes animation. See
[`SECURITY.md`](SECURITY.md) for the reporting process and
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) for dependency and asset
provenance. The package, the CLI, the agent skill, and the product are all
called **`iconflow`** — one name, so `pip install iconflow` gives you an
`iconflow` command.

## Limits and reproducibility

- Installation and `iconflow setup` need network access; rendering and builds
  do not.
- Byte-for-byte determinism is scoped to the same normalized SVG, config, and
  Chromium/Pillow/IconFlow toolchain. Upgrade those components deliberately and
  review the resulting pixels.
- The `tauri` target covers desktop assets; Android launcher icons are the
  `android` target (0.7+) and iOS's the `ios` target (0.10). IconFlow does not
  write Icon Composer `.icon` documents (the format is unpublished); it exports
  the foreground layer to import. Tray template extraction is strongest with a
  dedicated mark-only SVG.
- IconFlow validates and rasterizes SVG; it is not a general-purpose sanitizer
  for republishing arbitrary source SVG on the web.
- Wheel builds are reproducible when `SOURCE_DATE_EPOCH` is fixed. Current
  setuptools sdists have identical file contents across local rebuilds but may
  differ at the archive level because generated member timestamps vary.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the design/evolution loop, how to run
the checks, and the case-recording protocol that keeps the system improving.
Release preparation is tracked in
[`docs/LAUNCH_READINESS.md`](docs/LAUNCH_READINESS.md).

## License

### The icons you make with IconFlow are yours

No attribution, no share-alike, no commercial restriction. Ship them, sell them,
trademark them. The technique scaffolds behind `iconflow new` are **CC0 public
domain** precisely so that a mark you evolve from one inherits nothing, and
applying the published method creates no obligation either — copyright covers
the playbook's wording, not the design rules it describes.

Run `iconflow license` any time for the authoritative summary, or
`iconflow license --json` if you are an agent that needs to quote it exactly.

### The repository is not under a single license

[`LICENSES.md`](LICENSES.md) is the map; each tiered directory carries its own
`LICENSE`, and full texts live in [`licenses/`](licenses/).

| What | Where | License |
|---|---|---|
| **Your output** | anything you design with IconFlow | **yours, no conditions** |
| The tool | `iconflow/`, `scripts/`, `tests/`, site code | [`Apache-2.0`](LICENSE) |
| Starting points | `templates/` scaffolds, files written into your project | `CC0-1.0` |
| The methodology | `docs/`, `casebook/`, `skills/` | `CC-BY-SA-4.0` |
| Brand & packaged imagery | `brand/`, `demo/`, `docs/assets/` | `CC-BY-4.0` + [trademark](TRADEMARKS.md) |
| The published corpus | `gallery/`, `showcase/`, `examples/`, `website/assets/` | `CC-BY-NC-ND-4.0` |

GitHub's sidebar shows "Apache-2.0" because that is what the root `LICENSE`
file says; it is reporting the tool tier. The written methodology stays open but
carries ShareAlike, so a work reusing that prose must credit IconFlow and stay
open too. The 149 Living Archive studies and the rest of IconFlow's finished
artwork are published as evidence, not as a free icon pack.

One thing IconFlow deliberately copies out is its **own** identity:
`iconflow demo` materializes IconFlow's own Half Cat family to prove the engine
against a real receipt, and writes a `LICENSE-NOTICE.md` beside it saying so. To
start your own design, use `iconflow init` and `iconflow new <preset>`.

The engine being Apache-2.0 means a modified fork inside a closed product is
permitted — that is the deal, and it is what makes the tool safe to adopt. What
a redistributor still owes is attribution: Apache-2.0 §4 requires them to keep
the license, keep the per-file notices, state that they changed files, and carry
`NOTICE`. Every source file carries an SPDX header so that obligation travels
with the code rather than only with the repository.
[`docs/PROVENANCE.md`](docs/PROVENANCE.md) records what that looks like when it
is honoured and when it is not.

Contributions need a DCO sign-off and a signature on [`CLA.md`](CLA.md). You keep
your copyright; the CLA is a license, not an assignment, and its purpose is
stated openly in its §6.

Attribution lives in [`NOTICE`](NOTICE); dependency provenance in
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

No license here grants permission to use the IconFlow name, logo, or official
project identity to brand or endorse a modified distribution, product, or
service. Truthful references and compatibility statements remain welcome; see
the [IconFlow trademark policy](TRADEMARKS.md) for the precise boundary.
