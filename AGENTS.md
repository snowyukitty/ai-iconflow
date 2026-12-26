<!-- SPDX-License-Identifier: CC-BY-SA-4.0
     SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
     Reusing this prose requires attribution and the same license.
     Applying the methods it describes requires nothing: icons you design
     with IconFlow are entirely yours. See LICENSES.md section 1. -->
# AGENTS.md — how an AI agent uses IconFlow

You are the **designer**. IconFlow gives you a design playbook, reusable SVG
building blocks, and a deterministic engine that turns ONE SVG into every icon
format — plus a render-and-review loop so you can see and fix your work before
shipping. This file is the contract for Claude, Codex, and any other agent.

## The procedure (follow in order)

Before step 0, resolve the runner. `python -m iconflow` below means the
`iconflow` command on PATH when the package is installed (`uv tool install
iconflow`, `pipx install iconflow`, or `pip install iconflow` — once
published on PyPI); from a source checkout use that checkout's venv interpreter
(`.venv\Scripts\python.exe` on Windows or `.venv/bin/python` on POSIX). Run
`-m iconflow setup` once if needed, and use that one runner for every command
below. When invoked from another repository, keep the shell in the consuming
project so its config and final sources land there; use absolute paths for
toolkit docs and `work/<slug>/` drafts. See *Environment* for both modes.

0. **Read** `docs/LEARNINGS.md` — the rules distilled from every previously
   shipped icon. This is what makes the system self-evolving: past mistakes
   are only worth their cost if you apply them now. Optionally run
   `python -m iconflow case stats` to see the current weakest axis and any
   house-cliché warning before you start. Treat that signal as diagnostic; it
   does not itself authorize editing this shared toolkit.
1. **Read** `docs/DESIGN_PLAYBOOK.md`. From the consuming project, create its
   `iconflow.toml` with `python -m iconflow init --out iconflow.toml` (it
   detects the targets from the project — Tauri, Electron, Android, PWA, web
   — says why, and asks when interactive; check them), then
   record the app intent, user job, one-word
   essence, personality, existing brand palette, clichés, signature-device
   hypothesis, and exact output targets. A visual decision without a product
   job is not a complete brief. For privacy-sensitive work, reduce the brief to
   a neutral user-job verb rather than a sensitive category noun.
2. **Diverge for distinctiveness** (`docs/CONCEPTING.md`) — DO NOT skip; this is
   why most AI icons look generic. Generate 4+ concepts via different lenses,
   apply the cliché filter, add ONE signature device. Read the project's own
   characters and pictures first, and give every concept a verb: something
   happens in it. Draft 2–3 finalist SVGs.
3. **Bake-off** the finalists:
   `python -m iconflow compare a.svg b.svg c.svg --out bake.png` →
   **Read `bake.png`** and the 16px budget `compare` prints under it (narrow
   cuts, fusing gaps, thin accents, what survives at 16px;
   `docs/LEGIBILITY_BUDGET.md` — advisory, act on it before review), run the silhouette + row tests, promote the most
   distinctive-yet-legible winner to `master.svg`. Run the name-the-thing test
   at both 128px and 16px; change the viewpoint if the noun changes. With color
   removed, test vertical cuts above detached round accents as punctuation and
   offset their centerlines by at least two output pixels (~128 viewBox units).
   Then run the silhouette-collision test L9 asks for, mechanically:
   `python -m iconflow neighbours <finalist>.svg --config iconflow.toml --sheet work/<slug>/neighbours.png`
   on every finalist and **read that sheet** — a finalist inside the radius of
   a generic form (bar chart, bell, `#`, a letter) is L9's kill made visible.
   Declare the marks this product must not resemble under `[neighbours] avoid`;
   that set gates, the bundled corpus only advises (`docs/NEIGHBOURHOOD.md`).
   It is not a clearance check and does not replace the ≥4/5 human gate.
   **For a set of marks** — a suite of app icons, a toolbar, an emote pack —
   also run `python -m iconflow family "<set>/*.svg" --sheet work/<slug>/family.png`
   and read the sheet: members that share a carrier are compared on what the
   carrier does not explain, and two that are one mark at 16px are
   `family-twins` (`docs/FAMILY.md`). Emotes are built with
   `--targets emote` and judged at 22–28px on light and dark
   (`docs/EMOTES.md`). Both need IconFlow 0.6 or later.
   **When the owner can answer** — above all when an icon they already have is
   being replaced — run a choice round before finishing one idea:
   `python -m iconflow choose build round.toml --out work/<slug>/choice` shows
   the original beside two to four new ideas. Let them pick before you say which
   you prefer, never fill in `picks.json` for them, and keep their words with
   `choose record` (`docs/CHOICE_ROUND.md`).
   (Shortcut for simple jobs: inspect the current catalog with
   `python -m iconflow styles`, start with
   `python -m iconflow new <preset>`, and still apply a signature device.)
4. **Author the SVG** by editing `master.svg`, using `docs/SVG_TECHNIQUES.md`
   (§10 = signature devices, §11 = semantic source/target variants). One bold
   idea, on the 1024 grid, inside the safe area. If a full-card app icon also
   needs a tray target, author a linked mark-only `tray.svg`; do not assume its
   card alpha is a meaningful menu-bar silhouette.
4b. **Optional — open the detail ladder** when the icon will also be seen
   large (store listing, splash, about box, print). `docs/DETAIL_LADDER.md`
   has the grammar: annotate groups `data-lod="glyph mark plate"`,
   `"mark plate"`, `"plate"`, and every output size is rendered from its own
   rung while the shipped `favicon.svg` gains a `@media` layer that does the
   same in a browser. **The ladder grows inward** — every trait that defines
   the outer contour stays on the `glyph` rung. Audit with
   `python -m iconflow ladder master.svg --sheet work/<slug>/ladder.png` and
   read that sheet. A flat source (no `data-lod`) is a valid answer and behaves
   exactly as before.
5. **Check + review:**
   `python -m iconflow check --config iconflow.toml` → fix every
   warning. With `--config` it runs the same audit `review` and `ship` run
   (targets, `background_color`, scheme, linked sources, `[neighbours]`). With a linked
   tray source, add `--tray-svg tray.svg --tray-template-mode <mode>`: it audits
   the macOS template the build will emit and reports one that kept none of the
   colour mark's features. A laddered source is additionally gated on the
   same-mark invariant.
   `python -m iconflow review --config iconflow.toml --html review.html` →
   **Read `review.png` and open the Review Lab**. Inspect actual-size pixels,
   visual silhouette, alpha footprint, adaptive crops, and every selected
   target transform. Score against `docs/REVIEW_CHECKLIST.md` and export the
   JSON receipt. Distinctiveness is a gate—do not ship below 4/5 on it. If any
   axis <4, make the one change that helps most and re-render. Usually 2–3 passes.
   **Without a browser** (a headless agent session, or a managed browser that
   blocks the Lab) use the headless path: `review --config iconflow.toml
   --evidence work/<slug>/evidence` writes every sheet plus `findings.json`;
   read them all, then `iconflow score --config iconflow.toml --evidence
   work/<slug>/evidence --scores "..." --rationale <axis>="..." ... --notes "..."
   --reviewer-name "<you>" --out master-review.json`. It refuses stale or edited
   evidence, needs a reason per axis, and records that the Lab was not used.
   A second opinion from a different product is attached with
   `--second-opinion`: recorded, never a substitute for the gate. If even that
   is impossible, inspect the static sheet and exact target assets at real
   sizes, then use a complete source-hash-bound approved fallback; record the
   blocked interactive check honestly and keep every gate.
6. **Ship** into the consuming project:
   `python -m iconflow ship --config iconflow.toml --review master-review.json`.
   `ship` re-runs automated QA, verifies the receipt belongs to the current SVG,
   tray source, selected targets, colors, scheme, radius, and template mode, and
   requires all six axes ≥4. The low-level `build`
   command remains for callers that own an equivalent quality gate.
   For a **product mark** (not only an icon), `iconflow brand build --config
   iconflow.toml --review master-review.json --ship` moves icons, lockups,
   tiles and social cards together and records them in `brand-manifest.json`;
   read its `brand-sheet.png`, then `iconflow brand sync --project <site>`
   lists every file still carrying the old mark (`docs/BRAND_KIT.md`). See
   `docs/OUTPUT_TARGETS.md` for the exact target file sets.
7. **Report** the brief essence, the cliché avoided, the signature device chosen,
   final rubric scores, and the produced file list.
8. **Record the case** (mandatory — this closes the self-evolution loop):
   `python -m iconflow case new --slug <slug> --essence <word> --device "..." --device-family <family> --device-detail "..." --concept-lens <lens> --cliche "..." --first "legibility=3 ..." --final "legibility=4 ..." --iterations N --lesson "..."`
   then fill in the created file's *Summary* / *What failed first* sections.
   Run `python -m iconflow case lint`, `case stats`, and (for a visual audit)
   `case atlas`. If stats says **DISTILL NOW** or flags an evolution target,
   edit the shared toolkit only when the current work supplies new,
   generalizable evidence and shared-toolkit writes are in scope. Otherwise
   report the signal to the owner. When authorized, follow `docs/EVOLUTION.md`
   and fold the lessons into the docs before ending.
   Public cases from privacy-sensitive work use neutral labels and omit sensitive
   category nouns, private repository names, local paths, and identifying
   operational details while preserving reusable visual evidence.

## Working files
Put draft SVGs, bake sheets, and review renders in `work/<slug>/` (gitignored),
not the repo root — e.g. `work/myapp/a.svg`, `work/myapp/bake.png`. The final
`master.svg` belongs in the consuming project; the case file in `casebook/`.

## Non-negotiables
- Always run **review** and actually inspect both the static sheet and selected
  target contexts before shipping. An icon is judged at 16px and after platform
  transforms, not at the size you draw it.
- Keep the editable `master.svg` in the project (it's the source of truth; rebuild
  any time).
- Don't ship if `check` has warnings, the receipt does not match the current
  source/targets, or any rubric axis <4/5.
- Don't end a session without recording the case (`iconflow case new`) — an
  unrecorded icon teaches the system nothing.

## Environment
- Needs Python 3.10+ + Playwright Chromium + Pillow. Two ways to have the runner:
  - **PATH install (primary, once `iconflow` is published on PyPI):**
    `uv tool install iconflow`, `pipx install iconflow`, or
    `pip install iconflow` in a venv. Then `iconflow` (≡ `python -m iconflow`)
    is on PATH; run `iconflow setup` once (the only network step) and
    `iconflow doctor` to prove the environment. Every document this file cites
    is packaged with the wheel and served by the CLI: `iconflow docs` lists
    them, `iconflow docs DESIGN_PLAYBOOK` prints one, and
    `iconflow docs --out ./iconflow-docs` exports the set. No checkout needed.
  - **Checkout / contributor (editable) mode — the only mode until PyPI is live:**
    clone the repository and run `scripts/setup.ps1` (Windows) or
    `scripts/setup.sh` (macOS/Linux). Each creates `.venv`, installs the checkout
    editable into it, runs `iconflow setup`, and installs the open Agent Skill
    into the common personal discovery locations. Use that venv interpreter
    (`.venv\Scripts\python.exe` / `.venv/bin/python`) as the runner.
- One-time `python -m iconflow setup` installs the Chromium runtime in either mode.
- Pure stdlib + two pip deps. No API keys, no external services, fully offline.
- Rendering runs network-isolated with page JavaScript, external resources, and
  animation disabled. Treat a safety warning as source content to remove, not a
  renderer feature to re-enable.
- Machine consumers (CI, other agents) read `--json` envelopes and the 0/1/2 exit
  codes from `docs/AGENT_CONTRACT.md`; the PR Proof action in
  `docs/PROOF_ACTION.md` is the reference consumer.

## Invocation from another project
With a PATH install nothing else is needed: run `iconflow ...` from the
consuming repository; its `iconflow.toml`, `master.svg`, receipt, and casebook
stay there.

From a checkout, the smoothest cross-project use is still the toolkit venv,
which the setup scripts already install editable:
```
path\to\iconflow\.venv\Scripts\python.exe -m iconflow ...
```
(or `python -m pip install -e path\to\iconflow` into any other interpreter).
If it is not installed editable, run commands from the `iconflow` checkout and
pass absolute paths to candidate SVGs and output files.

For Windows desktop shortcuts, prefer the high-level helper when launching a
PowerShell script:
```
python -m iconflow shortcut --powershell-script D:\app\launch.ps1 \
  --icon D:\app\icons\build\icon.ico --name "My App" --out desktop --verify
```
`--verify` reads the `.lnk` back after creation, which catches quoting and CJK
path issues immediately. Add `--content-address-icon` for delivery: it copies the
icon to `shortcut-icon-<sha12>.ico`, points the shortcut at the immutable alias,
and implies `--verify`, avoiding Explorer's stale path-keyed icon pixels.

## Getting this procedure into another agent

The procedure above ships as an open-format Agent Skill so a session in some
other repository follows the same gates without being handed this file.

- **Claude Code** — install the plugin, which carries the skill plus the
  `/iconflow:icon` and `/iconflow:setup` commands:

  ```
  /plugin marketplace add snowyukitty/ai-iconflow
  /plugin install iconflow@iconflow
  ```

- **Codex, Copilot, and other Agent Skills clients** — `iconflow skill install`
  deploys `SKILL.md` into `~/.claude/skills/`, `~/.agents/skills/`, and
  `~/.copilot/skills/` straight from the installed package; `--project` writes
  into the current repository instead. Both the setup scripts and a wheel
  install use this one code path, so a deployed copy never drifts from the
  canonical `skills/iconflow/SKILL.md`. Edit the canonical source and rerun the
  installer rather than editing a deployed copy.
- **Anything else** — `iconflow skill print` writes the whole procedure to
  stdout, and every agent can follow this file and call the same CLI.

## If you are working *on* IconFlow, not with it

Everything above is for an agent designing an icon. If you are changing this
repository instead, two commands come first.

```bash
python scripts/state.py     # what is actually true right now
python -m ruff check .      # does it still parse on Python 3.10
```

`scripts/state.py` asks GitHub, PyPI, the deployed site and the generators, and
writes [`docs/STATE.md`](docs/STATE.md) with `--write`. Start here rather than
reading a status list in a document: on 2026-08-25 the hand-maintained launch
checklist still claimed the PyPI name was unclaimed, three days after `0.5.0`
was published from this repository. Prose about live state goes stale silently;
this does not, because it re-asks. A probe that cannot run reports UNKNOWN, and
UNKNOWN is deliberately not a pass.

`ruff` is a floor check, not a style opinion: the project supports Python 3.10
through 3.14, and a newer interpreter accepts syntax the floor rejects. That
has already cost one red CI run.

**Never hand-edit a generated file.** The site's pages, the icon-size
reference, the archive, the five-language trees and `docs/STATE.md` are all
outputs. Change the generator and rerun it; the tests compare a fresh render
against what is committed, so an edited output fails rather than surviving.
