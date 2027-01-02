# Changelog

All notable changes to IconFlow are documented here. The project uses Semantic
Versioning for published releases; repository-only development before the
first published release remains under `Unreleased`.

## Unreleased

- IconFlow has a new mark of its own. Half Cat is crayon on the left and its own
  16px icon on the right, drawn cell for cell, and the crayon side winks. `iconflow demo` now carries this
  family. On the homepage the cat sits on the camera and jumps into the photo.
  The earlier pika stays in `brand/history/` and the archive.
- The Living Archive has an eighth round: twelve drawings from the search for
  this mark, among them a flamingo, a cat that pushes a pixel off a desk and a
  giraffe folded into a square. There are 149 studies now.
- A new page, `/half-cat/`, makes the mark a toy. Drag the crayon across the face
  and it turns from pixels to crayon. Mind the nose: the cat sneezes its pixels
  off, in the browser tab too, and one of them is always late coming home.
- The same page has a print of the cat at 4096 pixels. One of its pixels is wide
  enough there for a whole 16px icon, so each holds one: the gallery's hundred,
  and the cat in its own eye. Move the glass to meet them.
- Half Cat also moves. One 50 KB SVG without a script shows why it winks, and GIF,
  WebP and MP4 copies are made from that file.
- `brand build` draws a laddered master from the one rung each size calls for.
  Lockups, tiles and social cards used to paint every rung on top of each other.
- `apple-touch-icon.png` is cropped from the linked `maskable_svg` when there is
  one. A free-standing mark that fills its canvas used to be flattened edge to
  edge, and iOS cut its corners. Projects without a linked source get the same
  bytes as before; with one, review again before you ship.
- New tray template mode `knockout`: one source gives a coloured icon with dark
  eyes and a menu-bar template with open ones.
- `check`, `review` and `ship` no longer report `maskable-drift` for an exact
  copy of a free-standing mark drawn in two mid tones. The old reading split the
  picture by light and dark and lost the outline. A linked source now also passes
  when it is the same picture, colour by colour, at another size. A missing eye
  is still refused; a change under 2% of the picture is not seen.

## 0.11.0 - 2027-01-02

### Twenty new starting points

- Each of the 20 CC0 SVG starters now has its own subject. Bend a wire hanger
  in `line-mark`, light a balloon from the inside in `gradient-glow`, or balance
  fractions on a seesaw in `flat-geometric`. Job, Keep and Swap comments explain
  which parts to redraw. Run `iconflow styles --gallery styles.png` to compare
  the large drawings and their native 16px files on white and charcoal.
- Preset names, CLI syntax and output targets stay the same. Running
  `iconflow new` now copies different artwork. Keep your editable master if
  you need to reproduce an earlier result. Existing project files stay put.

### Design and review

- The playbook and the 0.11.0 agent skill start with an action or a physical
  contrast and one cue to protect at 16px. The new story guide shows how
  weight, a hinge or a tool mark can carry the story without a face.
- For a set, try a blind read of the small files before revealing the large
  artwork and names. The six scoring gates and receipt requirements still apply.

### On the website

- [The gallery](https://ai-iconflow.com/gallery/) keeps all 100 subjects and
  permanent links. Compare 94 redraws with their August originals at actual
  size, on two backgrounds and in silhouette. Six originals remain in place.
- A whale breaks through the [class photo](https://ai-iconflow.com/).
  Press the shutter to save any of five real 16px PNGs.
- [Explore the starters](https://ai-iconflow.com/how-icons-are-made/#svg)
  in English, Japanese, Traditional Chinese, Spanish or French. Old Simplified
  Chinese links redirect to their Traditional Chinese equivalents. The root
  defaults to Japanese in Japan and English elsewhere until you pick a language.

## 0.10.2 - 2026-12-31

`iconflow skill install` works again on Python 3.10 and 3.11. Built icon files
are unchanged.

### Website

The site follows a written design bar, `docs/DESIGN_DIRECTION.md` ("quiet
precision"): the product's real output is the decoration.

- The home hero opens with the mark at its true 16px size in a tab, climbs
  every native rung, and hands over to the vector at 128. Nothing is
  magnified, it waits until the stage is in view, and it respects reduced
  motion. Glows, orbits and floating ornaments are gone.
- One seven-item primary navigation on every page; a page's own sections
  sit in a quiet index rail. The navigation no longer wraps at desktop
  widths in English or Spanish.
- Shared tokens for tracking, leading, weight, text colour and radius,
  tuned for the system faces the CSP actually serves.
- Theme World cards show each icon's real tile on a tonally stepped card;
  Gallery cards keep the case number, the exact 16px proof and the
  permalink inside the card, and the study cards lead with real specimens.
- The 16px X-ray can wear the visitor's icon in the very tab it is open in
  (16 and 32px, local only, gone on reload).
- Home-only styles load from `home.css`, so other pages fetch about 7 KB
  less CSS, and the structured-data version is generated from the package.

### Changed

- The Review Lab draws the current mark in the site's design tokens, and
  the review and family proof sheets drop the decorative signal block from
  their headers.
- `case stats` prints the top eight of each list unless `--all` is given.

### Fixed

- On Python 3.10 and 3.11, an installed IconFlow could not read the nested
  skill file `agents/openai.yaml`: `iconflow skill install` stopped with an
  error and `iconflow doctor` reported an incomplete install. CI now installs
  the wheel on Python 3.10 as well; an editable install could not show this.

## 0.10.1 - 2026-10-20

A system-design review and polish (`docs/MILESTONE_v0.10.1.md`). Every built
file is byte-identical to 0.10.0.

### Fixed

- `ship --plan` refuses a receipt whose plan binding contradicts itself (its
  content identities or a file's byte hash disagree with the saved plan) as
  `plan-replay`; before, it could publish with `outputs.plan.verified: false`.
- `build` and `ship` refuse an output directory reached through a link or
  junction the project carries (`dist` linked elsewhere, `output =
  "dist/icons"`), resolving the path as the operating system will (`..`
  allowed) and recognising the project by directory identity — for a
  configured output, the repository holding the config; `ship` reports it
  after every gate, where a linked output was always reported. The 0.7
  single-target writers (`build.build_tauri` and its siblings) check the same.
- A missing Playwright is a runtime error (exit 2, one `--json` envelope), not
  a `SystemExit`; `shortcut` refusals exit 2.
- `check` audits one captured snapshot of its sources and reports that
  snapshot's hash.
- `check` reads the root `viewBox` as Chromium does (its number grammar,
  compared with Chromium's own parse): comma-separated, exponent and
  sign-separated forms are measured (a non-square one is reported), a nested
  element's `viewBox` no longer stands in for a missing root one, and an
  unusable value is reported. The attribute name is matched in any case, as
  the HTML parser that renders it reads it.
- A defect in IconFlow while computing a review's render plan is a runtime
  error instead of a silently unbound receipt, except one that surfaces as a
  plain `ValueError`, which still cannot be told from a refusal.
- Importing a saved plan reads each file bounded by its measured size.
- `LazyRasterizer` exits the context manager it entered.
- `doctor` fixes are lines a shell can run (a comment instead of a trailing
  parenthesis; PowerShell single-quoted literals and `&` before a quoted
  executable; POSIX single quotes).

### Changed

- The headless target sheet shows every emote size the pack ships (28, 56,
  112, 128), not only 28 and 56.
- A generated `iconflow.toml` for an `ios` project says the manual `[review]`
  fallback cannot ship iOS. Other projects' files are unchanged.
- The review's `source-changed` message says the sheets show the replaced
  version (they never mixed two).

### Documentation

- New `docs/ARCHITECTURE.md` (module layers, the review-to-ship chain,
  invariants, adding a target) with `tests/test_architecture.py` holding the
  code to its layer table; new `docs/README.md` indexing every document, with
  a test that keeps it complete.
- `WORKFLOW.md` describes the render plan, headless review, `plan-drift`,
  `ship --plan`, and the `ios` exception to the manual fallback.
- `TRUST.md`, `RENDER_PLAN.md` and `AGENT_CONTRACT.md` corrected where they
  promised more than the code did (source reads, path classes in `outputs`,
  `source-changed`, stale iOS files, unsupported iOS declarations).

## 0.10.0 - 2026-10-20

Milestone 0.10 (`docs/MILESTONE_v0.10.md`): semantic layers, and the iOS app
icon they make possible.

### Added

- **The `ios` target** (`docs/OUTPUT_TARGETS.md`, "ios"): an Xcode
  `ios/AppIcon.appiconset` with the 1024 px **light**, **dark** and **tinted**
  icons iOS 18+ asks for, `ios/icon-composer/mark.svg` (the foreground layer
  Icon Composer imports) and `ios/README.md` (install notes for Xcode, Expo,
  Capacitor and Flutter, written for exactly the files built). Light is opaque
  RGB at full bleed, dark is RGBA on transparency, tinted is opaque grayscale —
  validated on every build, audit and imported plan, because Xcode's `actool`
  compiles the wrong encodings without a word. Asked for by name; not in `all`.
- **Semantic layers are read.** `SVG_TECHNIQUES.md` §11 has asked authors to
  declare `id="iconflow-background"` since 0.5; from 0.10 the build stretches it
  to full bleed for the iOS light icon and removes it for the dark one (rendered
  in the dark colour scheme); tinted is the dark image over black as luminance,
  one fixed mapping. Only a declared layer counts — geometry is never guessed —
  and a declaration the build cannot honour fails with the rule it broke. An
  untagged master ships the light icon alone and iOS derives the rest.
  Whenever the master's mark ships on its own (the dark icon, the Icon
  Composer layer) it is first **proven by rendering**: on the 1024 px rung, in
  both schemes, the master must equal its card alone with its mark alone
  composited over it, up to rounding — so a mark that blends with, moves along
  or counts its card is refused whatever CSS does it.
- `build.ios_dark_svg` (a linked source drawn for the dark screen, captured,
  hashed and replayed like `maskable_svg`) and `build.ios_variants`
  (`"auto"` | `"system"`), with `iconflow build --ios-dark-svg/--ios-variants`.
- Audit codes `ios-dark-empty`, `ios-dark-contrast`, `ios-tinted-faint` and
  `ios-underivable` (gating) and `ios-variants-system`, `ios-light-flattened`,
  `ios-tinted-merge` (advisory), measured
  on the plan's own 1024 px files; cuts painted in the card's colour are not
  counted against the mark. `audit_frames` and `audit_provenance` gain
  `ios-light`, `ios-dark`, `ios-tinted`.
- An iOS row in the headless `targets.png` and an iOS card in the Review Lab,
  cut from the plan's files only: an appearance left to iOS is labelled, never
  drawn.
- `init` suggests `ios` from real iOS project evidence: an Xcode project built
  for `iphoneos`, Capacitor's, Flutter's or Tauri's iOS scaffold, or an Expo
  config with an `ios` section (never from a generated `AppIcon.appiconset`).
- `scripts/verify_ios_catalog.py` and a CI job on `macos-latest` that compiles
  generated sets with `actool` and checks what `assetutil` recorded for every
  appearance (Xcode 26.6 at the time of writing).
- The icon-size reference page gains an iOS section; Getting started names
  `ios` among the targets in all five languages.
- The skill (plugin 0.10.0) teaches the `ios` target, the declared card,
  `ios_dark_svg` and `ios_variants`.

### Changed

- 14 of the style presets with a card declare it `id="iconflow-background"`,
  so `iconflow new` scaffolds are iOS-ready (risograph's inks blend with its
  card, so it does not). Their renders are pixel-identical (both
  schemes, 16 to 1024 px, against 0.9.0); their SVG text, source hashes and any
  `favicon.svg` copied from them change, so a project re-scaffolded from a
  preset needs a new review. Existing masters are never touched.
- A ship whose targets include `ios` must carry the render plan it reviewed
  (`receipt-not-ready` otherwise): appearances nobody saw are not shipped.
- A build into a folder that still holds iOS files it does not write is
  refused before anything changes.
- `ios` alone does not raise `coverage-16` for a full-bleed square (nothing
  crops it); every other selection is checked as before.

### Unchanged, on purpose

- Built bytes of every older target are identical to 0.9.0: 156 files across
  the five 0.9 configurations, through `build()` and through the session `ship`
  uses. Receipts, contracts, plan parameters and `outputs.audit` gain iOS keys
  only when `ios` is a target, so no existing approval or evidence goes stale.

## 0.9.0 - 2026-10-19

Milestone 0.9 (`docs/MILESTONE_v0.9.md`): what was audited is what was
reviewed is what ships.

### Added

- **The audit reads the render plan.** With a plan, the probes that have a
  shipped counterpart — 16 and 32 px coverage and contrast, the maskable safe
  zone, a linked source's identity — measure the plan's own files instead of
  rendering them again; the rest render the captured source
  (`docs/RENDER_PLAN.md`, "The audit reads the plan"). Only untransformed
  master frames qualify, each checked for its real size; two disagreeing
  representations of one size refuse the plan rather than fall back.
- **One render session per command** (`iconflow/session.py`). `review` and
  `ship` start at most one Chromium (a context per colour scheme) and render
  each request once: a Review Lab review of the demo family went from nine
  browsers and 67 renders (19 of them repeats) in 10.7 s to one browser and 28
  renders in under 4 s; `review --evidence` from five browsers to one, and a
  flat `ship --plan` renders only what has no shipped counterpart.
- `--json`: `outputs.plan` gains `audited` and `audit_frames` (review and
  ship); `ship` gains `outputs.receipt_sha256` and reports `outputs.audit`
  even when blocked. `findings.json` gains `audit_provenance`, which `score`
  validates against the saved plan; receipts record
  `review_surface.audited_plan`.
- Review Lab receipts carry `review_surface: {kind: "review-lab"}`, the
  toolchain that generated the Lab, and an optional self-declared reviewer.
  Provenance only: no gate reads them.
- The Review Lab shows an **emote** target card (28, 56 and 112 px, the
  plan's own files); an emote-only Lab no longer says no target is selected.
- `docs/TRUST.md`: what a receipt proves and does not, why IconFlow does not
  sign receipts, and a repository policy that supplies an anchor.

### Changed

- **`ship --plan` audits the replayed bytes** (it rendered the current source
  in 0.8). On another machine its findings can now differ from `check`'s, on
  purpose: one measures what ships, the other the local renderer.
- **`ship` computes the plan before the audit**, because the audit measures
  it. The outcome is unchanged: warnings are still reported first and alone,
  then a plan that cannot be built or replayed, then drift, and nothing is
  written on any refusal. A QA-blocked ship now renders the plan before it
  refuses.
- Each source is read once per command, and while the command runs every
  reader of it — the sheets, the Lab, the receipt seed, every hash — sees
  those captured bytes. `ship` refuses a captured source that is not the one
  its approval names, and `review` refuses to write findings when a source
  changed while it ran (`source-changed`, exit 2), including a linked source
  that was a hard link to another and was replaced.
- A plan is used as audit evidence only when complete: a plan missing a file
  its targets ship, or a container frame (the favicon's 16/32/48, Tauri's
  ICO and ICNS sets), is refused, never measured around — in `ship` as a
  `plan-replay` refusal after a clean audit, like any plan that cannot be
  published.
- Every source a command reads is captured, also a linked source the
  selected targets do not build from but a review still shows; an unconsumed
  link to a missing file stays harmless.
- `score` holds `audit_provenance` to exactly the record an audit on the
  saved plan makes, judged by the inputs the configuration gives now, and
  proves the saved plan has exactly the configured source roles and plan
  settings. Evidence written by 0.8,
  which has no provenance, is still accepted as not audited; but its saved
  plan is now also checked against its sources and settings.
- A failure to compute a review's plan that is an integrity error
  (`PlanError`) now stops `review` (exit 2) instead of writing an unbound
  review; render failures still leave the review unbound, as before.
- A config's `[review]` scores no longer pre-fill a plan-bound Review Lab (a
  config approval names no pixels); without a plan they pre-fill only for the
  effective contract, command-line overrides included.
- `score` validates `--scores`, every `--rationale`, `--notes` and
  `--reviewer-name` before printing the axis walk, and refuses `--rationale`
  without `--scores` instead of ignoring it.
- A Review Lab draft is bound to the contract and the plan, not only to the
  SVG.
- Toolchain provenance reports the running code's version, not installed
  distribution metadata (a stale editable install had recorded 0.7.0).
- Built files are byte-identical to 0.8.0: 156 files across five
  configurations (flat and laddered; every target; linked maskable,
  monochrome and tray; optimisation off; dark scheme), through `build()` and
  through the session `ship` uses, against a `v0.8.0` checkout.

### Fixed

- A Playwright error (which is not a `RuntimeError`) escaped as a traceback;
  it is now an exit-2 `runtime` envelope.
- Two Review Lab drafts for the same SVG under different settings shared one
  saved score.
- `findings.json`, the receipt and a second opinion were hashed by
  reopening the file after validation; all three are now hashed from the
  bytes validated.
- Closing a renderer stops at nothing: the context, the browser and the
  driver are each closed even when the one before fails, and a cleanup
  failure never replaces the error that caused the cleanup.
- Malformed evidence (an origin, an evidence entry or a warning record of
  the wrong shape) is an exit-2 envelope, not a traceback.
- Website: emote downloads have accessible names ("Joy SVG", not 55 links
  called "SVG"); the emotes page links Icon sizes like the Forge; the Forge
  project kit's README gives the headless review path, not only the Lab.
- The skill (plugin 0.9.3) names 0.9.0 and teaches `outputs.plan.audited`,
  `outputs.receipt_sha256` and what a receipt does not prove.

## 0.8.0 - 2026-10-19

### Added

- **The render plan: the pixels you reviewed are the pixels that ship**
  (`iconflow/plan.py`, `docs/RENDER_PLAN.md`). Every file a build writes is
  computed once, in memory, from source snapshots read once, into an
  immutable plan with two identities: a content digest (decoded pixels, each
  ICO/ICNS frame, text with LF) and an exact-byte digest. `review` binds the
  plan it shows into the receipt (Lab and `--receipt-template`);
  `review --evidence` saves it as `DIR/plan/` and draws `targets.png` from
  its files; `score` inherits it and never renders one. `ship` renders again
  and blocks with **`plan-drift`** (exit 1) when anything differs, naming the
  changed, added and removed files — whatever the toolchain: a Chromium or
  Pillow upgrade explains drift, it does not approve it.
- **`ship --plan DIR`** publishes the reviewed bytes themselves, without
  rendering the shipped files again — the way a receipt made on one machine
  ships from CI on another. The directory is imported as a hostile artifact:
  links, unnamed files, duplicate JSON keys and non-portable paths are
  refused, sizes are bounded, and every identity is recomputed from the bytes
  read; it must match the receipt's byte digest, the current sources and the
  current settings (`plan-replay`, exit 1).
- `--json`: `ship`, `review` and `score` gain `outputs.plan`
  (`digest`, `artifact_digest`, `verified`, `bytes_verified`, `drift`, and
  `mode` for ship). Advisory `plan-unbound` for a receipt that predates plans.
  Receipts gain an optional `plan`; a malformed one is a configuration error.
- `brand build --ship` records the icon plan as `approval.icon_plan`, scoped
  to the icon files. A second opinion over a different plan is refused.

### Fixed

- **A failed build no longer leaves half an icon set.** `build()` writes
  nothing until every file is computed and staged; a commit failure restores
  the files it had replaced. (Not crash-atomic; `docs/RENDER_PLAN.md` says
  exactly what is and is not promised.) Its signature, return value and the
  bytes it writes are unchanged.
- The Windows tile preview used the background colour where the build uses
  the theme colour when no `tile_color` is set; `preview_assets` now takes
  `theme_color` and agrees with the build.
- **`maskable-drift` refused a correct maskable source for a card master.** A
  card master's figure is its card; the same mark composed full-bleed has no
  card, so 0.7 compared a card with a mark. The check now also reads the mark
  drawn on a plate — a near-square shape spanning most of the canvas, whose
  mark spans at least half of it — and compares it only with the other
  side's outline. A different mark still fails, including a glyph's counter
  against a standalone shape of the same form (regressions in
  `tests/test_plan_hardening.py` and `tests/test_maskable_identity.py`).

### IconFlow's own brand

- `brand/maskable.svg`: the master's paths on a full-bleed graphite field, so
  the PWA/Android icon fills the launcher's shape instead of showing the card
  inside a paper ring. Re-reviewed from headless evidence; the brand and demo
  receipts stay plan-unbound on purpose (they ship on every machine).
- `brand/wordmark.svg` and `brand/tagline.svg`: outlined from Inter 4.1 (SIL
  OFL 1.1) by `iconflow brand outline`; provenance in `brand/README.md`. The
  brand kit's card is now the repository's GitHub social preview
  (`docs/assets/github-social-preview.png`).

### Changed

- `assemble.ico_bytes`/`icns_bytes` (and `ico_frames`/`icns_frames`) and
  `htmlhead.web_meta_files` return what the existing writers write;
  `rasterize.svg_text_from_bytes` validates an SVG already read.
- The skill (plugin 0.9.1) teaches the plan, `plan-drift` and `ship --plan`.

## 0.7.0 - 2026-10-19

### Fixed

- **`check`, `review` and `ship` now give one answer.** All three resolve
  their inputs through `iconflow/audit.py` and run one shared audit. Before,
  `check --config` composed the maskable icon on white while `review` and
  `ship` used the configured `background_color`, so a full-bleed 3x3 grid on
  an ink background passed `check` and failed `ship` (found 2026-10-18).
  `check --config` now also takes the config's targets, colour scheme and
  linked sources; `ship` now renders its audit in the configured colour scheme
  instead of always light. `tests/test_audit.py` runs the three commands on
  one SVG and config and fails if any two audit different inputs or reach
  different findings. Every `--json` envelope reports the inputs as
  `outputs.audit`.
- **Every warning names its input and a fix.** Contrast warnings give the
  background hex, size, scheme and measured spread; the maskable warning
  names the composed source, scale and background and points at
  `maskable_scale` / `maskable_svg`.

### Added

- **The maskable composition is configurable.** `[build] maskable_scale`
  (0.5–1.0, default 0.8) and a linked `maskable_svg` let a square full-bleed
  mark pass the adaptive crop without rounding its corners. A linked source is
  gated on being the same mark (`maskable-drift`). The keys enter the review
  contract only when they change a shipped byte, so every 0.6 receipt stays
  valid.
- **`android` target.** Adaptive foreground layer and colour-resource
  background, Android 13 themed (monochrome) layer, legacy square and round
  launcher icons in all five densities, the `mipmap-anydpi-v26` XML, and a
  Play Store listing icon. The layer is mapped so the maskable safe circle
  lands on Android's 66dp circle, so one audit guards both; the themed layer
  comes from `monochrome_svg`, else `tray_svg`, and fails closed on a full
  card. Golden tests in `tests/test_android.py`; documented in
  `docs/OUTPUT_TARGETS.md` and on the icon-size reference. `all` is frozen at
  the 0.6 set so approved `all` receipts stay valid; ask for `android` by
  name. The Review Lab gains an Android card with circle, squircle, themed and
  legacy previews of the exact bytes.
- `docs/OUTPUT_TARGETS.md` records why iOS app-icon sets and MSIX tile assets
  are not targets yet.
- **Headless review.** `review --evidence DIR` writes the Review Lab's
  evidence as deterministic sheets (the contact sheet, a target-context sheet
  of the exact shipped bytes, the ladder and neighbourhood proofs) plus
  `findings.json`. `iconflow score` walks the six axes over it, refuses stale
  or edited evidence, requires a reason for every axis, and writes a receipt
  that records `review_surface.interactive_lab: false`. The gate does not
  move: `ship` re-checks the hashes and the 4/5 floor. A second opinion over
  the same evidence (`--second-opinion`) is recorded and its dissent reported
  as `second-opinion-dissent`; it never gates.
- **The 16px legibility budget.** `iconflow budget <finalists> --sheet` (and
  `compare`, under its sheet) measures what L15, L16, L20, L26, L28 and L31
  ask for: cuts under 128 units, separating gaps under 64, thin accents, how
  many cuts and parts survive at 16px, and how much of its card a tiled mark
  spans. Advisory only. Calibrated on 2026-10-18: it flagged 6 of 7 documented
  failing first drafts, and at least one finding on 43 of the 100 shipped
  gallery finals (which, inspected, do lose what it says they lose).
  No first-pass improvement is claimed yet; `case stats --since/--until`
  measures it as new cases arrive (`docs/LEGIBILITY_BUDGET.md`).

- **`iconflow brand`: the rest of the mark-promotion transaction (L45).**
  `brand build` refuses an unapproved mark (the receipt or approved config
  `ship` honours) and, from `master.svg` plus an outlined wordmark, writes
  horizontal and stacked lockups for dark and light grounds (SVG and PNG), app
  tiles, a clear-space and minimum-size guide, Open Graph / GitHub / banner
  cards and a review sheet, all recorded by SHA-256 in `brand-manifest.json`.
  When the mark changes, the old hashes move to `retired`, and `brand sync
  --project DIR` lists every file — including PNGs inlined as data URLs —
  still carrying one (`brand-stale`, exit 1). `brand outline` turns a local
  font into an outlined wordmark after checking its licence fields (optional
  `iconflow[brand]` extra for fontTools). `Rasterizer.render_rect` renders
  non-square documents. `docs/BRAND_KIT.md`.
- **`iconflow init` detects the targets** from the consuming project
  (`src-tauri/`, a tray in the Tauri config or Electron main process,
  `android/`, Capacitor, a web manifest, a web framework) and prints the
  evidence for each; interactive sessions confirm or edit. With no evidence
  it still proposes `web`, as before. `--targets` skips detection.
- **Developer experience seeds** (`docs/ISSUE_SEEDS.md`): `--help` ends with
  the exit-code matrix; `doctor` gives Linux the `--with-deps` Chromium fix
  and warns when `iconflow` is not on PATH; the case PR template says how to
  prove each box; `examples/README.md` shows an agent choosing presets from
  `styles --json`. `case stats --since/--until` restricts the report to a
  date window.
- **The skill teaches the whole 0.7 surface** (plugin 0.8.1): the Android
  target and its maskable/monochrome sources (step 5), the brand kit as an
  optional step 7b, the headless `review --evidence` + `score` path in
  `/iconflow:icon`, which also now runs `check --config`, every command that
  speaks `--json`, and what to do when the installed toolkit predates a
  command (upgrade it; never improvise a substitute for a gate). Its
  description now triggers on Android launcher icons and social cards.

### Hardened by an independent review

A sealed review of this branch by a different product (Codex, through Agent
Task Delegation) returned REQUEST_CHANGES with fourteen defects; all are fixed
and each has a regression in `tests/test_hardening.py`:

- **A namespace prefix no longer hides active content** — in `check` as well
  as the brand kit. `<s:script xmlns:s="http://www.w3.org/2000/svg">` and a
  prefixed `on*` handler were invisible to the safety scan, so such a script
  could have reached a shipped `favicon.svg`; this predates 0.7.
- `brand build` runs the same automated audit as `ship`, not only the
  approval check.
- The maskable scale is canonicalised once, so the contract binds the value
  every render uses; a `maskable_svg` that names the master is treated as a
  link everywhere; a linked source is held to the master's identity at the
  sizes Android renders it, not only at 512px.
- Brand composition: parsed, namespace-aware validation; no `<style>` in a
  wordmark; a styled master embedded as an image; root rendering attributes
  kept; only real id references rewritten (a colour like `#fff` was being
  corrupted next to an element with id `fff`).
- No writer follows a symlink or junction (kit, evidence, outline), and no
  scanner reads through one (`brand sync`, the manifest's tree hash).
- Headless evidence must contain the contact sheet and the target sheet and
  name only files inside its directory; malformed second-opinion scores are
  refused at load instead of crashing after a ship.
- `brand sync` no longer counts a stale icon tree as current or a restored
  mark as stale; the budget's "fused parts" message says parts merged *or*
  vanished, and a clean budget reads "no deficit detected", not a verdict.

### Evolution

- **Distilled the 20 open lessons** (EVOLUTION §3). Six new rules — L59 the
  noun lives in its proportions, L60 fuse the second element, L61 a round
  body is a face, L62 snap load-bearing edges to the 64-unit grid, L63 audit
  the crop on the real background and give it its own composition
  (mechanized), L64 grow a family against its tightest pair — folded into
  `CONCEPTING.md`, `DESIGN_PLAYBOOK.md` and `FAMILY.md`. Seven lessons
  extended L16, L27 (generalized to any row of equal repeats), L40, L49 and
  L56; two were rejected with reasons; one stays held for corroboration.
- **Seven cases admitted to the public casebook**, two of them renamed and
  relabelled because they carried private repository names; a new
  `2026-10-18-keyhole-grid-mark` case records this milestone's evidence.

### Migration

Nothing is required. A 0.6 `iconflow.toml` loads unchanged and its receipts
keep matching. Projects that relied on `check --config` auditing against white
will now see the warning `ship` always gave them.

## 0.6.0 - 2026-10-06

### Added

- **IconFlow emotes: 55 chat reactions, one family, public domain.**
  `emotes/` holds 32 faces, 10 hands and 13 symbols (grown from a first set
  of 24; `/emotes/` groups them by kind), drawn on the
  squircle IconFlow ships as its app-icon card — the set's signature device —
  with an ink outline that holds on light and dark chat and lines sized for
  22px. Every member passes `iconflow check`. CC0, so they can be uploaded
  anywhere. `/emotes/` shows them in light and dark chat and offers Twitch
  (28/56/112), Discord and Slack (128) and SVG packs, all generated by
  `scripts/build_emote_packs.py` through the same build target as the CLI.
  `docs/EMOTES.md` records the grammar and the platform sizes.
- **The emote hands are rebuilt the way faces are.** Each hand is now one
  silhouette with one outer rim and creases inside, instead of separately
  outlined fingers. At 28px their mass rose from 0.34 to 0.50 of the canvas
  and their ink share fell from 0.51 to 0.37, close to the faces' 0.65 and
  0.34. Distilled as L58 and enforced in `tests/test_family.py`.
- **`iconflow family`: the Family tier.** A set must be coherent and still
  every member its own mark. Members within 0.20 share a carrier (found from
  their 16px fields); siblings are compared on their residual from the
  carrier's median, and two that share more than two thirds of what sets them
  apart are `family-twins` (exit 1). `shapefield` is unchanged. The floor is
  provisional, and `docs/FAMILY.md` says why: it was checked against one set,
  where it caught the first-draft smile/wink. A sheet shows the closest pairs
  at 22 and 28px.
- **`--targets emote`.** Twitch's 28/56/112 and a 128 for Discord and Slack,
  each rendered natively; a file over its platform's upload limit fails the
  build. `all` still means the app-icon targets. The icon-size reference page
  gains a generated emote section.

- **Icon Forge is live at [ai-iconflow.com/forge/](https://ai-iconflow.com/forge/)**
  (deployed 2026-10-04, preview first). `scripts/forge_live_check.py` drives
  the deployed page against the edge's real headers, and `scripts/state.py`
  compares the live Forge scripts with the checkout.
- **Icon Forge, a 3D workbench at `/forge/`.** Stack, turn and cut six simple
  pieces on a three.js board, press Stamp, and the camera looks straight down
  at exactly the SVG master. One piece list drives both the 3D view and the
  SVG, so what is built is what exports. Live checks borrowed from the X-ray
  (16px merge, tray silhouette, framing, contrast, a brief's piece budget)
  coach while you build; the exported `master.svg` still goes through the
  IconFlow review. Undo/redo, briefs, a layer list that works without WebGL,
  local autosave, and share links that carry the design in the `#` fragment.
  Nothing is uploaded. three.js r169 is vendored under its version (MIT; see
  `THIRD_PARTY_NOTICES.md`) because the CSP allows only same-origin scripts.
  The module boundary (`model`, `checks`, `scene`, `forge`) keeps the Forge
  liftable into its own site later.

- **The Forge runs the neighbourhood.** `website/forge/shapefield.js` ports
  `iconflow/shapefield.py` constant for constant, and a sixth live check
  compares the design with the 39 generic forms of `@collision`: within the
  CLI's 0.12 radius with the same topology it *reads as* that form; within
  0.20 it is *close*, the band where the casebook's rejected stepped stack
  sat. A panel draws your 16px field beside the three nearest. The web copy
  of the forms is derived by `scripts/build_forge_collision.py --check`, the
  constants are compared in `tests/test_website.py`, and
  `scripts/forge_parity.py` (Chromium CI job) renders every form through the
  port and requires the index's fields back; they match exactly.
- **The Forge's contrast check is the CLI's.** It now runs `qa.py`'s own
  luminance-spread rule (16px on white and on dark, 32px on mid-grey), so a
  design that is ready in the Forge does not meet a contrast warning in
  `iconflow check`. `scripts/forge_parity.py` holds every worked example to a
  warning-free `iconflow check`.
- **A project kit hands the sketch to the CLI.** *Download project kit* zips
  a folder that runs as-is: `iconflow.toml` with the brief's intent, the
  palette and `avoid = ["@collision"]` (so `check` gates what the Forge
  showed), `master.svg`, `finalists/*.svg` for `iconflow compare`, and a
  README of the next commands. The zip is written in the browser by a small
  STORE writer in `website/forge/kit.js`.
- **Mirror, a tray kit, and a front door.** *Mirror* (or `M`) adds a twin of
  the selected piece across the vertical centre line. A kit made under the
  menu-bar brief now carries a mark-only `tray.svg` and turns on the `tray`
  target, so `iconflow build` emits real `trayTemplate.png` files from the
  sketch rather than a card's black square. The homepage hero links to the
  Forge, in all five languages.
- **The Forge has browser tests.** `tests/test_forge_browser.py` drives the
  page in Chromium under the production CSP parsed from `_headers`: first
  visit, undo/redo, share and export round trips, the kit (unzipped and its
  toml parsed), finalists, a phone viewport, and the no-WebGL fallback. It
  runs in the Chromium CI job.
- **Finalists A/B/C.** Keep up to three ideas and compare them at 16 and 32px
  on light and dark tabs; two finalists that are one shape at 16px are called
  one idea in two colours.
- **Worked examples instead of a magnifier.** The first-visit design was a
  generic magnifier, 0.150 from `@collision/magnifier`. It is now *Nap*, a
  cat asleep in a crescent, with *Tide*, *Relay* and *Dial* one menu away;
  each passes all six checks.
- **A cut is a hole in 3D.** Cut pieces render as a depth-only prism, so the
  card shows through from any angle instead of a dark puck sitting on top;
  Stamp view drops shadows so it matches the SVG exactly. Portrait phones get
  a wider lens instead of a cropped board.

### Changed

- **The README leads with what IconFlow is for.** It opens with the film and
  the creative promise: an icon that says what your app does and is still
  itself at 16px. The X-ray is a free second entry point.


- **The plugin version is the skill tree's version, and CI now enforces it.**
  Claude Code decides whether an installed skill is current by comparing the
  version string in `skills/.claude-plugin/plugin.json`. It had read `0.5.0`
  since 2026-08-21 while the skill itself gained the neighbourhood gate and the
  size-regime ladder, so `claude plugin update` answered "already at the latest
  version" on every machine that had installed it — truthfully, by its own
  rule, and wrongly in effect. A host was found on 2026-09-11 running the
  three-week-old copy with every check green.

  The manifest moves to `0.6.0` to carry the content that already shipped, and
  `scripts/check_plugin_version.py` refuses any future change under `skills/`
  that leaves the version where it was or moves it backwards. It runs in CI on
  every push and pull request. The plugin version tracks the skill tree, not
  the Python package: a consumer polling the manifest and one pinning
  `iconflow==x.y.z` are asking different questions.

### Added

- **The 16px X-ray: see what your icon becomes, in the browser.** `/xray/`
  takes an SVG, PNG or ICO and renders it at its real 16px in a light tab, a
  dark tab, and a macOS menu bar as a template image. It names the four
  failures that reach users:
  - a menu-bar black square;
  - shapes that merge;
  - a mark that fades on one tab theme;
  - framing that wastes pixels.

  It runs entirely client-side. The file becomes a `data:` URL, and the CSP
  forbids anything else, so nothing is uploaded. It needs no install and no
  account. Its result card is copyable, and the page's own social card was
  made by the X-ray.
- **A 45-second launch film, on the homepage.** Sixteen letter-on-a-square
  tiles flip into real Gallery cases. Then come:
  - the hero's real SVG and `iconflow compare` sheet;
  - the 22 real files of one `iconflow build`, under their own names;
  - five Gallery icons rising as their exact 16px rasters.

  No generated pixels stand in for product output. The source is
  reproducible in `docs/promo/xray-film/cut5/`: Blender scenes, timeline,
  narration and captions in five languages.
- **Film media is self-hosted and never enters git.**
  `scripts/film_publish.py build` turns a master into content-addressed
  deliverables (`website/media/film/`, gitignored):
  - AV1 WebM with film-grain synthesis;
  - an H.264 fallback from a grain-free render;
  - posters, and WebVTT captions in five languages.

  It records them in `docs/promo/film-manifest.json` and bundles them for a
  `film-vN` GitHub Release, from which `fetch` restores a fresh checkout.
  - `_routes.json` keeps `/media/*` out of Functions.
  - `deploy-site.ps1` refuses missing media, requires `206` range responses on
    `ai-iconflow.com`, and gains `-Preview`.
  - `scripts/state.py` reports whether the live film matches the manifest.


- **The neighbourhood — distinguishability against a named set.**
  Distinctiveness is a ship gate, the worst first-pass axis across 197
  recorded cases, and judged entirely by a human eye, because `qa.py` reasoned
  correctly that distinctiveness in the abstract is not mechanically separable
  from a good mark. So the tool flagged a live `<text>` monogram and went
  silent, and the casebook filled with what a person squinting at a bake
  sheet let through: an interlace that was a hashtag, rising blocks that were
  a bar chart, a bold H on a tile that was the letter H.

  "Is this distinguishable at 16px from *these specific marks*?" is a question
  with an answer. `iconflow/shapefield.py` is the instrument: the `glyph` rung
  rendered at 64px, split into figure and ground (a card is fingerprinted by
  the mark punched into it, a plain object by its outline), and area-averaged
  onto a 16×16 occupancy grid with pieces, holes, coverage and aspect beside
  it. Distance is normalised L1 over the grid; topology is reported beside it,
  never added to it. Neither position nor scale is normalised, because every
  master shares one 1024 grid and a mark that moves at 16px is a different
  mark at 16px. The module has no opinion about direction: the family tier and
  the frame tier will use it inverted.

  The radius was **calibrated on ground truth**, not chosen: the casebook's
  recorded collisions were reconstructed and measured — interlace/hashtag
  0.065, rising blocks/bar chart 0.071, H-on-a-tile/letter H 0.104 — against
  the redesigns that shipped (0.32 and beyond). The radius is 0.12, and
  `docs/NEIGHBOURHOOD.md` tables the three recorded collisions it does *not*
  catch and why it is not widened to catch them.

  `iconflow/neighbours.py` owns the semantics. The corpus has two halves, and
  the second was missing: thirty-nine deliberately plain generic forms — gear,
  bell, folder, bar chart, `+ ✓ ← # π`, letterforms, and the readings the
  casebook actually met — are now drawn in `iconflow/resources/collision/`
  (CC0, nobody's icon set), beside IconFlow's own published marks. Both are
  pre-indexed by `scripts/build_collision_index.py` into a checked-in,
  content-addressed `index.json` that carries fields only, never the artwork,
  and is drift-tested two ways: the browser-free matrix fails when a source no
  longer hashes to what the index recorded, the Chromium job when a rebuilt
  field moves more than two anti-aliased pixels in any cell or 0.03 in
  aggregate, or when more than 1% of entries change topology class.

  `iconflow.toml` gains `[neighbours]` with `avoid` (the only set that
  **gates**: `neighbour-collision`, and the message names the mark), `family`
  (supposed to be close; excluded from every finding), and `portfolio` (three
  inside the radius is `neighbour-house-rut`, the house-cliché signal measured
  on pixels). A hit against the bundled halves is `neighbour-familiar` and
  never blocks a build: the house corpus is a mirror, not a wall, and
  `avoid = ["@collision"]` is the one line that makes L9 a gate. `check
  --config`, `review --config` and `ship` run the audit whenever the table is
  present; a project without it is unaffected byte for byte.

  `iconflow neighbours master.svg --sheet neighbours.png` shows rather than
  scores: the candidate beside its nearest neighbours at real 16px, at 32px,
  and as the occupancy fields the distance was summed over, distances
  labelled, coral inside the radius. `--json` speaks the agent contract; `review` writes
  the same sheet beside its contact sheet without a new output key, because
  that envelope is frozen at schema 1.

  Stated in the docs in the same breath as the feature: this is not a
  trademark or clearance check and must never be read as one; it does not
  measure distinctiveness, and the human ≥4/5 gate stays where it is; it does
  not rank good icons. Worked example: `examples/neighbourhood/`, a first
  draft that measured 0.07 from a bar chart and was redesigned rather than
  re-thresholded, with the README recording why.

- **The detail ladder — one source, three size regimes.** Until now every rule
  IconFlow had was a compression rule: survive 16px, own two pixels, one idea.
  That is why the marks are good, and it was also the ceiling — the drawing
  that wins a 16px bake-off is, on a 1024px store plate, an under-drawn 16px
  icon, and the only way to design bigger was to fork the source and hope the
  two files stayed the same logo.

  A group now says which size regimes it belongs to — `data-lod="glyph mark
  plate"`, `"mark plate"`, `"plate"` — and every built size is rendered from
  its own rung: `glyph` at ≤48px, `mark` at 49–256px, `plate` at ≥257px. The
  reduction is structural, deleting what does not belong before the renderer
  sees it, so it is deterministic and testable without a browser. An element
  with no `data-lod` belongs to every rung, which is why all 197 recorded
  masters render byte-for-byte as they always did.

  The shipped `favicon.svg` cannot be pre-reduced — a browser draws that one
  file at 16px in a tab and 512px in a preview — so `build` writes it with a
  generated `@media` layer keyed to the size the SVG is actually *drawn* at.
  Its only rule outside a media block keeps the `plate` rung, so a renderer
  that ignores media queries falls back to the complete artwork rather than a
  blank icon. `tests/test_ladder.py` renders both paths at 16, 48, 49, 256,
  257 and 512px and asserts the PNG bytes are identical: a vector favicon that
  quietly disagreed with the PNGs beside it would be worse than no feature.

  Adding detail must never become redrawing the logo, so `check` gates it
  automatically for any source that opted in. The invariant measures two
  silhouettes, because an icon has two and a ladder can break either: the alpha
  *footprint*, and the *visible shape* found by splitting the render at the
  luminance boundary the drawing itself implies and keeping the minority side.
  Gating on alpha alone would have passed anything at all on a full-bleed card,
  which is most of the casebook. Seven stable codes — `ladder-annotation`,
  `ladder-empty-rung`, `ladder-footprint`, `ladder-silhouette`,
  `ladder-centroid`, `ladder-hue`, `ladder-subtraction` — enforce one rule:
  **the ladder grows inward.** Every trait that defines the outer contour
  belongs on the `glyph` rung; the rungs above it own only what happens inside.

  `iconflow ladder master.svg --sheet ladder.png` writes the proof a person
  reads: every delivered size beside its rung, the three rungs compared with
  resolution removed, and a same-mark overlay where grey is the larger rung,
  black is what survives, and every coral pixel is geometry the smaller rung
  invented. It speaks the `docs/AGENT_CONTRACT.md` envelope with `--json` and
  reports its measurements whether or not anything failed.

  The 16px stroke floor now scans the `glyph` rung rather than the whole
  document: a hairline that only exists at 512px cannot disappear at 16px,
  because it was never there.

  Reference: `docs/DETAIL_LADDER.md`. Worked example:
  `examples/detail-ladder/`, a kiln whose README records the chimney collar the
  same-mark overlay caught — a `mark`-rung element that cut the chimney off the
  dome, changing how the outer contour read from 49px up — and why it was
  removed rather than tuned.

  `review` writes the same proof as `<sheet>-ladder.png` beside its contact
  sheet whenever the source is laddered, so the mandatory review step cannot
  miss it. It is deliberately *not* a new `review` output key: that envelope is
  frozen at `schema: 1` and the PR Proof action rejects any other value, so the
  new structure lives on the new `ladder` command instead and every existing
  consumer keeps working unchanged.

  Not in this milestone: the renderer is still square by construction, so
  non-square large-format slots (social cards, store feature graphics, splash
  screens, print plates) remain out of scope. Those need a composition model,
  not a detail model, and mixing the two would blur both.

- A source-bound public adoption contract. `scripts/build_adoption.py` keeps
  the README, homepage, and Getting Started install-and-demo commands identical,
  while `scripts/state.py` now audits both that offline binding and the live
  PyPI long description for stale pre-release warnings.

- Six evidence-led campaign stills for route SEO and social sharing: four
  1200×630 cards plus 1080×1080 and 1080×1920 cuts. A network-isolated
  Playwright renderer builds them from exact project assets, writes a visual
  review board and source-bound SHA-256 manifest, and keeps the documentation
  and website copies byte-identical.
- A source-bound `/reference/tray-icons/` guide for the macOS menu-bar
  black-square failure. Its failure, automatic recovery, and dedicated-source
  outcomes are real `assemble.to_template` results, not redrawn diagrams; five
  evidence PNGs, the exact output table, Apple/Electron primary sources, eight
  FAQ answers, structured data, sitemap/headers/`llms.txt` discovery, and a
  route-specific 1200×630 social card are all drift-checked.
- The project self-audit now verifies the complete tray-reference page and all
  five evidence PNGs offline, and compares the deployed route alongside the
  existing icon-size reference.
- Route-specific Open Graph and Twitter images for Getting Started, the
  methodology, Gallery, and Archive, including localized image alt across all
  five site languages.
- Source-bound Snowy HyperFrames storyboards for 60-, 30-, and 15-second
  promotional-film cuts, with real block and motion vocabularies, slide-specific
  media targets, timing truth, central vertical-safe guides, and a mandatory
  human preview gate.

- **A reference page the tool generates about itself**, at
  `/reference/icon-sizes/`. Every icon file and frame size each target needs —
  web favicon, PWA manifest and maskable safe zone, Windows tiles, Tauri,
  Electron, macOS tray template — plus the paste-ready `<head>` block, the
  generated manifest, and nine FAQ answers.

  It exists because the site ranked for nothing. Twenty-four indexed URLs, all
  of them brand pages that convert someone who already knows what IconFlow is,
  and none of them containing the words a person in trouble actually types:
  *favicon.ico sizes*, *maskable icon safe zone*, *macOS menu bar icon black
  square*. That traffic went to tools whose size tables are human
  transcriptions, drifting quietly whenever a platform moves.

  `scripts/build_reference.py` reads `preview_assets`, `ICO_FRAME_ORDER`,
  `ICNS_FRAME_SIZES`, `TAURI_PNG_SPECS` and `assemble.maskable_asset` — the
  same code a real `ship` runs — so the published table cannot disagree with
  the tool. A build change that has not been re-rendered fails the website
  tests, and an output file the page does not describe fails the generator
  outright. That is the durable difference: every competing table on the web is
  a transcription nobody can date, and this one breaks CI before it can be
  wrong.

- **An animated README demo**, `docs/assets/demo.gif`, rendered by
  `scripts/render_readme_demo.py` from a checked-in transcript of a real run.
  `ship` builds 23 files; one control point moves in the master SVG; the same
  command refuses with a stale receipt. Ten seconds, no prose, and it shows the
  one thing no other icon tool does. Rendered through the same pinned Chromium
  as every other generated asset, and excluded from the wheel — half a megabyte
  of GIF has no business in a package that never displays it.

- **Structured data that describes the software.** `SoftwareApplication` on the
  homepage with category, platforms, requirements, install URL, feature list
  and `isAccessibleForFree`; `TechArticle` + `FAQPage` + `BreadcrumbList` on
  the reference page; `CollectionPage` + `ItemList` + `BreadcrumbList` on the
  four collection pages, three of which published none at all. Still no
  `offers` and no `aggregateRating`: nobody has rated or sold this, and markup
  for a rating that does not exist is the one kind of claim this site refuses
  to make everywhere else. The tests enforce both absences, and now also
  enforce a distinct, non-thin title and description on every indexed page.

- `docs/SEO.md` and `docs/PROMO_VIDEO.md`: the discoverability diagnosis with
  the queue of pages worth generating next, and the launch-film brief —
  including why the film uses real screen capture and HyperFrames rather than a
  video model, when the product's whole promise is that what you see is what
  shipped.

### Changed

- The shortest public proof now begins with the current PyPI wheel and
  `iconflow demo --setup --out iconflow-demo`, rather than requiring a source
  checkout and a repository-specific receipt path. A clean 0.5.0 installation
  completed `doctor` → `check` → `review` → `ship`, produced all 23 expected
  files, and passed every review gate; the website now demonstrates what the
  released package already does.

- Reframed the GitHub README as a visual storefront: the reviewed workflow
  campaign image now leads the page, the real stale-receipt animation serves as
  supporting evidence instead of the hero, and the native-size proof and case
  range appear beside the claims they substantiate. A contract test preserves
  that narrative order so future campaign work cannot remain hidden in an
  asset directory.

- **A self-audit that asks the world instead of remembering it.**
  `scripts/state.py` checks what is actually true — are the generated site
  artifacts current, does PyPI carry this version with resolvable attestations,
  does the repository look the way the docs say, and **does the deployed site
  still serve what the repository holds**. That last one is a failure nothing
  else here could see: a perfect commit and a two-day-old Cloudflare deploy are
  indistinguishable from inside a checkout, and the first run found exactly
  that.

  It writes `docs/STATE.md` with `--write`, speaks the `--json` envelope from
  `docs/AGENT_CONTRACT.md`, and follows one rule throughout: a probe that could
  not run reports UNKNOWN, never PASS. A tick meaning "I could not check" is
  worse than no tick. An open owner gate is reported and never fails the run,
  because a gate is a decision waiting on a person rather than a defect.

- **`LAUNCH_READINESS.md` rewritten to hold only what cannot drift.** It had
  become the exact thing IconFlow exists to refuse. On the morning of
  2026-08-25 it still said the `iconflow` name "returns 404, so both are still
  free" — three days after 0.5.0 was published from this repository — and in an
  adjacent bullet announced the repository was public while quoting `gh repo
  view` reporting it `PRIVATE`. It listed twelve topics when there were twenty.

  Nobody lied; a person ticked a box and the world moved. So the file is now
  the *record* — a dated history table, the licensing reasoning, the market
  position, the known limits — and every live-state claim defers to
  `STATE.md`. `tests/test_state.py` fails if a status checkbox reappears there,
  because a checkbox is a condition asserted as of whenever someone last
  looked, and nothing re-checks it.

- **The reference page stopped being rewritten at the CDN.** Three of the
  filenames it publishes — `icons/128x128@2x.png`, `tray/tray@16.png`,
  `tray/trayTemplate@2x.png` — read as email addresses to Cloudflare's Email
  Address Obfuscation, which is on by default. It replaced all three at the
  edge with `[email protected]` links and injected a decoder script. The
  repository was correct and the served page was wrong, so a developer copying
  a filename off the one page built never to lie got a file that does not
  exist. Nothing in the repository could see it; the self-audit found it on its
  first run against a fresh deploy.

  `&#64;` parses to the same character for a reader, a copy-paste and a
  crawler, while matching no email pattern in the raw HTML. The generator now
  emits it, and refuses to write a page carrying a literal `@` outside the
  JSON-LD block — where `@context` and `@type` must stay literal to parse.

- **`docs/STATE.md` is excluded from the wheel.** It is a report about *this
  repository* at the moment it was generated — open gates, whether the deployed
  site is current, whether CI is green. Frozen into a package it becomes a
  stale answer to a question the reader never asked, listed by `iconflow docs`
  beside the methodology, which is the exact drift the report exists to end.

- **A lint gate pinned to the oldest supported Python.** A backslash inside an
  f-string expression is legal from 3.12 and a `SyntaxError` on 3.10. One
  reached `main` in this very changelog's previous entry: green on a 3.12
  machine, red minutes later on a single leg of the CI matrix. `ruff` reports
  syntax errors against `target-version` regardless of which rules are
  selected, so a deliberately narrow rule set — undefined names, unreachable
  branches, broken comparisons, dead imports — buys that whole class of failure
  for a job that finishes in under a minute. Restyling 250 existing files would
  have buried the signal; the two dead imports it did find are gone.


- `robots.txt` now carries an explicit `Allow: /reference/` inside the named
  training-crawler block. The line is deliberate, not a loosening: the CC BY-SA
  methodology and the CC BY-NC-ND artwork stay out of bulk collection, while
  tables generated from Apache-2.0 code that describe other people's platforms
  stay open to the answer engines that will be asked these questions. `llms.txt`
  says the same thing in the terms it publishes.

- The repository's GitHub topics went from 12 to the maximum 20, and the
  reference route is linked from the homepage, from every footer including the
  four translated language trees, and from the sitemap.

### Fixed

- **CI on main is green again.** Since 2026-09-11 a test demanded the plugin
  version equal the package version, contradicting the rule that introduced
  it. `scripts/check_plugin_version.py` also lacked its SPDX header.
- **A media-only Release no longer runs CI or starts the PyPI publish.**
  `film-*` tags are ignored by CI, and the publish job runs only for `v*`
  releases.

## 0.5.0 - 2026-08-22

First public release. IconFlow had been developed in a private repository since
2026-06-23; this is the version that made it installable.


### Added

- **The distribution is now `iconflow`, renamed from `ai-iconflow` before any
  upload.** `pip install iconflow` gives you an `iconflow` command — the
  property the entire adoption story rests on, since an agent told to use
  IconFlow types the obvious thing first. The CLI, the product, the agent skill,
  the Claude Code plugin, and the slash commands were all already called
  `iconflow`; the distribution was the only piece out of step, and the `ai-`
  prefix additionally misdescribed a toolkit that deliberately has no image
  model and no API key. The README's claim that the package "remains named
  `ai-iconflow` for compatibility" was compatibility with nothing: nothing had
  ever been published.

  123 references across 36 files, done before the name could become permanent —
  PyPI has no rename. The domain `ai-iconflow.com`, the GitHub repository
  `snowyukitty/ai-iconflow`, and the Cloudflare Pages project keep their names;
  none of them has to match the distribution. The translation catalogs needed no
  work, because the one user-visible occurrence sits inside a `<code>` element
  that `build_i18n.py` carries as a placeholder — 708 strings still verify
  across four languages.

- **Per-file attribution across the whole source tree, and a CLA.** The engine
  stays `Apache-2.0` — a modified fork inside someone else's closed product is
  permitted, and that permissiveness is what makes the tool safe to adopt. What
  a redistributor still owes is attribution, so every one of the 41 Python files
  now carries `SPDX-License-Identifier: Apache-2.0` and a copyright line.
  `NOTICE` binds a distribution; a per-file header travels with an individual
  file, which is what makes a stripped copy identifiable later. Apache-2.0 §4
  obliges a redistributor to keep those notices, to say that files changed, and
  to reproduce `NOTICE` — and a fork produced by pointing an agent at the
  repository typically drops all of it. `docs/PROVENANCE.md` §3b writes down
  exactly what is required, which distinctive gate codes survive modification,
  and the asymmetry that matters: the engine is Apache, but the playbook is
  CC BY-SA and the proof corpus is CC BY-NC-ND, so copying the code gets the
  mechanism without the method.
- [`CLA.md`](CLA.md) — contributors keep their copyright (it is a license, not
  an assignment) and grant the right to **relicense**, so one outside pull
  request cannot freeze IconFlow's licensing permanently. §6 states the reason
  openly rather than leaving it implied. Wired into `CONTRIBUTING.md`, both PR
  templates, and `LICENSES.md` §8; `tests/test_licensing.py` fails if a source
  file loses its header or a referrer loses the link.

- **A three-tier licence split, built so that the icons users make stay theirs.**
  The repository is no longer under one licence, and
  [`LICENSES.md`](LICENSES.md) is the map: the engine, scripts, and site code
  stay `Apache-2.0`; the technique scaffolds in `templates/` become `CC0-1.0`;
  the written methodology in `docs/`, `casebook/`, and `skills/` becomes
  `CC-BY-SA-4.0`; IconFlow's product mark and the imagery that ships inside the
  package — `brand/`, `demo/`, `docs/assets/` — becomes `CC-BY-4.0` on top of
  the existing trademark policy; and the published corpus that does *not* ship —
  `showcase/`, `gallery/`, `examples/`, and the 137 Living Archive studies —
  becomes `CC-BY-NC-ND-4.0`. Each tier carries its own `LICENSE`, 241 files
  carry an SPDX header, the full texts are vendored in `licenses/`, and the
  wheel declares `Apache-2.0 AND CC0-1.0 AND CC-BY-SA-4.0 AND CC-BY-4.0` —
  every one a free licence, so the distribution stays packageable. Nothing
  noncommercial is shipped; the identity is protected by trademark, which is
  the right instrument for it.
- **The scaffolds are CC0 for one specific reason, and it is load-bearing.**
  Under `Apache-2.0` an icon evolved from `iconflow new flat-geometric` would
  technically be a derivative work owing attribution and a licence copy when
  shipped. `CC0-1.0` removes that chain: **no attribution, no share-alike, no
  commercial restriction reaches through the tool into anything a user
  designs**, and applying the published method creates no obligation either
  because copyright covers the playbook's wording, not its design rules.
  `LICENSES.md` §1, `NOTICE`, the README, the agent skill, `/llms.txt`, and the
  new `iconflow license` (with `--json`) all say so, and
  `tests/test_licensing.py` fails the build if a restrictive tier ever leaks
  into a user-facing resource.
- `iconflow new` now **strips the licence header** from the scaffold it copies.
  Left in, it rode `master.svg` all the way into the `favicon.svg` a user serves
  in production — an IconFlow URL embedded in someone's shipped asset, which is
  precisely the attribution §1 promises never to require. The CC0 grant is
  printed to the terminal instead, where it is information for the person rather
  than for their visitors' browsers.
- `iconflow demo` writes a `LICENSE-NOTICE.md` beside the family it
  materializes, because that one command deliberately copies **IconFlow's own
  product mark** into a directory the user chose. It says what the directory
  holds, that it is not a starting point, and which commands are.
  `iconflow docs --out` likewise reports that its export is CC BY-SA reference
  material to keep out of version control.
- The Remix Lab bends IconFlow's actual product mark, so its output carries the
  mark's own `CC-BY-4.0` — derivatives and commercial use allowed, attribution
  required — stated on the site in all five languages, in `brand/LICENSE`, and
  in `LICENSES.md` §5. A no-derivatives term on something a visitor was invited
  to remix would be dishonest; an unconditional CC0 grant on output derived from
  the official logo would be too broad, and the lab now points anyone who wants
  a start with no conditions at all to the CC0 scaffolds behind `iconflow new`.
  `examples/community-case/` *is* carved out to CC0, because that fixture exists
  to be copied and a no-derivatives term on a template is a contradiction.
- **Two adversarial reviews (Codex `gpt-5.6-sol`, Grok `grok-4.6`) attacked the
  split before publication and found real holes, all closed here.** The
  scaffold's own licence header was riding `master.svg` into the `favicon.svg`
  users serve; `LICENSES.md` §1 claimed *every* file the toolkit writes is CC0
  when `docs --out` and `skill install` write CC BY-SA reference material;
  `CONTRIBUTING.md` still declared all contributions Apache-2.0, which would
  have re-created the very problem CC0 on the scaffolds exists to avoid; the
  `demo` notice could be suppressed by a pre-planted symlink; and `robots.txt`
  was blocking the on-demand fetchers that agents use on a person's behalf,
  which costs discovery and does nothing about training. §1 now also carries an
  explicit catch-all: any IconFlow boilerplate embodied in a generated artifact
  is supplied under CC0, and the section states plainly what no licence can
  promise — that an icon is copyrightable, registrable, or clear of other marks.
  `tests/test_licensing.py` runs a real `build` and fails if any produced file
  contains an IconFlow notice, URL, or SPDX tag.

- **Provenance that makes copying provable rather than preventable.** All 137
  published archive studies carry an RDF `<metadata>` block naming the work,
  its author, its licence, and its canonical URL; `scripts/build_archive.py`
  writes it and `--verify-only` fails without it.
  [`docs/PROVENANCE.md`](docs/PROVENANCE.md) records the evidence trail, a dated
  registry of the coined terminology that fingerprints this corpus, how to check
  a suspected copy — and, plainly, what none of this can do.
- `website/llms.txt` states terms for AI systems and doubles as an agent-facing
  index; `robots.txt` asks named training crawlers to stay out of `/archive/`,
  `/gallery/`, and `/how-icons-are-made/` in every language while leaving the
  front door and `/getting-started/` open to everyone, because being found by
  agents is the point. Both are voluntary, and both say so.
- `NOTICE` became substantive. Apache-2.0 §4(d) obliges every redistributor to
  reproduce it, so it is the one attribution a fork cannot quietly drop: it now
  carries the maintainer attribution, the per-directory licence map, the
  trademark reservation, and the user-output carve-out.
- `CONTRIBUTING.md` gains the tier table, the rule that new files carry an SPDX
  header, and a Developer Certificate of Origin sign-off requirement
  (`git commit -s`) so the copyright chain stays clean enough to enforce.

- **A one-command front door for other people's agents.** IconFlow ships as a
  Claude Code plugin: `/plugin marketplace add snowyukitty/ai-iconflow` then
  `/plugin install iconflow@iconflow` installs the design procedure plus the
  `/iconflow:icon` and `/iconflow:setup` slash commands. The catalog is
  `.claude-plugin/marketplace.json` and the plugin itself is the `skills/`
  directory (`skills/.claude-plugin/plugin.json`), so the published plugin is
  five files rather than the whole repository, and its skill *is* the canonical
  `skills/iconflow/SKILL.md` — there is no second copy to drift.
- `iconflow skill install|print|path`: deploys the Agent Skill into
  `~/.claude/skills/`, `~/.agents/skills/`, and `~/.copilot/skills/` (and clears
  the superseded `~/.codex/skills/iconflow/` duplicate) **straight from the
  installed package**, so a Codex or Copilot session no longer needs a clone to
  get the procedure. `--project` writes into the current repository and `--dir`
  names a location. `scripts/setup.ps1` and `scripts/setup.sh` now call this one
  command instead of each maintaining its own copy of the discovery-root list —
  the place those two scripts were free to drift apart.
- `iconflow docs [NAME] [--out DIR] [--path] [--json]`: lists, prints, or
  exports the packaged reference documents the procedure cites. An agent that
  installed a wheel used to need
  `python -c "from importlib.resources import files; ..."` and a walk through
  `site-packages` to read `DESIGN_PLAYBOOK.md`; it now runs
  `iconflow docs DESIGN_PLAYBOOK`. `doctor` verifies the packaged skill along
  with the other resources, and the wheel carries `SKILL.md` and its Codex
  metadata under `iconflow/resources/skill/`.
- Two independent reviews of the front door (Codex `gpt-5.6-sol` and Grok
  `grok-4.6`, sealed read-only ATD delegations) found the same defects, all
  fixed here: the source-checkout branch of resource resolution now demands
  this project's own `pyproject.toml` beside the package before it is trusted,
  so an unrelated distribution's top-level `site-packages/docs` can no longer
  shadow the packaged playbook; `importlib.resources.files(None)` silently
  resolving to IconFlow's own package turned an unknown resource set into a
  wrong answer instead of an error; `skill install` reads every packaged file
  before writing any destination, so a broken install fails closed rather than
  leaving an empty skill directory that shadows a working one; the superseded
  `~/.codex/skills/iconflow/` deployment is retired by deleting only the files
  IconFlow wrote and then removing the directory only if nothing else is left,
  instead of an unconditional `rmtree`; every deployed write refuses to follow
  a symlink out of its target; and `--path` reports honestly when an install
  keeps resources inside a zip rather than printing a path nothing can open.
- The skill was rewritten for an agent working in **someone else's**
  repository. It no longer resolves a two-mode `<AI_PROJECTS>/iconflow`
  placeholder against the maintainer's private workspace layout: the runner is
  `iconflow` on PATH, reference documents come from `iconflow docs <NAME>`,
  drafts go to the consuming project's `work/<slug>/`, and cases land in its own
  `./casebook`. Both reviews caught the same two regressions in that rewrite
  and both are repaired: the PyPI warning now leads with a hard stop *before*
  any index install command, because an agent runs the first command it reads;
  and the guardrails the old procedure carried — one bold idea on the 1024 grid
  inside the safe area, reporting the brief's essence, and the rule that a
  recolored preset is not a finished icon — are back. The managed-browser
  fallback used to strand an agent by describing the approved-config route and
  then telling it to `ship --review` anyway; it now names both routes exactly.
  `tests/test_agentkit.py` fails the build if a workspace path, a `cd` into the
  toolkit, a dropped quality gate, an index install command that precedes its
  warning, or a broken exemplar image link comes back.

- **The site speaks five languages.** English under `website/` stays the source
  of truth; `scripts/build_i18n.py` extracts every translatable string into
  `website/i18n/en.json` (keyed by a slug plus a hash of the English text, so a
  copy edit invalidates its translations instead of silently keeping a stale
  one) and renders `/es/`, `/ja/`, `/zh-hant/`, and `/zh-hans/` copies of `/`,
  `/getting-started/`, `/how-icons-are-made/`, `/archive/`, and the 404 page.
  The build **fails closed**: one missing key drops that whole language rather
  than mixing English into a translated page, and a translation that loses a
  markup placeholder or a `{size}`/`{count}` token is rejected the same way.
  Every page carries the complete `hreflang` set with `x-default`, a canonical
  URL in its own language, a language switcher in the header and footer, and a
  matching `sitemap.xml` entry with `xhtml:link` alternates; `_headers` gains a
  revalidation stanza per language route. Inline markup inside a sentence
  survives translation as numbered placeholders, so commands such as
  `iconflow check` stay verbatim inside translated prose. Copy that used to be
  hard-coded in `app.js`, `archive.js`, `playground.js`, and one CSS
  `content:` rule now lives in `data-*` attributes on the markup, which is what
  makes it translatable at all. CJK typography uses installed system faces only
  (no webfont: `font-src 'self'`) and resets the Latin display tracking.
  Evidence is never translated — the 137 archive readings, mark names, file
  names, hashes, and score strings stay exactly as they ship, and the build
  now **fails closed when a translation drops one**: if the English says
  `Chromium`, `master.svg`, `PyPI` or `16px`, every language has to say it too.
  Terminology, honesty rules, and per-language style are pinned in
  `website/i18n/GLOSSARY.md`, whose terminology table is parsed by
  `--status`, which reports per-language adherence so a term splitting into two
  renderings surfaces as a number instead of waiting for a reader to notice.
  A controlled four-model benchmark (111 curated zh-Hant strings, one prompt,
  candidates shuffled per string, mapping withheld until the picks were
  recorded) settled the drafting comparison and, more usefully, exposed
  consistency defects in the shipped catalogs that string-by-string review had
  missed; `docs/I18N_PLAN.md` records the method, the numbers and the caveats.

- **Agent Contract v1** (`docs/AGENT_CONTRACT.md`): `doctor`, `check`, `review`, `ship`, and `demo` accept `--json` and emit exactly one envelope on stdout (`schema`, `command`, `status`, `exit_code`, `warnings`, `advisories`, `outputs`, `errors`) with human lines on stderr. QA warnings now carry stable codes (`svg-safety`, `viewbox`, `stroke-floor`, `coverage-16`, `contrast`, `maskable-detail`, `distinctiveness-text`; advisory `tray-template-featureless`), `ship` blocks report `receipt-stale-source`, `receipt-stale-contract`, `receipt-not-ready`, `score-below-floor`, or `qa-warnings`, and every `doctor` FAIL carries a copy-paste `fix` (Chromium: the exact `<python> -m iconflow setup`). The exit-code matrix is pinned to `0` ok / `1` blocked by an IconFlow gate / `2` usage, configuration, or runtime failure: `review` now exits `1` when automated QA warnings exist, `check` with only advisories exits `0`, and an incomplete, unapproved, or stale approved-config fallback is a gate block (`1`) rather than a configuration error. Successful ships report Review Packet v1 provenance (`toolchain`, and `artifacts` / `reviewer` when a receipt carries them; unknown receipt keys are tolerated). `review --receipt-template receipt.json` writes an unscored, source-bound receipt an agent can score and pass to `ship --review`.
- `iconflow demo --out DIR [--setup] [--json] [--force]`: materializes the packaged, already-reviewed brand family (`iconflow.resources.demo`, copied from `brand/` into `demo/` and shipped on the wheel via `importlib.resources`) and runs `doctor` → `check` → `review` (sheet + Review Lab) → `ship` against the bundled receipt, reporting each step and the worst exit code. Editing the materialized `master.svg` and re-running `ship` fails closed with `receipt-stale-source`.
- The **PR Proof GitHub Action** (`.github/actions/proof`, wired by `.github/workflows/icon-proof.yml` on `pull_request` for `**/*.svg`, `**/iconflow.toml`, and receipts): installs the pinned package, caches Playwright Chromium, runs `check --json` and `review --json` for every touched `iconflow.toml`, validates the receipt read-only through `scripts/proof_receipt.py` (`receipt-stale-source` / `receipt-stale-contract`), uploads the review sheet, writes a job summary parsed only from the Agent Contract envelopes, and fails on a QA warning or stale receipt with `contents: read` and no secrets. Documented in `docs/PROOF_ACTION.md`.
- The contributor funnel: a checkbox-driven case PR template (`.github/PULL_REQUEST_TEMPLATE/case.md`), the minimal receipt-bound `examples/community-case/` fixture (Keepsake Knot), a CONTRIBUTING "First 30 minutes" section with the install table and case lane, `docs/ISSUE_SEEDS.md` with eight bounded good-first-issue drafts, and skill/AGENTS wording that resolves `iconflow` on PATH first with the checkout as contributor mode.
- A browser-side **Remix Lab** on the homepage: the Petal, Balloon, and Canopy Haypile sources from one brief, live palette, card-radius, scale, mirror, and card controls, exact native 16–128px canvases rasterized by the visitor's own browser, a 16× pixel zoom, a colour-removed silhouette, an alpha-template preview, and Download SVG / Copy SVG / Copy agent brief actions. Nothing is uploaded; the lab labels its output as unreviewed and points at `check`, `review`, and `ship`.
- The **Living Archive**: every identity direction IconFlow drew while searching for its own mark — 137 original SVG studies across 7 rounds (proof machines, living care, expanded living, hidden brand, orchard & garden, canopy cargo, organic neko), each with an exact 16px proof, its status (study, gated finalist, promoted, or the temporary product mark), and its one-line reading. `scripts/build_archive.py` promotes the gitignored exploration into tracked `website/assets/archive/` assets and a `catalog.json`, regenerates `/archive/` (filters, deep links, detail dialog) and the homepage blocks between marker comments, and has a clean-clone `--verify-only` gate that the website tests run. The homepage now opens with archive marks drifting around the current mark, a three-row marquee wall of the whole archive, and a strip of the nineteen directions that passed the gate.
- A first-class methodology page, `/how-icons-are-made/`: the nine-stage pipeline with its two human stages marked, the user-job brief, divergence and the signature-device test, editable 1024-grid SVG and deterministic generation, exact Chromium rendering, what `check` and the similarity audits really test, human review and source-bound receipts, vector-versus-raster, the clean-room boundary and trademark caveat, and a five-tier relative cost model with no invented prices. Every claim sits beside a real repository artifact; the route is in the sitemap, the cache headers, the primary navigation, and the website contract tests.
- Four distilled rules, `docs/LEARNINGS.md` L51–L54 (dense control families keep the noun and give state its own rail; a coloured band on a dark block is a folder tab until a wedge and a cut say otherwise; repeated teeth cannot say "torn" at 16px; scan the 128/256px strips for spikes before scoring craft), folded into `DESIGN_PLAYBOOK.md` §6 and `REVIEW_CHECKLIST.md`, with the two recorded cases that produced them.
- An advisory macOS tray-template audit, `iconflow check <master> --tray-svg <tray.svg> [--tray-template-mode auto|alpha|contrast]`, surfaced by `review` as well. It compares the interior detail of the colour tray asset against the enclosed holes of the derived template and reports a template that kept none of the mark's features — the failure that ships a featureless black lozenge to the menu bar. Advisory by design: it audits a linked variant, so it informs the designer without gating `ship`.
- Two worked `examples/` icon families built through the full gated loop from one brief, `iconflow-balloon` (Balloon Haypile) and `iconflow-parachute` (Canopy Haypile), each with its editable master and tray source, source-bound receipt, shipped web/Tauri/Electron/tray outputs, and casebook record.
- Five distilled rules, `docs/LEARNINGS.md` L46–L50, folded into `CONCEPTING.md` §3, `DESIGN_PLAYBOOK.md` §2/§5, `SVG_TECHNIQUES.md` §11, and `OUTPUT_TARGETS.md`.
- Twenty structurally distinct, small-size-first technique scaffolds, a
  machine-readable `iconflow styles --json` catalog, and a Chromium-rendered
  `styles --gallery` proof matrix with per-family tray guidance.
- A launch-site product narrative and a 24-brief, cross-theme showcase plan
  designed to turn reviewed icon cases into website and video evidence.
- A responsive, dependency-free promotional site with an interactive native-pixel
  Proof Lab, technique gallery, accessible controls, security headers, and a
  canonical production deployment at `ai-iconflow.com`, with
  `iconflow.pages.dev` retained as a permanent compatibility redirect.
- An agent-first `/getting-started/` guide with copyable cross-platform setup,
  an honest agent/CLI responsibility split, the complete quality-gated loop,
  exact output families, current limitations beside the workflow, and
  crawlable `WebSite` / `SoftwareSourceCode` metadata without invented ratings.
- Cross-platform setup scripts that deploy the open-format IconFlow skill to
  Codex, Claude Code, open Agent Skills, and GitHub Copilot discovery homes.
- Nine reviewed Theme Worlds now prove subject range beyond the fixed Flow Gate
  specimen: relationship, cat, dog, fish, original character, and game. Each
  includes an editable SVG, source-bound receipt, native 16px render, shipped
  web assets, and a casebook record.
- A 100-case Gallery spanning specific product worlds and construction
  grammars. Every case exposes an editable SVG, exact native 16px proof,
  silhouette, contract-bound review receipt, and reusable case record; eleven
  weaker or repetitive directions were removed from 111 generated candidates.
- Two separately labeled clean-room practice collections: Social Signals maps
  20 user jobs across all 20 techniques, and Emoji Matrix provides a complete
  20-by-20 field of 400 source-bound specimens.
- A clean-clone `build_gallery.py --verify-only` gate that rechecks all 100
  tracked sources, receipts, renders, case records, and deploy copies without
  the gitignored candidate-adjudication workspace.
- A clean-room style research record covering current upstream licenses,
  small-size lessons, and explicit no-asset-copy provenance.
- Apache-2.0 project licensing, package license metadata, attribution notices,
  and a separate trademark policy protecting the official IconFlow identity.
- Browser integration tests proving that external SVG resources do not reach
  the network and that animated input renders repeatably.
- Distribution-content verification and a non-publishing release-candidate
  workflow with checksums and wheel reproducibility checks.
- Security, provenance, contribution, issue, pull-request, and release guidance.

### Changed

- Pre-publish UI/UX pass on the site, synthesized from three independent audits (Codex, Grok, Gemini via ATD): the hero rail is a real native-size scrubber with a pixel loupe; the primary navigation is six real destinations with the menu collapsing at 1000px on every page; the works wall sits directly under the hero with a persistent Pause/Resume control while the archive's explanation and finalist strip moved below the case studies; visible `:focus-visible` rings on every control, 44px coarse-pointer targets, `scroll-padding-top` for the fixed header, honest reduced-motion (animations off, not 0.01ms), raised contrast on dimmed headings and captions, intrinsic dimensions on every image, `aria-labelledby` on the technique dialog, Escape/outside-click for the mobile menu, `role="button"` archive cards, "passed review" instead of "gated", a one-line definition of the receipt, US "color" everywhere, a product-describing `<title>`, `og:image` dimensions/alt, versioned CSS/JS URLs, and revalidation headers for every canonical route.
- Every remaining Flow Gate brand asset now shows the current Petal Haypile mark: the homepage proof PNGs (`/assets/proof/icon-16…256.png`), the Proof Lab receipt scores and hash, the bake-off and review-sheet evidence images, the README hero, and the social preview SVG/PNG. Flow Gate stays only where it is explicitly historical or the fixed technique specimen.
- The Emoji Matrix explorer and complete matrix raise every mono micro label to 13px on desktop and at least 12px on tablet, widen the axis columns to fit, and open on the `u2764-fe0f--mascot` cell instead of the first catalog cell (hash and query URLs still win).
- `brand/tray.svg` gained one broad transparent eye cut so the macOS alpha template keeps a face; the receipt and contract hashes were re-bound and the tray outputs re-shipped (web/Tauri/Electron outputs were byte-identical).
- Setup now installs the Codex/Open Agent Skills user copy only under
  `~/.agents/skills/iconflow/` and removes the legacy
  `~/.codex/skills/iconflow/` duplicate that current Codex also discovers.
- The promotional site's canonical host is now `ai-iconflow.com`. Canonical
  links, Open Graph URLs, structured data, `robots.txt`, and the sitemap point
  at the apex, and exactly one host serves content. `www.ai-iconflow.com` and
  `iconflow.pages.dev` redirect through the shell project's `_redirects`;
  `iconflow.pages.dev` redirects through a Pages Functions middleware, because
  Pages supports no domain-level `_redirects` rule and a project cannot
  host-match its own default host. Deployment previews still serve, so they
  stay testable. `rel=canonical` was not sufficient on its own: it advises
  crawlers, while root-relative internal links kept a visitor who landed on the
  old host there for the whole session.
- The site's CSP drops its two pinned inline-script hashes for plain
  `script-src 'self'`. A Chromium probe confirmed that `application/ld+json`
  raises no `securitypolicyviolation` under `script-src 'self'` and stays
  readable from the DOM, so the hashes protected nothing while invalidating the
  CSP on every structured-data edit. Every executable script is an external
  file, so the policy is now strictly tighter: no inline allowance at all, with
  a test that fails if an executable inline script is ever added.
- Site deploys go through `scripts/deploy-site.ps1`, which pins each directory
  to its Pages project and verifies the host contract afterwards. The mapping is
  easy to get wrong in both directions: deploying the content tree from the
  repository root silently ships no Functions bundle, and deploying the redirect
  shell to the content project would make the apex redirect to itself.
- Manual review approvals are bound to the complete source, project, target,
  color, Electron, and semantic tray-source transform contract.
- `iconflow new` refuses to overwrite an existing destination unless `--force`
  is explicit.
- CI uses least-privilege permissions, immutable action revisions, timeouts,
  Python 3.10 through 3.14 coverage, and installed-wheel browser tests.
- Automated QA can reuse one isolated Chromium rasterizer across a collection,
  avoiding one browser startup per SVG without weakening any check.
- Source-bound SVG hashes normalize line endings, keeping review receipts valid
  across LF and CRLF worktrees, and distribution verification runs without
  importing the uninstalled source package.
- Casebook metadata is normalized across the full corpus, with strict lint and
  the generated Atlas covering 181 reviewed or shipped cases.
- Windows package guidance now treats manifest-defined dimensions and filenames
  as part of the reviewed asset contract instead of relying on implicit scaling.
- The release-candidate clean-wheel smoke now installs its Chromium runtime
  before exercising render-backed checks.

### Fixed

- The unit-test matrix had failed on every push since 2026-08-20 because the
  review CLI test let the tray-template audit launch Chromium inside a job that
  has none; the audit is mocked like the other renderers, and the contract
  tests compare paths canonically (macOS `/private` symlinks, Windows 8.3 temp
  names) and patch `iconflow.build.build` through the module object.
- The homepage hero's decorative rail looked like a slider and did nothing; it
  is now a labelled range input that previews the mark at native sizes. The
  floating archive marks no longer occlude the stage labels.

### Security

- SVG input now rejects DTD/entity declarations, malformed or non-SVG XML,
  documents over 4 MiB, more than 50,000 elements, or nesting over 128 levels.
- Build output rejects existing symlinks, junctions, and reparse points before
  generated files are written.
- Windows shortcut scripts now use securely created unique temporary files.

## 0.4.0 - 2026-07-21

- Introduced the brief-to-concept-to-review workflow, multi-target icon engine,
  six-axis quality gate, Review Lab receipts, and evolving casebook.

`0.4.0` was the package version while the work above accumulated; nothing was
tagged or published under it. The package now carries `0.5.0` as the first
public release candidate (see `docs/MILESTONE_v0.5.md`); the *Unreleased*
section folds into `0.5.0` when the owner tags it.
