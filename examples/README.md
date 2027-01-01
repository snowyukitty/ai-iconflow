# IconFlow examples

These examples demonstrate the decision workflow, not a gallery of presets.
Keep drafts, bake sheets, and review artifacts in `work/<slug>/`; keep the final
`master.svg`, `iconflow.toml`, and case record with the consuming project.

## 0. Two worked examples you can read end to end

`iconflow-balloon/` and `iconflow-parachute/` are complete, shipped icon
families, not snippets. They came from one brief — *keep this mark, but let the
pika carry a balloon or a parachute* — and were deliberately taken all the way
through the gated loop so the decisions are inspectable:

| | `iconflow-balloon/` | `iconflow-parachute/` |
|---|---|---|
| Mark | Balloon Haypile | Canopy Haypile |
| Essence | `lift` | `descend` |
| Bake-off rounds | 2 (4 + 3 candidates) | 3 (3 + 2 + 2 candidates) |
| First-pass scores | 3/4/3/4/3/4 | 3/3/4/4/3/4 |
| Shipped scores | 4/4/4/4/4/4 | 4/4/4/4/4/4 |
| Case record | [balloon](../casebook/2026-08-20-iconflow-balloon-haypile-demo.md) | [canopy](../casebook/2026-08-20-iconflow-canopy-haypile-demo.md) |

Each directory holds `master.svg`, the linked `tray.svg`, the `iconflow.toml`
brief and build contract with its source-bound review approval, and the 22
deterministic files under `icons/`. Rebuild either through the same gate a
consuming project uses:

```bash
python -m iconflow ship --config examples/iconflow-balloon/iconflow.toml
```

`community-case/` is the third, deliberately minimal, directory: the three
files a case PR has to carry (`iconflow.toml`, `master.svg`,
`master-review.json`) for one reviewed Theme World, Keepsake Knot, with a
genuine source- and contract-bound receipt. It is the fixture behind the case
PR template and the PR Proof action (`docs/PROOF_ACTION.md`); see its README
for the three outcomes it reproduces (clean pass, QA-warning fail, stale-receipt
fail).

Read the two case files first. They record what failed *before* the shipped
version — a carried object that inherited the previous one's 16px failure, an
outline that was the whole silhouette and knew it too late, a canopy that read
as a mushroom, and two different ways to produce a featureless macOS tray
template. Those became `docs/LEARNINGS.md` L46–L50.

`detail-ladder/` is the fourth directory, and it demonstrates one mechanism
rather than the whole loop: a kiln whose source says which detail belongs at
16px, which at 64px, and which only at 512px. Read it as source — the groups
are annotated and the comments record the collar that had to be removed —
then audit it and read the sheet:

```bash
python -m iconflow ladder examples/detail-ladder/master.svg \
  --sheet work/detail-ladder/ladder.png
```

Reference: [`docs/DETAIL_LADDER.md`](../docs/DETAIL_LADDER.md).

`neighbourhood/` is the fifth, and like the ladder it demonstrates one
mechanism: a first draft that is a bar chart at 16px whatever it meant to be,
measured 0.07 from the collision set's bar chart, and the redesign that
carries the same idea with a different silhouette. Its README records why the
fix was a redesign and not a narrower radius.

```bash
python -m iconflow neighbours examples/neighbourhood/first-draft.svg \
  --config examples/neighbourhood/iconflow.toml \
  --sheet work/neighbourhood/first-draft.png
```

Reference: [`docs/NEIGHBOURHOOD.md`](../docs/NEIGHBOURHOOD.md).

---

## 1. Brief → gated multi-target family

Start by recording the user job. This keeps the icon tied to the app's function
instead of the first category glyph that comes to mind.

```bash
python -m iconflow init \
  --name "Evidence Desk" \
  --app-intent "collect sources and turn them into a defensible decision" \
  --user-job "compare evidence without losing provenance" \
  --essence proof \
  --personality precise --personality calm \
  --palette graphite --palette coral \
  --cliche sparkle --cliche checkmark --cliche stacked-documents \
  --signature-device "one asymmetric evidence gate" \
  --device-family ownable-geometry \
  --concept-lens verb-system \
  --targets web,tauri,electron,tray
```

Read `docs/LEARNINGS.md`, `docs/DESIGN_PLAYBOOK.md`, and
`docs/CONCEPTING.md`. Write at least four genuinely different concepts in words;
turn the strongest 2–3 into SVG finalists.

```bash
python -m iconflow compare \
  work/evidence-desk/verb.svg \
  work/evidence-desk/negative-space.svg \
  work/evidence-desk/letterform.svg \
  --out work/evidence-desk/bake.png
```

Read `bake.png`. Choose by 16px legibility and the visual-shape column, then
promote the winner and simplify it once more.

```bash
python -m iconflow check master.svg
python -m iconflow review --config iconflow.toml \
  --out work/evidence-desk/review.png \
  --html work/evidence-desk/review.html
```

After the visual review, score all six axes and export the JSON receipt. Shipping
is deliberately blocked if one score is absent/below 4, the SVG has changed, or
the receipt targets do not match `iconflow.toml`.

```bash
python -m iconflow ship --config iconflow.toml \
  --review master-review.json
```

## 2. Start from a technique family

Each preset starts with a different physical subject. Pick a technique for the job you have in mind.

```bash
python -m iconflow new gradient-glow --out work/my-app/a.svg
python -m iconflow new flat-geometric --out work/my-app/b.svg
python -m iconflow new line-mark --out work/my-app/c.svg
python -m iconflow new mascot --out work/my-app/d.svg
```

An agent can choose from the machine-readable catalog instead of the prose
table. This picks every preset whose tray strategy is a mark-only source and
starts one finalist from each (the snippet is executed by
`tests/test_dx.py`):

```python
import json, subprocess, sys
from pathlib import Path

catalog = json.loads(subprocess.run(
    [sys.executable, "-m", "iconflow", "styles", "--json"],
    check=True, capture_output=True, text=True).stdout)
picks = [s["slug"] for s in catalog if "mark-only" in s["tray_strategy"].lower()]
for slug in picks[:3]:
    out = Path("work/my-app") / f"{slug}.svg"
    subprocess.run([sys.executable, "-m", "iconflow", "new", slug,
                    "--out", str(out), "--force"], check=True)
print(picks[:3])
```

Open `line-mark` and follow the `Job`, `Keep` and `Swap` comments. The two
uses of `sock` share one path for the cloth and its pale rim. Change that path
to a mitten, move the cuff and update the title and description. For a laundry
app, compare this scene with a different event, such as a peg slipping off a
clothesline. Render both at 16px before choosing the stronger idea.

## 3. A static guide launched from Windows

For a local planning or research site, the user's job is often `route`,
`compare`, or `decide`—not the event/category noun. Build web and Electron
assets so the page and desktop entry share one identity.

```bash
python -m iconflow build master.svg --out ./public/icons \
  --targets web,electron --name "Planning Desk" \
  --relative-paths

python -m iconflow shortcut \
  --powershell-script "D:\PlanningDesk\launch-site.ps1" \
  --icon "D:\PlanningDesk\public\icons\build\icon.ico" \
  --workdir "D:\PlanningDesk" \
  --name "Planning Desk" --out desktop --verify
```

The Tokyo Game Show case in
[`casebook/2026-06-19-tgs-planning-site.md`](../casebook/2026-06-19-tgs-planning-site.md)
shows the pattern: a route through a folded guide card beat literal ticket,
gamepad, and expo-badge concepts because it described what the site helped the
user do.

## 4. Full app card + semantic tray source

A full-card app icon can become a featureless macOS template if a pipeline uses
the card's alpha as the tray mark. Prefer a mark-only SVG that shares stable
semantic geometry with the master.

```text
master.svg
  #iconflow-background
  #iconflow-mark
    #iconflow-signature

tray.svg
  #iconflow-mark
    #iconflow-signature
```

[`brand/master.svg`](../brand/master.svg) and
[`brand/tray.svg`](../brand/tray.svg) are the reference implementation of the
semantic group structure. Review the actual 16px color tray and macOS template
outputs, not only the app icon.

A mark-only tray source is necessary but not sufficient: if its interior is
opaque wherever its contrast halo reaches, the color asset is fine and the macOS
template is still a featureless lozenge. Audit both reductions, and cut the one
feature that identifies the mark clean through the source.

```bash
python -m iconflow build master.svg --out ./icon-out \
  --targets web,tauri,electron,tray \
  --name "My App" --tray-svg tray.svg --tray-template-mode auto

python -m iconflow check master.svg --tray-svg tray.svg --tray-template-mode auto
```

[`iconflow-parachute/tray.svg`](iconflow-parachute/tray.svg) is the worked
reference for that: a two-pass graphite halo with the master's exact geometry
restored on top, and a single broad eye cut punched through both with a `<mask>`
(`docs/LEARNINGS.md` L48, L49). Run the audit against
[`brand/tray.svg`](../brand/tray.svg) to see what the failure reports like — the
current product tray keeps its identity in color and reduces to a footprint-only
template, which the audit flags honestly.

## 5. Close the case

Record what failed first, not just the polished result. First-pass scores tell
the design system which guidance is not preventing mistakes yet.

```bash
python -m iconflow case new --slug evidence-desk \
  --project "Evidence Desk" --targets web,tauri,electron,tray \
  --essence proof --style flat-geometric \
  --device-family ownable-geometry \
  --device-detail "asymmetric evidence gate with two-pixel counter" \
  --concept-lens verb-system \
  --cliche "sparkle / checkmark / stacked documents" \
  --first "legibility=3 distinctiveness=4 balance=4 color=5 scalability=3 craft=4" \
  --final "legibility=4 distinctiveness=4 balance=4 color=5 scalability=4 craft=4" \
  --iterations 2 \
  --lesson "A signature counter must occupy two deliberate pixels at 16px."

python -m iconflow case lint
python -m iconflow case stats
python -m iconflow case atlas --out case-atlas.html
```

If stats reports `DISTILL NOW` or an evolution target, follow
`docs/EVOLUTION.md` before ending the design session.
