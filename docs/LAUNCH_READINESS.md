<!-- SPDX-License-Identifier: CC-BY-SA-4.0
     SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
     Reusing this prose requires attribution and the same license.
     Applying the methods it describes requires nothing: icons you design
     with IconFlow are entirely yours. See LICENSES.md section 1. -->
# Launch readiness

> **Current state lives in [`STATE.md`](STATE.md), which is generated.** This
> file is the *record* — how the launch was reached, and the reasoning behind
> the decisions that shaped it. It deliberately no longer restates anything a
> probe can check.

## Why this file was rewritten

Until 2026-08-25 this was a live status board: hand-ticked boxes describing the
repository, the package index and the site as they stood on the day someone
last looked. By that morning it said, in its own words, that the `iconflow`
name "returns 404, so both are still free" — three days after `0.5.0` was
published from this repository. In an adjacent bullet it announced the
repository was public and then quoted `gh repo view` reporting it `PRIVATE`.
It listed twelve topics when there were twenty, and a homepage as "not set"
when it had been set for days.

Nobody lied. A person ticked a box, the world moved, and the box stayed ticked.

That is precisely the failure `iconflow ship` exists to prevent: an approval
that outlived the thing it approved. The tool refuses to build against a review
receipt whose source hash no longer matches, and it was doing so while its own
launch document told visitors something false about where the package lived.

The fix is structural, not vigilance. `scripts/state.py` asks the world —
GitHub, PyPI, the deployed site, the generators — and writes
[`STATE.md`](STATE.md). A probe that cannot run reports UNKNOWN, never PASS.
`tests/test_state.py` fails if this file starts restating live state again.

## How the launch was reached

A dated record, not a status board. Every line below is history: it was true
when it happened and stays true, because it describes an event rather than a
condition.

| When | What |
|---|---|
| 2026-06-23 | Development began in a private repository. |
| 2026-08-13 | Dependency and asset audit: no vendored third-party code, font, icon set, or stock image. |
| 2026-08-14 | A fresh wheel installed outside the source tree passed `doctor` and the source-bound 23-file brand ship. |
| 2026-08-21 | Three-tier license split landed — `LICENSES.md`, per-directory `LICENSE` files, SPDX headers, a substantive `NOTICE`, `iconflow license`, `tests/test_licensing.py`. |
| 2026-08-21 | Agent Contract v1: `--json` envelopes, 0/1/2 exit codes, `iconflow demo`, the PR proof action, and a contributor lane. |
| 2026-08-21 | Homepage rebuilt on the Living Archive with the Remix Lab, native-size hero scrubber, and methodology page, after a three-model UI/UX audit (Codex, Grok, Gemini via ATD). |
| 2026-08-21 | Responsive sign-off for `/getting-started/` — Playwright at 1440/768/360, no horizontal overflow, no console errors. |
| 2026-08-22 | Trusted Publishing proven end to end on TestPyPI (run `32516576257`). `0.5.0` installed from TestPyPI into a clean venv and answered *IconFlow is ready*. |
| 2026-08-22 | Distribution renamed `ai-iconflow` → `iconflow` before any upload — 123 references across 36 files, done while a rename was still possible. |
| 2026-08-22 | Repository made public; private vulnerability reporting enabled; community health reached GitHub's 100%. |
| 2026-08-22 | `v0.5.0` tagged, released, and published to PyPI with signed attestations. The name became the project's at that upload and not before. |
| 2026-08-24 | `/reference/icon-sizes/` generated from `iconflow/build.py`; structured data, `robots.txt` terms, and the README animation landed. |
| 2026-08-25 | Self-audit (`scripts/state.py`) and a Python-floor lint gate added, after a 3.12-only f-string reached `main` and only the Windows 3.10 matrix leg caught it. |
| 2026-08-26 | Five source-bound campaign stills, route-specific social cards, and schema-compatible 60/30/15-second HyperFrames handoffs landed with local visual, i18n, manifest, and test gates. No video render or site deployment was part of that checkpoint. |
| 2026-08-26 | A private 15-second HyperFrames production instance reached `ready-to-preview`: 0 audit warnings, 0 strict browser findings, 21/21 WCAG AA text checks, and a self-contained human-review artifact. Its first abstract opening was later superseded by the clearer 2026-08-27 cut. |
| 2026-08-27 | Replaced the unclear Coral Gate artwork with a literal one-source inspection story. One accepted Flow Quality plate now carries only physical atmosphere; exact IconFlow pixels and claims remain deterministic. The revised 15-second HyperFrames cut passes audit and strict browser QA; human preview and render remain pending. |
| 2027-01-02 | [0.11.0](https://github.com/snowyukitty/ai-iconflow/releases/tag/v0.11.0) ships the 20 starters and the revised design skill. Main and tag CI passed. Fresh installs from [TestPyPI](https://github.com/snowyukitty/ai-iconflow/actions/runs/53172085587) and [PyPI](https://pypi.org/project/iconflow/0.11.0/) reproduced the 20 SVGs, the contact sheet, native PNGs and the reviewed demo build. The wheel SHA-256 is `63e3c9a437ed1cda59738066544d85957871045039cd9c2ba315f93d6c805773` on both indexes and GitHub. Source archive members match. Both provenance records resolve. Production checks covered the five languages at 390px and 1440px. |
| 2026-12-31 | `v0.10.2` tagged, released, and published to PyPI: installed wheels read nested resources on Python 3.10 and 3.11 again, so `skill install` works there; built icon files unchanged. The 719-test suite and ruff pass, and CI now also installs the wheel on Python 3.10. One Chromium job on `main` failed on an aborted script load in `test_forge_browser.py` (its helper opens the page twice) and passed on rerun. TestPyPI smoke tests pass on Python 3.10, 3.11 and 3.14, and PyPI ones on 3.10 and 3.11: doctor, skill install and the demo family. The wheel SHA-256 (`86fcd2c2…7baccd11`) matches the candidate, TestPyPI, PyPI and GitHub Release; sdist member contents match. The PyPI environment was approved under the explicit owner instruction for this release. The site was not deployed. |
| 2026-10-20 | `v0.10.1` tagged, released, and published to PyPI: the system-design polish in `MILESTONE_v0.10.1.md`, with unchanged built icon files. Ruff, both 710-test suites (Python 3.14 and 3.10; 60 and 58 conditional skips), the 258-test Chromium suite (two POSIX-only skips), and the 47 website tests pass. TestPyPI and PyPI clean-venv smoke tests pass, including scaffold iOS output and the demo family with iOS through headless review, score, ship and byte-identical replay (29 files). The wheel SHA-256 (`900d5bf0…e00d2e95`) matches the candidate, TestPyPI, PyPI and GitHub Release; sdist member contents match. The PyPI environment was approved under the explicit owner instruction for this release. Site deployed preview then production: media, redirects, Forge, emotes and the live 0.10.1 reference pass. Local CLI and three skill copies upgraded. An initial dirty-tree package was rejected for cached bytecode; a clean-commit build passed distribution inspection and byte-identical wheel rebuild. |
| 2026-10-20 | `v0.10.0` tagged, released, and published to PyPI: the `ios` target (Xcode `AppIcon.appiconset` with light, dark and tinted icons and an Icon Composer layer) derived from the master's declared card and proven by rendering. TestPyPI rehearsal green and smoke-tested (the checklist, `--targets ios` on a scaffold, then the demo family with `ios` through review --evidence, score, ship and ship --plan with byte-identical outputs). The uploaded wheel's SHA-256 (`e30d9810…`) matches the reviewed candidate and the TestPyPI upload; the sdist differs only as expected. Installed from PyPI into a clean venv: the same smoke test passes. Site deployed (preview, then production; Forge and emotes live checks pass; the iOS reference section and Getting started in five languages are live). |
| 2026-10-19 | `v0.9.0` tagged, released, and published to PyPI: the audit measures the render plan's own files, one render session per command, every source read once, `receipt_sha256` and audit provenance, `docs/TRUST.md`. TestPyPI rehearsal green and smoke-tested (styles, new, check, render, demo, then a plan-bound review --evidence, score, ship and ship --plan with byte-identical outputs, both audited). The uploaded wheel's SHA-256 (`4a92b7e2…`) matches the reviewed candidate and the TestPyPI upload; the sdist differs only as expected. Installed from PyPI into a clean venv: doctor ready, demo passed. Site deployed (preview, then production; Forge and emotes live checks pass). |
| 2026-10-19 | `v0.8.0` tagged, released, and published to PyPI: the render plan (`plan-drift`, `ship --plan`), all-or-nothing builds, the plate-aware maskable identity check, IconFlow's linked maskable source and outlined wordmark. TestPyPI rehearsal green and smoke-tested (demo plus a plan-bound review, score and ship). The uploaded wheel's SHA-256 (`de2f52e9…`) matches the reviewed candidate; the sdist matches entry by entry except archive mtimes. Site deployed (preview, then production); the Cloudflare beacon is off. |
| 2026-10-19 | `v0.7.0` tagged, released, and published to PyPI: the shared audit, `android`, `review --evidence` + `score`, `budget`, `brand`, `init --targets auto`. TestPyPI rehearsal green and smoke-tested first. The uploaded wheel's SHA-256 (`3a72591a…`) matches the reviewed release-candidate artifact. Site deployed (preview, then production). |
| 2026-10-06 | `v0.6.0` tagged, released, and published to PyPI: `neighbours`, `ladder`, `family`, the `emote` target. The uploaded wheel's SHA-256 (`f2ea4f2e…`) matches the reviewed release-candidate artifact. TestPyPI was down (repeated 503s for over 20 minutes), so the rehearsal was skipped on the owner's explicit decision, and the agent approved the waiting `pypi` environment on the owner's instruction; 0.6.0 then installed from PyPI into a clean venv and passed `doctor`, `check`, `family` and `--targets emote`. `state.py`'s PyPI copy check turned green. |

### What the sequence taught

**Publishing to PyPI *is* the public disclosure.** PyPI has no name
reservation: a pending publisher explicitly does not hold a name until an
upload uses it, and because the sdist and wheel both carry the full source,
that first upload discloses everything. There is no ordering that claims a name
while keeping the code private. Doing PyPI first still mattered, for the
narrower reason that it closed the window in which someone who noticed the
public repository could take the name.

**A version number is spent once.** A PyPI version can never be re-uploaded,
which is why the TestPyPI rehearsal was not optional.

**Licensing is decided at the moment of publication.** Once a repository is
cloneable, every file is distributed under whatever license it carried then,
and that grant cannot be withdrawn for copies already taken.

## License and trademark decision

Runtime dependencies are separately installed under Apache-2.0 (Playwright),
MIT-CMU (Pillow), and MIT (Tomli); no upstream `NOTICE` file exists in the
Playwright Python repository. Their licenses do not force IconFlow to choose
the same project license, but anyone redistributing those dependencies must
preserve their applicable notices.

The owner selected **Apache-2.0** for the engine, for its permissive copyright
terms and its explicit patent grant and termination provisions. On 2026-08-21
that was extended into the four-tier split in [`LICENSES.md`](../LICENSES.md):
`Apache-2.0` for the tool, `CC0-1.0` for the technique scaffolds,
`CC-BY-SA-4.0` for the methodology, and `CC-BY-NC-ND-4.0` for IconFlow's own
finished artwork — so the methodology and the artwork are protected without
putting any condition on the icons users build. GitHub's sidebar reports only
the root `LICENSE`.

Apache-2.0 licenses repository copyright and applicable contributor patents. It
does not transfer copyright ownership or grant rights to brand another product
as IconFlow. [`TRADEMARKS.md`](../TRADEMARKS.md) permits truthful references,
compatibility descriptions, and clear provenance while reserving the IconFlow
name, logo, and official-release identity against confusing use.

## Market position

The nearest tools solve adjacent jobs:

- [RealFaviconGenerator](https://realfavicongenerator.net/developers/favicon-generation)
  generates web favicon packages and exposes an API.
- [Tauri's icon command](https://v2.tauri.app/develop/icons/) converts a source
  image into Tauri platform assets.
- [electron-builder](https://www.electron.build/docs/features/icons-and-images/)
  consumes platform icon files and derives formats for packaging.
- [PWA Asset Generator](https://github.com/elegantapp/pwa-asset-generator)
  generates PWA icons and splash assets from a source image.

Those are useful conversion tools. IconFlow serves an agent, designer, or small
product team that also needs to decide whether the source is specific, readable
at 16px, correct after target transforms, and approved by a receipt that goes
stale when the reviewed inputs change. That workflow — not a claim of
universally better conversion — is the defensible differentiator.

Search language and launch messaging moved to [`SEO.md`](SEO.md), which keeps
the keyword map beside the pages that answer it rather than in a checklist.

## Known limits to keep visible

- Playwright Chromium is a one-time network download, and materially larger
  than the Python package.
- Reproducibility is scoped to a fixed IconFlow/Chromium/Pillow toolchain.
- Tauri output is desktop-only; mobile app-icon sets are not generated.
- The SVG renderer is isolated, but IconFlow is not a sanitizer for serving
  arbitrary original SVG files to web users.
- Source archive members are content-repeatable locally, but the sdist archive
  is not byte-identical, because generated timestamps vary.

## What is still open

Deliberately not listed here. Run:

```bash
python scripts/state.py
```

It reports the open gates it can observe, and names the decisions no probe can
settle — the ones genuinely waiting on a person. Anything written here instead
would be correct on the day it was typed and misleading a week later, which is
the whole reason this file was rewritten.
