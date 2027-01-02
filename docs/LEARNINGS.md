<!-- SPDX-License-Identifier: CC-BY-SA-4.0
     SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
     Reusing this prose requires attribution and the same license.
     Applying the methods it describes requires nothing: icons you design
     with IconFlow are entirely yours. See LICENSES.md section 1. -->
# Learnings — distilled rules from shipped icons

Read this **before designing** (it is step 0 of the procedure in `AGENTS.md`).
Each rule was earned from a real case in `casebook/` — this file is the
distilled form of that experience. Add to it via the protocol in
`docs/EVOLUTION.md`; never remove a rule without recording why.

Format: **statement → why → evidence**. Rules also folded into an
authoritative doc say where.

---

## L1 — One dominant foreground shape; never cross two opaque elements
Two opaque foreground elements that overlap (a line *through* a glyph, a badge
straddling a mark) look clever at 1024 but fuse into one muddy blob below
~32px. Carry the second idea in negative space, nesting, or a small corner
accent.
*Why:* below 32px anti-aliasing merges adjacent opaque shapes; the user reads
"blurry", not "clever".
*Evidence:* early tray/app icon sessions. Folded into `DESIGN_PLAYBOOK.md` §6.

## L2 — Choose the user's *job*, not the category noun
For content/guide sites, an icon about what the user is trying to *do*
(route, decide, compare, scout) beats the category object (game, conference,
travel). Category nouns are where clichés live.
For a privacy-sensitive product, that verb is also the safest public design
brief: preserve the geometry, scores, failed readings, and target evidence, but
record the public case under a neutral product label without sensitive category
nouns, private repository names, or local paths.
*Evidence:* [casebook/2026-06-19-tgs-planning-site.md](../casebook/2026-06-19-tgs-planning-site.md) — folded-map route beat
gamepad/ticket concepts;
[private route finder](../casebook/2026-08-09-private-media-route-fan.md) and
[private discovery hub](../casebook/2026-08-09-private-media-discovery-pearl.md)
show the privacy-safe form. Folded into `CONCEPTING.md` and `EVOLUTION.md`.

## L3 — Judge the bake-off by silhouette, not by 128px color
Prefer the candidate whose blacked-out visual silhouette is ownable, even when
another candidate looks more literal and attractive in color at 128px. Color
is easy to like and easy to forget; shape is what a favicon row remembers.
*Evidence:* [casebook/2026-06-19-tgs-planning-site.md](../casebook/2026-06-19-tgs-planning-site.md). Enforced by the
visual-silhouette strip in `iconflow review`/`compare`.

## L4 — After picking the winner, simplify once more for 16px
Remove seam lines, tiny labels, secondary rails and decorative dots unless one
of them *is* the signature accent. The winning concept usually still carries
draft detail it no longer needs.
*Evidence:* [casebook/2026-06-19-tgs-planning-site.md](../casebook/2026-06-19-tgs-planning-site.md).

## L5 — Don't force a long proper name into the mark
If the name is long, fuse ONE initial or idea into the geometry and let the
page title / shortcut label carry the text. Tiny lettering inside a 16px mark
is unreadable and generic at once.
*Evidence:* [casebook/2026-06-19-tgs-planning-site.md](../casebook/2026-06-19-tgs-planning-site.md). Folded into
`CONCEPTING.md`.

## L6 — Pillow ICO: pack from the largest frame
When packing a multi-size `.ico` with Pillow, the base image must be the
**largest** frame — Pillow silently drops requested sizes larger than the
base, yielding a 16px-only icon that looks fine until Windows scales it.
*Evidence:* bookmark-manager icon regression. Mechanized in
`iconflow/assemble.py` (`write_ico`).

## L7 — Version Windows shortcut icon paths; verify what the shell resolves
After rebuilding an exe/shortcut icon, Explorer often shows the old one. Verify
the source bytes first, but do not assume recreating a `.lnk` is a cache bust:
if `IconLocation` still names the same canonical `.ico`, the shell can keep the
old pixels. Copy the verified icon to
`shortcut-icon-<first-12-sha256>.ico`, recreate the shortcut against that path,
read `IconLocation` back, and inspect or extract the icon resolved from the
actual shortcut. Cache deletion is a secondary recovery step, not the proof.
When scripting the digest, feature-detect `Get-FileHash` or use .NET SHA-256;
not every Windows PowerShell host exposes the same cmdlets.
*Evidence:* [private route finder](../casebook/2026-08-09-private-media-route-fan.md)
and [private discovery hub](../casebook/2026-08-09-private-media-discovery-pearl.md).
Mechanized by `iconflow shortcut --content-address-icon`; folded into
`OUTPUT_TARGETS.md` and the iconflow skill's delivery notes.

## L8 — On a full-background app TILE, distinctiveness lives in the mark, not the silhouette
When the icon is an opaque rounded-square tile (app/Tauri/Electron), the alpha
footprint *and* the blacked-out visual silhouette are both just the rounded
square — the silhouette test cannot gate distinctiveness. So the visible mark
must itself carry an ownable shape. If the mark grows to nearly fill the tile,
its edges run parallel to the tile and it reads as a plain filled square; keep a
clear background margin (mark ≲ ~65% of the tile) and give it one bold
protruding/asymmetric feature (a tail, a notch, an off-axis element) so the
*visible* shape is recognisable.
*Why:* a mark whose bounding box matches the tile has no shape of its own; the
eye sees "filled tile", not "speech bubble".
*Evidence:* [casebook/2026-07-03-streamscribe.md](../casebook/2026-07-03-streamscribe.md) — shrinking the bubble off the
tile edges + enlarging the tail lifted distinctiveness 3→4 (and balance 4→5).

## L9 — Kill silhouette collisions with system icons **and typographic glyphs** at bake-off
Before falling in love with a concept, name what its *silhouette* already means
on every OS: circle+tail = search/magnifier, gear = settings, house = home,
bell = notifications, triangle = play. If your mark's outline matches one, no
styling (color, gradient, an attached block) will rescue it — small sizes strip
the styling and leave the borrowed meaning. Kill the concept, don't iterate it.

Run the same test against **letters, numerals and common operators**, not only
against system icons. A glyph collision is worse than an icon collision, because
the viewer classifies the mark as *text* and stops looking for an object at all —
and unlike an app icon, a glyph carries no product to be mistaken for, so there
is nothing to correct the reading later.
*Why:* users read icon silhouettes before color or detail; a collided silhouette
answers "what is this?" with the *wrong app*, and a collided glyph answers it
with "a character".
*Evidence:* [casebook/2026-07-03-mobile-tether-hub.md](../casebook/2026-07-03-mobile-tether-hub.md) — a data-gauge ring whose
end became a cable+plug read as a magnifying glass at every rendered size; the
letterform concept shipped instead.
[casebook/2026-08-29-night-market-storefront-favicon.md](../casebook/2026-08-29-night-market-storefront-favicon.md)
— a horizontal bar over two vertical panels read as **pi** at 128px; the hem cue
meant to say "cloth" was 42 units and invisible below 64px. Replacing the
full-height gap with a hem-connected slit removed the glyph reading. The
glyph clause was added after two independent reviews split on whether it needed
its own rule; it is folded here rather than duplicated, because this section owns
silhouette collisions.

## L10 — For creator/mascot brands, choose the identity owner before the cute object
If a creator has both a person/character identity and a separate mascot, do not
default to the cutest adjacent mascot for the favicon. Pick the identity the
site is actually representing, then simplify it for small sizes. A semantically
wrong cute mark can feel careless even when it is visually on-brand.
*Why:* favicons are identity anchors; users and creators read them as "who this
site is about" before they read the page title.
*Evidence:* [casebook/2026-07-06-creator-favicon.md](../casebook/2026-07-06-creator-favicon.md) — a generic bunny emoji or
the strongest bunny-ear silhouette risked reading as a bunny mascot, while the
shipped mark used the chibi persona emote face with one heart tag.
[casebook/2026-07-14-creator-window-favicon-family.md](../casebook/2026-07-14-creator-window-favicon-family.md)
rejected tall rabbit ears again: a pointed chapel-window frame supplied the
ownable silhouette, while the real white bunny hairpin remained an accessory
inside the person's portrait rather than turning the portrait into the mascot.

**Sibling marks:** when the mascot is already spent on one surface (the desktop
app icon), do not give a second surface a weaker variation of it. Source that
mark from what the surface is *about* — the page's own subject will hand you a
specific object the mascot family could never reach, and the two marks then read
as a family with distinct jobs rather than as one icon and its understudy.
*Evidence:* [casebook/2026-08-08-snowy-site-caret-keycap.md](../casebook/2026-08-08-snowy-site-caret-keycap.md) —
the owner asked for a site favicon only *weakly* related to the brand; with the
snow-fox off the table, the commands page's own caret prefix produced a keycap.

## L11 — Raster-source favicons need direct raster packaging plus both small-size tests
When the identity source is a raster emote, avatar, or photo, do not wrap it in
an SVG `<image>` and assume that every browser favicon path will decode the
embedded bytes. A Chromium favicon/static-render path can display that wrapper
as broken even when the SVG opens elsewhere. Link a real PNG/ICO set directly;
keep `favicon.svg` only when it is an independent vector alternative.

Do not fix 16px legibility only by scaling the raster face outward. A bigger crop
may make the tab icon clearer while pushing essential detail outside the
adaptive-icon safe zone.
If the emote's expression is already strong, preserve that expression and shrink
or remove outer props (stars, ears, labels, badges) before enlarging the face.
For creator avatar favicons, first tighten the crop around the expression and
one built-in identity trait (hair flower, glasses, face shape) before adding any
external accent; the external accent often steals pixels from the face at 16px.
Iterate the crop, badge, and single accent with `check` plus the maskable preview
before building.
*Why:* raster emotes carry detail at the edges, and adaptive crops punish those
edges even when the small favicon row looks better. Avatar faces also become
pink/skin-tone mush at 16px when the whole figure is preserved for semantic
completeness instead of cropped for expression.
*Evidence:* [casebook/2026-07-06-creator-favicon.md](../casebook/2026-07-06-creator-favicon.md) — enlarging the
a love emote improved perceived tab size but triggered the maskable audit;
the safe rounded badge shipped instead. [casebook/2026-07-06-creator-favicon-confident.md](../casebook/2026-07-06-creator-favicon-confident.md)
kept a confident sunglasses expression, but removed the outside star and
shrunk the crop to clear the maskable audit. [casebook/2026-07-07-hitohira-hana-favicon.md](../casebook/2026-07-07-hitohira-hana-favicon.md)
replaced a full-avatar crop plus petal accent with a closer face crop and built-in
hair-flower detail to raise 16px legibility.
[casebook/2026-07-14-creator-favicon-face.md](../casebook/2026-07-14-creator-favicon-face.md)
confirmed the packaging boundary: the identity owner preferred the warmer real
face even with softer 16px pixels, but Chromium rejected a raster data URI
embedded inside SVG, so the face had to ship through PNG/ICO links.

## L12 — Treat shadows and outer effects as real maskable footprint
Drop shadows, glows, and far-edge accents can make a 16px favicon look richer,
but they also expand the visible footprint that maskable audits and adaptive
crops must preserve. Remove or minimize outer effects before final review unless
the effect is essential to the mark; keep the signature device inside the safe
area instead of relying on edge decoration.
*Why:* adaptive icons crop by visible detail, not by the designer's intent, and
blurred effects can push an otherwise centered mark outside the safe zone.
*Evidence:* [casebook/2026-07-07-codex-handbook.md](../casebook/2026-07-07-codex-handbook.md) — removing a drop shadow and
shrinking the folded corner cleared the maskable warning without reducing
16px legibility. Folded into `DESIGN_PLAYBOOK.md` §5.

## L13 — Multi-page favicon families: one shared vector mark, differentiated by hue + expression
When a site needs a distinct favicon per page, do not design N unrelated icons
(camera for the photo page, gamepad for the game page — those collide with
system icons per L9 and shatter brand recognition). Keep ONE shared mark and
vary exactly two channels: the badge/background hue (the only channel that
reliably reads at 16px) and one expressive detail (face expression, accent
glyph) that reads from ~32px up. If the shared mark descends from a raster
emote/avatar, redraw it as vector — pick 2–3 identity traits (bangs shape,
signature accessory, blush) and rebuild them as flat shapes; a 112px raster
downsampled to 16px is mush no matter how well it is cropped (L11's ceiling).
Single-source the shared geometry in a generator script kept in the consuming
repo so variants cannot drift.
*Why:* tab rows are scanned by color first, shape second, detail last; and
vector shapes let you place pixel-scale contrast deliberately where a
downsampled raster averages it away.
*Evidence:* [casebook/2026-07-08-creator-favicon-family.md](../casebook/2026-07-08-creator-favicon-family.md) — the vector chibi
redraw beat both a tighter raster crop (16px mush, generic-circle silhouette)
and a kana letterform (read as Latin "U" at small sizes); five hue+expression
variants ship from one generator.
[casebook/2026-07-14-creator-study-favicon.md](../casebook/2026-07-14-creator-study-favicon.md)
extended that family with exactly one study hue and one focused expression.
[casebook/2026-07-14-creator-window-favicon-family.md](../casebook/2026-07-14-creator-window-favicon-family.md)
kept the same rule while upgrading the shared geometry to an ownable pointed
window silhouette; all five subpages still vary only hue and expression.

## L14 — A literal "trace" mark (ECG / waveform / line chart) must reduce to ONE bold feature for 16px
A data-trace metaphor (heartbeat ECG, audio waveform, line graph) is the obvious
pull for monitor / analytics / vitals apps, but every extra vertex is a detail
that fuses into a faint squiggle below ~24px. Keep exactly ONE bold feature — a
single tall peak/spike — and carry the "it's a trace/heartbeat" read through
asymmetry plus ONE detached accent (a leading node), not through additional peaks
or a full P-QRS-T shape.
*Why:* legibility is the persistent weakest first-pass axis, and multi-vertex
line marks are its most common cause — they look rich at 128px and vanish at
16px. Corollary of §5's 16px test and L1 (one dominant shape).
*Evidence:* [casebook/2026-07-09-pc-vitals.md](../casebook/2026-07-09-pc-vitals.md) — a full ECG trace scored
legibility 3 (16px squiggle); reducing to one peak + one undershoot + a detached
live-cursor node lifted it to 4. The busier node+arcs alternative collided with
sound/broadcast (L9).

## L15 — A signature negative-space cut must own at least two pixels at 16px
If a dual-reading mark depends on one notch, dovetail, or handoff cut, make the
cut's narrow dimension roughly **128 units or more on the 1024 grid**, then verify
that it remains at least two clear pixels wide in the 16px pixel zoom. A one-pixel
gap is anti-aliasing, not a signature device. If enlarging the cut breaks the
outer form, switch concepts instead of restoring tiny detail.
*Why:* negative space is an excellent way to keep one dominant foreground shape,
but only when its second reading survives the product's smallest rendered size.
*Evidence:* [casebook/2026-07-11-snowy-twitch-bot.md](../casebook/2026-07-11-snowy-twitch-bot.md) — the enlarged dovetail
handoff cut lifted distinctiveness 3→4 while preserving legibility 4. Folded into
`DESIGN_PLAYBOOK.md` §5.

## L16 — A detached functional accent must own two pixels, stay detached, and explain the verb
A single detached accent can carry the action in an otherwise static mechanical
mark — an escaped keycap makes a clamp read as "release" — but its shortest
dimension should be roughly **128 units or more on the 1024 grid** so it remains
two deliberate pixels at 16px. If the accent is only decorative, remove it; if it
is semantic, enlarge it rather than adding text or a second symbol. Preserve at
least one clear rendered pixel between it and the primary glyph; a merged accent
must not corrupt the glyph's first reading.
*Why:* a one-pixel accent looks like raster noise and cannot communicate motion or
state, while a two-pixel accent survives as a deliberate cue without making the
dominant silhouette busy.
*Evidence:* [casebook/2026-07-12-ctrl-rescue.md](../casebook/2026-07-12-ctrl-rescue.md) — enlarging the escaped amber
keycap from 116 to 128 units made the release cue stable at 16px and lifted
legibility, balance, scalability, and craft. Folded into `DESIGN_PLAYBOOK.md` §5.
[casebook/2026-07-13-media-hub.md](../casebook/2026-07-13-media-hub.md) — keeping the corner hub-node off the H
preserved the letter at 16px; the earlier masked glow fused its silhouette into
a C-shaped blob.
**Correction (owner review 2026-07-16):** this case is now the canonical example
of the *monogram trap* (L22), not a mark to emulate. Keeping the node off the H
is still correct *mechanically*, but a bold H on a gradient tile is exactly the
generic result the owner rejects — mechanical compliance is a floor, not
distinctiveness. Treat media-hub as a cautionary contrast to fado, not a model.


*Additional evidence (2026-10-18 distillation):* [a quiet agent tray](../casebook/2026-08-15-agent-watcher-tray.md)
— a mailbox's raised flag read only once the **whole** flag, post included,
was the accent colour: a thin post in the body's colour vanished at 16px and
detached the flag. An accent's support is part of the accent's two pixels.

## L17 — Express small asymmetry through position before rotation
When a proof gate, badge, or counter is only a few pixels wide at the final
size, keep its critical edges on the raster rhythm and create character through
an off-axis **position**. A slight rotation that looks refined at 1024 often
spends the 16px counter on diagonal anti-aliasing. Rotate only if the pixel zoom
still shows every essential gap as two deliberate pixels.
*Why:* legibility and scalability are tied as the weakest first-pass axes;
subtle rotation consumes both without adding a new recognisable silhouette.
*Evidence:* [casebook/2026-07-13-iconflow-brand.md](../casebook/2026-07-13-iconflow-brand.md) — replacing an 8°,
224-unit gate with an offset, axis-aligned 256-unit gate and 128-unit counter
lifted legibility 3→4 and scalability 3→5. Folded into
`DESIGN_PLAYBOOK.md` §2/§5.

## L18 — A semantic master may need a geometry-linked target composition
“One master” means one recognisable geometry and source of truth, not one
literal full-card composition forced onto every surface. Give background,
mark, and signature stable semantic groups; when a 16px monochrome tray target
cannot preserve the app card's hierarchy, keep a mark-only `tray.svg` that
reuses the same core paths. Review and QA must inspect the exact transformed
bytes that the build emits.
*Why:* converting a full opaque card's alpha directly to a macOS template yields
a featureless black square, while separately redrawing a tray logo allows the
identity to drift.
*Evidence:* [casebook/2026-07-13-iconflow-brand.md](../casebook/2026-07-13-iconflow-brand.md) — semantic groups plus the
geometry-linked tray source preserved the rail, gate, and stepped terminal in
both color and template output. Folded into `SVG_TECHNIQUES.md` §11 and
mechanized through `preview_assets`, `tray_svg`, and fail-closed template
extraction.

## L19 — Continuous dual-flow marks need post-bake stroke mass for 16px counters
An elegant dual-flow S/ribbon that wins silhouette bake-off can still fail first-pass legibility/scalability if stroke mass is tuned at 128px. After choosing the continuous dual-flow concept, enlarge envelope + stroke until the 16/32 pixel-zoom still shows open counters on both lobes — before shipping.
*Why:* thin continuous curves anti-alias into a flat blob at favicon size even when the black silhouette concept is correct.
*Evidence:* [casebook/2026-07-20-xrl-screening-favicon.md](../casebook/2026-07-20-xrl-screening-favicon.md) — first-pass S scored legibility/scalability 3; raising stroke ~128→148 and expanding the path envelope lifted both to 5.

## L20 — Allocate the 16px pixel budget before authoring the first finalist
On the 1024 grid, treat 64 units as roughly one output pixel. Before drawing,
give every idea-carrying accent or negative-space cut at least two pixels
(≈128 units) and every required separation at least one pixel (≈64 units). If
the concept cannot meet that budget inside its keyline, discard it before the
bake-off rather than using review to discover that its signature vanished.
*Why:* legibility and scalability remain tied as the weakest first-pass axes
across the casebook; the repeated failure is budgeting shapes at 128px and only
later discovering their 16px pixel cost.
*Evidence:* [casebook/2026-07-11-snowy-twitch-bot.md](../casebook/2026-07-11-snowy-twitch-bot.md),
[casebook/2026-07-12-ctrl-rescue.md](../casebook/2026-07-12-ctrl-rescue.md),
[casebook/2026-07-18-snowy-twitch-bot-fox-badge.md](../casebook/2026-07-18-snowy-twitch-bot-fox-badge.md),
and [casebook/2026-07-20-btrw-browser-proxy.md](../casebook/2026-07-20-btrw-browser-proxy.md).
[casebook/2026-07-24-jp-auction-opportunity-desk.md](../casebook/2026-07-24-jp-auction-opportunity-desk.md)
confirmed the preventive form of this rule: a 136-unit hourglass waist and
132-unit semantic accent cleared legibility and scalability on the first
16px review pass.
[casebook/2026-07-27-agent-terminal-status.md](../casebook/2026-07-27-agent-terminal-status.md)
is the positive control: budgeting a 152-unit aperture and 144-unit path notch
before the bake-off produced a first-pass 4/5 for both legibility and
scalability.
Folded into `DESIGN_PLAYBOOK.md` §2.

## L21 — Distinctiveness is specificity: make the mark a specific object, not a letter on a tile
The strongest icons in the canon each BE a specific, ownable thing whose
blacked-out silhouette names an object — a price tag, a cut gem, a folded map, a
maneki-neko, an "F" made of plates. The weakest are a bare initial or generic
shape on a gradient tile with a corner accent: they pass every mechanical check
and still read as generic, because the silhouette says nothing. Run the
**name-the-thing test** (CONCEPTING §4): if the honest one-noun answer is "the
letter X" or "a rounded square," the concept has no specificity — fix the idea,
not the polish.
*Why:* users read silhouettes before color or detail; a silhouette that names an
object is remembered, a letter-on-a-tile is not.
*Evidence:* owner-curated canon —
[fado](../casebook/2026-07-16-fado-website.md) (plate-F),
[bargain-hunter](../casebook/2026-07-16-bargain-hunter.md) (price tag),
[snowy-repo-quest](../casebook/2026-07-16-snowy-repo-quest.md) (gem),
[career-cat](../casebook/2026-07-16-career-cat.md) (maneki-neko),
[tgs-planning-site](../casebook/2026-06-19-tgs-planning-site.md) (folded map).
Confirmed again by a later gateway-site case (kept out of this repo), where a
bold access-ticket silhouette beat both a monogram initial and decorative
seasonal motifs that died at 16px.
Folded into `CONCEPTING.md` ("Distinctiveness = specificity" + exemplar gallery),
`DESIGN_PLAYBOOK.md` §6/§7, `REVIEW_CHECKLIST.md` axis 2, and an advisory
`iconflow/qa.py` generic-silhouette warning.

## L22 — A letter earns a favicon only by fusing into the object; a bare monogram scores ≤3
A brand initial is legitimate only when it is *built out of* the metaphor's
geometry (fado's "F" is stacked plates). A plain letter set on a gradient square
is the monogram trap: legible but generic. Score it ≤3 on distinctiveness and
fix the shape/idea, never ship it as-is.
*Why:* legibility and distinctiveness are different axes; a bare monogram buys
the first and forfeits the second, which is why it clears `check` yet feels dead.
*Evidence:* [fado](../casebook/2026-07-16-fado-website.md) (plate-F reads as
tableware, memorable) vs. [media-hub](../casebook/2026-07-13-media-hub.md)
(bold-H-on-gradient-tile — mechanically clean, distinctiveness 4 in its own
record, yet the owner's canonical example of a mediocre monogram; see the L16
correction). Folded into `CONCEPTING.md`'s lens table and cliché filter, and
`SVG_TECHNIQUES.md` §7 (letter mark demoted to fallback).

## L23 — Feed the evolution loop a success canon, not only failures
`case stats` can only learn from what the casebook holds. When the casebook is
built almost entirely from iterated/repaired sessions, the system optimizes for
passing its own mechanical gates and never learns what *excellent* looks like — it
even recorded a mediocre monogram (media-hub, distinctiveness 4) as a shipped
success. Periodically record the owner's best shipped marks as **reference
exemplars** so the gallery, the rubric bar, and the stats all measure against real
quality, not just against the last bug.
*Why:* a self-evolving system converges on whatever its evidence rewards; with no
positive exemplars it converges on "passes check," not "compelling."
*Evidence:* the 2026-07-16 gold cases (fado, bargain-hunter, snowy-repo-quest,
career-cat) were added retroactively to rebalance a casebook that was dominated by
creator-favicon and repair-driven cases. Folded into `EVOLUTION.md` §1 (RECORD
also means record exemplars) and `CONCEPTING.md`'s gallery.

## L24 — For routing objects, semantic topology must be continuous in the silhouette
When a mark promises that several inputs converge into one route, every claimed
input must visibly join the shared trunk in the blacked-out silhouette. A
floating connector can remain legible and mechanically clean at 16px while
still contradicting the product model. Draw the connectivity graph before
polishing color; then verify the same connections at 16/32px.
*Why:* topology is the meaning of a routing mark. A disconnected shape is a
semantic craft failure, not a cosmetic gap that color or outlines can repair.
*Evidence:* [casebook/2026-07-22-ai-agent-entrypoint-guide.md](../casebook/2026-07-22-ai-agent-entrypoint-guide.md) — a three-head
splitter passed automated QA but left the centre head floating until a
raster-aligned centre rail joined it to the trunk. Folded into
`DESIGN_PLAYBOOK.md` §2.

## L25 — A gradient shared across differently-sized shapes says "different", not "same"
A single `linearGradient` in `userSpaceOnUse` spanning two shapes is a tempting
way to draw "these are held at one level": the band lands at the same absolute
height on both. Rendered, the taller shape reaches into a different part of the
ramp and comes out a visibly different tone — so the device draws exactly the
opposite of its intended meaning, and at 16px the shape that reaches the dark
end reads as *unlit*. Express sameness by making the shapes **look identical**
(one gradient definition applied per-shape in object-bounding-box space), not by
running one ramp through them.
*Why:* the eye compares the two fills directly; it does not reconstruct the
canvas-space geometry that made them differ.
*Evidence:* [casebook/2026-08-04-lumendeck.md](../casebook/2026-08-04-lumendeck.md) — the shared-ramp pair was
killed at bake-off in favour of identical per-shape ramps.

## L26 — If a mark needs three elements, budget every semantic gap at 128 units first
Three elements can be affordable at 16px, but only if each gap between them is
about **128 units on the 1024 grid** (two clear rendered pixels). Decide that
before committing to the third element: a first pass with a 72-unit gap fused
its shapes into one blob at 16px and read as "blurry". If two gaps cannot both
afford 128 units inside the safe area, it is a two-element concept — shrink the
idea rather than the gaps.
*Why:* below two pixels a gap is anti-aliasing, and anti-aliasing is what the
eye reads as low quality.
*Evidence:* [casebook/2026-08-04-lumendeck.md](../casebook/2026-08-04-lumendeck.md) — widening both gaps to exactly
128 units is what made a three-element mark legible at 16px. Extends
`DESIGN_PLAYBOOK.md` §5's rule for negative-space devices to inter-element gaps.

## L27 — A row of same-width blocks of rising height is a bar chart, whatever you meant
Any stepped row of equal-width rectangles collides with analytics, signal
strength and equaliser icons — the silhouette borrows that meaning and no
styling recovers it (this is L9 applied to the most common abstract layout).
When rectangles must read as *screens*, use **orientation contrast**: a
landscape rectangle beside a portrait one is unmistakably monitors and matches
no system icon.
*Evidence:* [casebook/2026-08-04-lumendeck.md](../casebook/2026-08-04-lumendeck.md) — the stepped three-panel
concept was killed on the silhouette strip; the landscape+portrait pair shipped.


*Generalized (2026-10-18):* the collision is with **any row of equal repeated
elements**, not only rising bars. [A pattern-card mark](../casebook/2026-08-22-shot-coherence-pattern-card.md)
put three equal holes in a row and got a filmstrip / SIM card; the same three
holes **staggered onto a diagonal** read as a twill weave and stopped colliding,
at no pixel cost. Break a repeat by stagger or by orientation contrast before
styling it.

## L28 — Spend the whole tile: full-bleed the mark before you tune anything else
A mark drawn *inside* a tile pays for the margin twice — once in the container
and once in every counter, gap and cut it can no longer afford. When a concept
reads at 128px and mushes at 16px, the first move is not thicker strokes or
fewer elements: it is deleting the background tile and letting the object BE
the icon. Going full-bleed typically returns 250–300 units of grid, which is
exactly the budget L20/L26 ask for.
*Why:* legibility is the casebook's chronically weakest first-pass axis, and its
most common single cause is a mark sized to look comfortable on a 1024 canvas
instead of sized to spend it.
*Evidence:* [casebook/2026-08-05-yorozora-seal.md](../casebook/2026-08-05-yorozora-seal.md) — a 744-unit tile left
~28 units between strokes (0.4px at 16px); full-bleed bought ~280 units and paid
for heavier strokes *and* 64+ unit counters.
[casebook/2026-08-08-snowy-site-caret-keycap.md](../casebook/2026-08-08-snowy-site-caret-keycap.md) — an
independent confirmation: all three first-round concepts were marks inside
tiles and all three mushed at 16px; the same three ideas full-bleed were
immediately legible. Folded into `DESIGN_PLAYBOOK.md` §2.

## L29 — A full-bleed container still needs one non-square feature, or its footprint is just a rounded square
Full-bleed solves the pixel budget (L28) but re-opens L8: if the object's outline
runs parallel to the canvas, the alpha footprint is a rounded square and the
silhouette gates cannot see the object at all. Give the container **one
measurable departure from the square** — a perspective taper, an asymmetric
corner, a protruding tail. A taper needs to be big to read: a base roughly
**1.5× the top edge** (904 vs 604 units) is visible at 32px; 760 vs 700 is not.
*Why:* "full-bleed" and "distinctive" are different problems, and passing the
first makes it easy to believe you passed the second.
*Evidence:* [casebook/2026-08-08-snowy-site-caret-keycap.md](../casebook/2026-08-08-snowy-site-caret-keycap.md) —
the near-square full-bleed cap scored distinctiveness 3 because its footprint
read as a generic up-chevron button (L9); widening the base to 904 against a
604 top face named a keycap and lifted it to 4 with no change to the glyph.

*Additional evidence (same-mark before/after):*
[casebook/2026-08-29-night-market-storefront-favicon.md](../casebook/2026-08-29-night-market-storefront-favicon.md)
shipped one mark twice. On an opaque card it scored distinctiveness 4 and its
silhouette strip was a featureless rounded square. Deleting the card and
rebuilding the signature cut as real geometry that opens the bottom edge — plus a
pole overhanging both sides as a second non-square feature — moved distinctiveness
to 5 with every other axis unchanged. Deleting a card also removes whatever
contrast the card was providing: a full-bleed light mark on transparent dissolves
on a white tab bar, so budget a keyline (40 units held here) as part of the move,
not as an afterthought.

## L30 — Punch the glyph through the object; do not lay it on top
When an opaque object carries a glyph, cutting the glyph clean through it
(`fill-rule="evenodd"`) rather than painting it on the surface costs nothing at
16px and buys the whole silhouette axis: an overlaid glyph is invisible once the
mark is blacked out, while a cut one is part of the shape the bake-off actually
judges (L3). It also keeps the mark to one dominant foreground shape (L1), and
the cut adapts to whatever the page behind it is.
*Why:* the overlaid and cut versions look identical in colour, so the choice
feels cosmetic — but only one of them survives the test that decides the
concept.
*Evidence:* [casebook/2026-08-08-snowy-site-caret-keycap.md](../casebook/2026-08-08-snowy-site-caret-keycap.md) —
the two versions were indistinguishable at 16px; the cut version put the caret
into both silhouette rows and won the bake-off on that alone.

## L31 — A 16px icon has room for exactly one idea
When a brand's full meaning has two parts, draw the one that names the business
and let the wordmark, the name story, or the page copy carry the other. A second
meaning bolted onto a working mark reliably costs the first one: it either
detaches, unbalances the primary glyph, or only reads at a size where the icon
was never in trouble.
*Why:* every additional idea competes for the same ~16 pixels the first idea
already needed.
*Evidence:* [casebook/2026-08-05-yorozora-seal.md](../casebook/2026-08-05-yorozora-seal.md) — three variants
adding "open sky" to a working 万 seal each broke it (a lidded box at 16px, a
detached floating 一, a chamfer that only read by shortening the 一); the
single-idea champion shipped unchanged.

## L32 — A bordered card cannot pass a maskable safe-zone audit; leave the frame to the interface
A square frame's corner sits at **1.41× its half-width**, so fitting it inside a
40% safe circle forces the frame down to ~57% of the tile — by which point it no
longer reads as a card. Neo-brutalist ink borders and offset shadows belong to
the UI, not the icon: ship the palette and the glyph in the mark. This is the
maskable-geometry counterpart to L12 (outer effects are real footprint).
*Why:* adaptive icons crop by geometry, and the corner of a frame is the
farthest-out part of the drawing.
*Evidence:* [casebook/2026-08-06-yorozora-node-graph.md](../casebook/2026-08-06-yorozora-node-graph.md).
[casebook/2026-08-08-snowy-site-caret-keycap.md](../casebook/2026-08-08-snowy-site-caret-keycap.md) applied it
preventively — the site it serves is neo-brutalist ink-on-paper, and the favicon
carries the palette while the ink frame and offset shadow stay in the CSS.

## L33 — A vertical cut above a detached round accent reads as punctuation
A near-vertical negative-space cut and a detached circular accent can each be
valid devices, yet their alignment groups them into an exclamation mark at
16px. Strip color, inspect the 16px silhouette, and compare their centerlines
before polishing. Offset the cut by at least two output pixels (about 128 units
on the 1024 grid), change its angle, or remove one device.
*Why:* Gestalt grouping wins before object recognition at favicon size; a
familiar punctuation mark is a stronger reading than the intended object.
*Evidence:* [casebook/2026-08-09-private-media-route-fan.md](../casebook/2026-08-09-private-media-route-fan.md).
Folded into `DESIGN_PLAYBOOK.md` §5 and `CONCEPTING.md` §4.

## L34 — Viewpoint is part of the concept, not a finishing choice
Run the name-the-thing test at both 128px and 16px. If an object metaphor names
a stronger unrelated noun from the chosen angle, reframe or rotate the object
before adding detail. A viewpoint change can create the broad masses and open
counters small sizes need; extra seams and highlights usually reinforce the
wrong reading.
*Why:* an object's silhouette is determined as much by viewpoint as by contour,
and icon scale removes the detail that might have disambiguated a weak angle.
*Evidence:* [casebook/2026-08-09-private-media-discovery-pearl.md](../casebook/2026-08-09-private-media-discovery-pearl.md).
[Sky Courier](../casebook/2026-08-12-sky-courier.md) extends the same gate:
when a flying creature stayed abstract from every small viewpoint, promoting
the job-bearing satchel to the noun and building flight into its flap restored
the specific reading. Folded into `DESIGN_PLAYBOOK.md` §3 and §5 and
`CONCEPTING.md` §4.

## L35 — A blocked Review Lab changes the evidence path, not the quality gate
If a managed browser refuses a local Review Lab, do not bypass the policy and
do not treat the missing interactive view as approval. Inspect the static sheet
plus every exact target asset at actual 16/32px sizes, record all six scores and
notes in the source-bound approved fallback, and let `ship` re-run QA and verify
the digest. Report the interactive check as blocked.
*Why:* the fallback remains auditable only when it is bound to the reviewed SVG
and preserves the same ≥4/5 rubric floor; otherwise a browser limitation becomes
an undocumented gate bypass.
*Evidence:* [casebook/2026-08-09-private-media-discovery-pearl.md](../casebook/2026-08-09-private-media-discovery-pearl.md).
Folded into `WORKFLOW.md`, `REVIEW_CHECKLIST.md`, and the iconflow skill.

## L36 — Stateful toggle families need a large outer-edge verb
For adjacent automation toggles, preserve one object silhouette per feature and
express on/off through a change in the object's outer contour that survives as at
least two rendered pixels at 16px (about 128 units on the 1024 grid). Do not make
state depend only on color, a tiny overlay badge, an interior dot, or a slash.
*Why:* operators compare neighboring controls peripherally; small overlays vanish
before the shared noun does, leaving two states that look identical at control size.
*Evidence:* [casebook/2026-08-10-yukoe-live-language-controls.md](../casebook/2026-08-10-yukoe-live-language-controls.md) —
moving speech state from a small handle/shell into a broad call wing versus a deep
outer notch, and translation state into an open versus closed phrasebook, raised
legibility 3→4 and scalability 3→4. [Yukoe Automatic Speech
Controls](../casebook/2026-08-14-yukoe-automatic-speech-controls.md) confirmed
the rule across nine adjacent states: concrete content nouns plus a 4–6px
stateful right edge survived after gradients and color were removed. Folded
into `DESIGN_PLAYBOOK.md` §5.

## L37 — A new style must beat its nearest existing family at 16px
A catalog family earns a new name only when its **structural move** remains
visible at native 16px and is still separable from the closest existing family
after color is discounted. If its defining seam, texture, or highlight vanishes
and the remaining mass uses the same construction model as an existing family,
reject or replace it; polishing the 128px treatment only inflates the count.
*Why:* a style catalog is useful only when each choice changes how the designer
constructs, simplifies, and reduces the semantic object. Large-size decoration
that disappears at the product size behaves like a filter, not a technique.
*Evidence:* [casebook/2026-08-12-iconflow-style-catalog-expansion.md](../casebook/2026-08-12-iconflow-style-catalog-expansion.md) —
the proposed plush family reduced to clay/cut-paper once its seam vanished, so it
was removed and replaced by a woodcut relief topology. Folded into
`STYLE_CATALOG.md`'s selection contract.

## L38 — Put the identifying trait on the outer silhouette before the surface
A species cue, character identity, gait, or damage mark is not dependable when
it exists only as eyes, color, a highlight, or a painted slash. Hide every
interior feature and inspect 16px/32px: the outer contour must still carry the
noun and the signature. Budget a silhouette change of roughly two output
pixels (about 128 units) when it is the feature that makes the object ownable.
*Why:* small-size reduction removes surface information before it removes the
container; a round animal head, intact horn, or visor-led bust becomes generic
even when its large render is beautifully painted.
*Evidence:* [Catnap Focus](../casebook/2026-08-12-catnap-focus.md) moved the
ears into the outer contour; [Quiet Hero](../casebook/2026-08-12-quiet-hero.md)
made the head-and-collar profile identify the character;
[Boss Helm](../casebook/2026-08-12-boss-helm.md) replaced a painted fracture
with missing horn mass; [Trail Tail](../casebook/2026-08-12-trail-tail.md)
preserved gait, belly counter, and lifted tail in one line silhouette; and
[Yukoe Listening Puff](../casebook/2026-08-11-yukoe-listening-puff.md)
replaced paired generic animal ears with one oversized listening shell. Folded
into `DESIGN_PLAYBOOK.md`'s family table and anti-patterns.

## L39 — Stained-glass leading must separate the object from its support field
Heavy leading can divide panes correctly and still erase the object when it has
the same value as the card around it. At 16px, verify that the leading produces
a continuous, nameable perimeter on the chosen field before judging the pane
colors. If the object becomes several bright fragments, change the field value
or the leading—not the pane decoration.
*Why:* stained-glass topology depends on both internal division and external
containment; losing the perimeter turns construction into confetti.
*Evidence:* [Koi Return](../casebook/2026-08-12-koi-return.md) changed from a
dark-on-dark field that split the fish into fragments to a pale glass field
that preserved one side-view koi at 16px. Folded into `DESIGN_PLAYBOOK.md`'s
stained-glass contract.

## L40 — A woven relationship must preserve two routes, not one familiar loop
When interlace represents people or exchange, both bands must own visible
direction, mass, and at least one readable crossing at 16px. A dominant upright
loop with a secondary color patch collapses into a power glyph, chain link, or
decorated monogram. Trace each route separately in the pixel zoom and run the
universal-symbol collision test before approval.
*Why:* the relationship is carried by topology between participants; if one
route disappears, color cannot reconstruct the intended social meaning.
*Evidence:* [Keepsake Knot](../casebook/2026-08-12-keepsake-knot.md) rebalanced
two unequal bands around one offset 128-unit counter after its first crossing
read as a power glyph. Folded into `DESIGN_PLAYBOOK.md`'s woven contract.


*Additional evidence (2026-10-18):* [a pattern-card mark](../casebook/2026-08-22-shot-coherence-pattern-card.md)
— interlace is a collision factory. Two crossing band systems landed on a
hashtag, a plus, a dagger or a chain link, and braids or twists that owned a
fine silhouette at 128px closed every counter at 16px, because diagonal bands
cannot hold the 128-unit budget (L17, L19). When a brief asks for a weave,
budget **orthogonal** construction with real cuts from the first sketch.

## L41 — The material layer may enrich the noun, but it may not name it
For a technique-led icon, remove the technique's decorative or optical layer
before approval: glass transparency, carved texture, brush distress, chrome
reflection, or pane color. The remaining structural base—opaque skeleton,
raised ink field, main brush mass, or solid contour—must still name the same
object at 16px. If the noun disappears, re-author the structure instead of
making the material effect louder.
*Why:* material richness is the first information reduction removes. A style
whose subject depends on that richness behaves like a large-size illustration
filter, not a small-icon construction grammar.
*Evidence:* [Co-op Lock](../casebook/2026-08-12-co-op-lock.md) replaced
unrelated translucent rectangles with one continuous opaque readiness
skeleton; [Forest Familiar](../casebook/2026-08-12-forest-familiar.md) moved the
owl species into the raised outer field so its woodcut gouges could remain
semantically disposable. Folded into `DESIGN_PLAYBOOK.md` §3.

## L42 — Color and template tray targets must preserve one identity in two reductions
For an established mascot or brand mark, keep its palette and signature trait
in the color tray asset; gain presence by tightening the framing before
recoloring or simplifying the identity. In the alpha-derived template, encode
essential eyes, expression, counters, or seams as broad transparent cuts rather
than same-color foreground details. Inspect both real 16px outputs: neither a
faithful color mark nor a readable template alone is sufficient.
*Why:* color reduction and alpha reduction discard different information. A
recolored silhouette can stop belonging to the product, while a faithful mark
whose features share the foreground fill collapses into a featureless template.
*Evidence:* [Yukoe Tray Negative Space](../casebook/2026-08-11-yukoe-tray-negative-space.md)
raised legibility and scalability from 1 by cutting the face through the
silhouette; [Yukoe Tray Brand Fidelity](../casebook/2026-08-12-yukoe-tray-brand-fidelity.md)
restored the white face and pink listening ear, then increased occupied area
with a tighter crop. [Yukoe Windows Tray Brand
Parity](../casebook/2026-08-14-yukoe-windows-tray-brand-parity.md) proved that
the color and alpha reductions sometimes require separate linked sources;
[IconFlow Petal Haypile](../casebook/2026-08-14-iconflow-petal-haypile-temporary.md)
showed that a linked contrast halo can adapt an approved full-card mascot to a
light tray without redrawing its primary geometry. Folded into
`DESIGN_PLAYBOOK.md` §5 and `SVG_TECHNIQUES.md` §11.

## L43 — Package manifests own both the exact raster dimensions and filenames
When a platform package or store manifest names fixed logo slots, render every
slot directly from the reviewed vector master at its exact pixel dimensions,
inspect those actual rasters, and then install them under the manifest's exact
filenames. Do not treat a generic size-suffixed export or one large bitmap as
evidence that the packaged assets are correct.
*Why:* the vector may reduce cleanly while packaging still fails on a filename
contract, and a packager's implicit downscaling can hide a slot-specific
small-size regression.
*Evidence:* [Yukoe MSIX Assets](../casebook/2026-08-12-yukoe-msix-assets.md)
preserved the reviewed listening-puff geometry in exact 44, 50, and 150px Store
slots, then fixed the package by assigning the required manifest names. Folded
into `OUTPUT_TARGETS.md`.

## L44 — Put the action beside a compact noun before putting it above
When a tiny utility mark must carry both a specific object and an action, test
the action accent on a side edge first. At 16px, an accent above a compact object
readily becomes a chimney, antenna, or upload arrow and replaces the intended
noun. In the blacked-out proof, require at least two pixels of lateral extension
while the primary mass still names the same object.
*Why:* small-size grouping gives vertical appendages familiar meanings before
color can explain their role; lateral displacement preserves the noun and turns
the appendage into an edge interaction.
*Evidence:* [Input State Recovery](../casebook/2026-08-13-input-state-recovery.md)
moved its release tab from the keycap's top edge to its side after the top version
read as a chimney. Folded into `DESIGN_PLAYBOOK.md` §5.

## L45 — Promote a product mark as one source-bound transaction
When an approved candidate becomes the current product mark—even temporarily—
update the editable master, linked target sources, review receipt,
deterministic outputs, product-facing copies, and status documentation in one
reviewable change. Preserve the superseded mark as named historical evidence
instead of leaving two files that both claim to be current.
*Why:* a logo is a distributed product state. Updating only the visible SVG can
leave favicons, tray assets, receipts, and documentation bound to different
identities, making both rollback and future design work ambiguous.
*Evidence:* [IconFlow Petal Haypile](../casebook/2026-08-14-iconflow-petal-haypile-temporary.md)
promoted an owner-selected Round 3 mark across source, receipt, 23 deterministic
outputs, website assets, and brand-status documentation while retaining Flow
Gate as historical rationale. Folded into `BRAND_SYSTEM.md`.
*Mechanized (0.7):* `iconflow brand build --ship` moves icons, lockups, tiles
and social cards together from one approved mark and records them in one
manifest; `iconflow brand sync` finds what a consuming project still carries
of the retired mark (`docs/BRAND_KIT.md`).

## L46 — Swapping a carried object at the size of the one it replaces inherits its failure
When a mark already carries something and the brief asks for a different
something, drawing the new object into the pocket the old one occupied is a
polish move, and it inherits every small-size property of the object it
replaced. If the outgoing accent was a coloured speck at 16px, the incoming one
will be too. Growing the carried object until it is the composition's **second
mass** is a concept change — it re-cuts the whole layout — so run it through the
bake-off rather than through review.
*Why:* an accent's legibility is set by its area and its clearance, not by what
it depicts; the swap feels like an edit but the failure is inherited from the
geometry, which the edit did not touch.
*Evidence:* [Balloon Haypile](../casebook/2026-08-20-iconflow-balloon-haypile-demo.md) —
a balloon drawn into the three petals' 240x250-unit pocket behaved exactly like
the petals, and the pocket could not grow because the body's shoulder left only
28–70 units of clearance (L26 wants 128). The same round's small carried
parachute failed identically, which is what proved the rule was about size, not
subject. [Canopy Haypile](../casebook/2026-08-20-iconflow-canopy-haypile-demo.md)
re-cut the composition instead and shipped. Folded into `CONCEPTING.md` §3.

## L47 — On a coloured card, a coloured element's outline IS its silhouette
The visual-silhouette strip judges luminance, so a coral/gold/violet shape on a
graphite card blacks out together with the card: everything the distinctiveness
gate can see is the light outline around it. Budget that outline as a silhouette
line — **two output pixels at the smallest size where the element must still be
nameable** — not as a decorative edge at the size you are drawing. `check`'s
2.3%-of-viewBox stroke floor is a vanishing test, not a silhouette test, and a
stroke can clear it and still fail this.
*Why:* the axis that decides the concept is measured on an image where the
element's own fill contributes nothing.
*Evidence:* [Balloon Haypile](../casebook/2026-08-20-iconflow-balloon-haypile-demo.md) —
a 28-unit outline (comfortably above the 23.5-unit floor) fragmented into dots by
48px and vanished by 32px; 40 units carried the ring to 48px and lifted
legibility, balance and scalability from 3 to 4 with no change to the concept.
Folded into `DESIGN_PLAYBOOK.md` §2.

## L48 — A tray source's template is its alpha: give it exactly ONE broad cut, away from any join
A tray source that is opaque wherever its halo reaches renders a perfectly good
colour icon and a featureless black lozenge in the menu bar, because the alpha
reduction keeps only the outer contour and whatever is cut clean through it.
Encode the single feature that identifies the mark — an eye, a counter, one
seam — as a broad transparent hole. Exactly one: cuts are paid for twice,
because every hole that rescues the template also removes colour from the asset
the taskbar shows. And place it away from any join between two shapes, where a
hole reads as a bite out of the contour rather than as a feature.
*Why:* colour reduction and alpha reduction discard different information (L42),
so the same source must carry the identity twice, and the alpha version has only
holes to say it with.
*Evidence:* [Balloon Haypile](../casebook/2026-08-20-iconflow-balloon-haypile-demo.md) —
`alpha` mode gave a two-lump blob and `contrast` mode gave speckle; two gore
seams plus a hay-cove seam then fixed the template and wrecked the 32px colour
tray (the balloon read as a "0"); one broad eye cut fixed both.
[Canopy Haypile](../casebook/2026-08-20-iconflow-canopy-haypile-demo.md) — the
same cut placed on the muzzle-to-head seam read as a bite until it moved 44 units
inboard. **Mechanized:** `iconflow check <master> --tray-svg <tray.svg>` compares
the two reductions the build actually emits and reports a template that kept
none of the colour mark's features. It is advisory — a heuristic about a linked
variant — so it informs the designer without gating `ship`.

## L49 — A contrast halo is drawn under the mark, never carved into it
The obvious way to give a tray mark a halo is to add a graphite `stroke` to each
shape. A stroke is centred, so half of it lands *inside* the path: a 126-unit
halo on a shape whose master version carries a 70-unit warm stroke does not add
28 units of ring, it removes 98 units of the mark. Thin elements lose their
colour entirely and read as dark bars. Draw the halo as a **wider stroke in a
first pass, then restore the master's exact geometry on top** — the tray is then
the same mark wearing a ring, not a thinner mark.
*Why:* the halo exists to protect the mark's identity on a light bar; a centred
stroke spends that identity to buy the protection.
*Evidence:* [Canopy Haypile](../casebook/2026-08-20-iconflow-canopy-haypile-demo.md) —
single-pass halos turned 64-unit risers into dark bars and stripped most of the
head's warm area on a white bar; the two-pass halo restored both.
Folded into `SVG_TECHNIQUES.md` §11.


*Alternative (2026-10-18):* a transparent favicon can skip the halo entirely by
**splitting one hue into a deep and a lifted tint** (deep on one half, lifted on
the other). Each half carries contrast against one of the two tab colours, so
the mark holds on white and on near-black without a keyline.
*Evidence:* [a colour-system specimen jar](../casebook/2026-10-18-color-system-specimen-jar.md).
Held as a technique, not a rule: one case.

## L50 — A suspended mark needs air and two lines, or it is an umbrella
A dome over a body is an umbrella, a mushroom or a table lamp before it is a
parachute — L9 applied to the most common "carried from above" layout. Three
things separate them, and all three are geometry, not styling: the canopy is
**panelled** so it reads as fabric rather than a solid cap; at least **two output
pixels of clear air** (about 128 units) separate hem from load, which is what
turns *wearing* into *hanging from*; and the suspension is **two unequal lines
from the hem's outer ends** rather than one central stem, which also reads as
drift.
*Why:* a single stem is the defining feature of the objects this collides with,
and without air the two masses fuse into one silhouette that the collision wins.
*Evidence:* [Canopy Haypile](../casebook/2026-08-20-iconflow-canopy-haypile-demo.md) —
a shallow solid dome on short inboard risers scored distinctiveness 3 and named a
mushroom; 36-unit panel seams and a visible V fixed the noun, and opening 115
units to 130 fixed the relationship. Folded into `DESIGN_PLAYBOOK.md` §5.

## L51 — In a dense control family, keep the noun familiar and give state its own rail
When several small UI controls sit side by side (18–24px buttons, toolbar
toggles), forcing each one into an ownable filled silhouette makes neighbouring
actions read as unrelated objects. Keep the **familiar feature noun in a stable
left-hand line field**, and express ON / OFF / BLOCKED in a **separate two-pixel
state rail** with consistent geometry (bow outward, close inward, two still
bars). Distinctiveness belongs to the app icon; a control row has to be scanned.
*Why:* the job of a control is to be found among its siblings, so the variable
must be state, not shape.
*Evidence:* [Yukoe button icon recovery](../casebook/2026-08-14-yukoe-button-icon-recovery.md) —
filled "folded folio" blobs scored colour 3 and broke feature recognition;
line nouns plus one shared rail shipped at 5/4/5/4/5/5. Folded into
`DESIGN_PLAYBOOK.md` §6.

## L52 — A coloured band on a dark block is a folder tab until a wedge and a cut say otherwise
A coloured band resting on a dark block reads as a folder tab or a card header
first. What converts it into a lifting page is a **wedge-shaped counter** (a gap
that widens from hinge to free end — 46 units at the hinge, 78 at the free end
in the shipped case) plus **one angled corner cut** on the page, because folder
tabs are uniform-height and never cut at an angle. The overhang of the page past
the block's edge (28 units) is the third cue.
*Why:* the collision is a geometry collision, so only geometry resolves it;
colour and texture do not.
*Evidence:* [yonago-koyomi favicon](../casebook/2026-08-15-yonago-koyomi-favicon.md) —
distinctiveness 3 → 4 once the slot became a wedge and the corner was cut.

## L53 — Repeated teeth cannot say "torn" at 16px; use one large irregular event
Perforation, serration and other repeated-tooth edges need so much width per
tooth to survive 16px that only 3–5 teeth fit, and 3–5 large teeth read as a
crown, a fort or a saw — never as *torn*. If an edge must say torn, cut **ONE
large irregular event** (a single missing corner, one uneven tear) and let the
rest of the edge stay clean.
*Why:* a pattern needs repetition to be read as a pattern, and repetition is
exactly what 16px removes (L7, L31).
*Evidence:* [yonago-koyomi favicon](../casebook/2026-08-15-yonago-koyomi-favicon.md) —
a perforated tear-off edge named a crown; one clean edge plus the lifting page
restored the calendar noun. Folded into `DESIGN_PLAYBOOK.md` §6.

## L54 — Inspect the 128/256px alpha and silhouette strips for spikes before scoring craft
A doubled-back segment in a path (right, up, left with no width) is invisible in
the source and at 16px, but renders as a visible pip from about 128px up. The
automated `check` does not catch it. Before scoring *craft*, look specifically at
the **128px and 256px alpha-footprint and visual-silhouette strips** for spikes,
pips and hairs; score the bake sheet's 128px cell, not only the native row.
*Why:* craft failures at large sizes ship into the Tauri, Electron and PWA
targets even when the favicon is perfect.
*Evidence:* [yonago-koyomi favicon](../casebook/2026-08-15-yonago-koyomi-favicon.md) —
a retraced hinge segment produced a pip at 128px that two 16px passes never
showed. Folded into `REVIEW_CHECKLIST.md`.

## L55 — A transparent tray mark needs a geometry-linked contrast edge
A mark can pass the silhouette test and still become unreadable when its dark
brand fill lands on a dark taskbar or its light edge lands on white. Review the
exact 16 px color tray bytes on white, `#808080`, and `#0b0d12`; add the thinnest
geometry-linked contrasting edge that survives all three, starting near **32
units** and growing only as needed up to roughly **64 units** on the 1024 grid
(0.5–1 output pixel). Keep the app composition unchanged, preserve every
semantic gap, and verify that the same alpha remains clean under macOS template
recoloring.
*Why:* changing the app palette fragments the identity, while a second glyph
adds small-size noise; a target-specific keyline preserves one silhouette and
spends no more of the pixel budget than contrast requires.
*Evidence:* [casebook/2026-07-29-local-shopping-watch-tray.md](../casebook/2026-07-29-local-shopping-watch-tray.md)
passed with a 40-unit warm-paper edge; the darker harbor-navy lighthouse in
[casebook/2026-07-28-quota-lighthouse.md](../casebook/2026-07-28-quota-lighthouse.md)
needed 56 units to restore a deliberate boundary. Folded into
`DESIGN_PLAYBOOK.md` §5.

## L56 — Bake off a device-free control, or you will credit the wrong thing
When a concept's distinctiveness depends on a signature device, put the **same
object without that device** into the bake-off as a control. Judge the two side
by side and name what each one is. If the control reads as a generic noun and
the device version reads as the intended one, the device is carrying the
identity; if both read the same, the device is decoration and the pixel budget
it costs is better spent elsewhere.
*Why:* a bake-off between three different objects tells you which object wins.
It cannot tell you *why* it won, so the designer credits whichever feature they
are fondest of — usually the object, because the object is the idea they had
first. A control turns "this looks better" into a stated cause, which is what
the casebook needs to be worth reading later.
*Evidence:* [casebook/2026-08-29-night-market-storefront-favicon.md](../casebook/2026-08-29-night-market-storefront-favicon.md)
— a split cloth whose cut forked into the brand initial was tested against the
identical cloth with a plain vertical slit. The control read as a generic arch
or doorway, which is what promoted the fork from a pleasing detail to the reason
the mark works. Without it the case would have recorded "the curtain won".
[A later traveling-market favicon](../casebook/2026-08-31-traveling-market-lantern-snail-favicon.md)
independently corroborated the rule: a plain-shell snail stayed generic, while
two broad caps and curved ribs made the same silhouette read as a lantern-shell
hybrid at 16 px.
Two independent reviews (`codex:default`, `agy:default`) agreed this rule was not
implied by L21 or L23 and recommended promoting it.


*Extensions (2026-10-18):*
- **Put the inherited mark in as a control too.** Retiring an existing mark by
  assumption skips the one comparison that can prove the new one better.
  [A colour-system favicon](../casebook/2026-10-18-color-system-specimen-jar.md)
  bake-off included the old three-stroke mark; the silhouette strip showed a
  bar chart at once.
- **A control proves the device, not the feeling.** [A night shop's
  favicon](../casebook/2026-08-31-romantic-night-dew-shop-favicon.md) passed every
  formal distinctiveness control with a concept that told the wrong emotional
  story. State the intended feeling in the brief and reject a mechanically
  strong concept that owns the wrong one.

## L57 — In a family, siblings must differ in what their shared carrier does not explain
When marks share a carrier — a plate behind a suite of app icons, a head
behind a set of faces — judge whether two members are the same mark on their
**residual from the carrier**, not on how alike they are overall, and never
let a single small feature carry the whole difference. Change at least two
features, or the silhouette.
*Why:* the carrier is most of the ink, so overall similarity says nothing:
two genuinely different faces on one head are 0.02 apart at 16px. What a
reader uses to tell siblings apart is only the part that is not shared, and a
feature that is the *only* difference — one closed eye — is two pixels at chat
size.
*Evidence:* [casebook/2026-10-05-iconflow-emote-family.md](../casebook/2026-10-05-iconflow-emote-family.md)
— the first-draft wink was the smile with one eye closed; on the residual from
the faces' shared card it sat at 0.31 against every other pair at 0.50 or
more, and the 22px sheet showed the same thing. Redrawn with a squeezed eye
*and* an open grin, it cleared the floor.
*Mechanized:* `iconflow family` computes the carrier from the members' own
fields and gates residual twins (`docs/FAMILY.md`). Its floor is provisional
until a second family is recorded.

## L58 — A mark built from parts is one silhouette with one outline
When a mark is assembled from several parts — fingers on a palm, petals on a
stem, panels on a frame — outline the **union** once and draw the joins
inside as creases. Do not give every part its own rim.
*Why:* each rim is a band of ink, and at small sizes ink is what survives.
A hand of six separately outlined parts arrives at 22 px as six outlines: a
dark scribble with half the mass of a sibling drawn as one shape, however
good each part looked at 512.
*Evidence:* [casebook/2026-10-05-iconflow-emote-family.md](../casebook/2026-10-05-iconflow-emote-family.md)
— measured at 28 px, the separately rimmed hands carried 0.34 of the canvas
against the faces' 0.65, and 0.51 of their drawn pixels were ink against the
faces' 0.34; four broke into three or four pieces. The owner flagged them by
eye first. Redrawn as one silhouette per hand: mass 0.50, ink 0.37, no thin
parts.
*Technique:* draw every part once as solid ink with a stroke twice the rim,
then again in its fill with no stroke; only the outer rim survives
(`docs/EMOTES.md`).
*Mechanized:* `tests/test_family.py` holds every emote hand to the union
construction.

## L59 — The noun lives in its proportions and its defining profile
Before a concept enters the bake-off, check the object's **real aspect ratio
against 1:1** and name the one profile feature that makes it that object. An
object compressed far from its natural proportions changes noun; one drawn
with its generic outline instead of its defining feature becomes the generic
neighbour.
*Why:* at 16px the outline is all that survives, and the outline is mostly
proportion. Styling cannot restore a noun the proportions gave away.
*Evidence:* [a pattern-card mark](../casebook/2026-08-22-shot-coherence-pattern-card.md)
— a weaving shuttle is about 5:1; every compression to fit a square renamed it
(cap, hexagonal link, outlet, arrow, bucket, bowtie, smile, price tag).
[A seafaring game](../casebook/2026-10-05-waywake-wake-sail.md) — a symmetric trapezoid
hull with a curved top read as a bowl at 256px; a straight sheer rising to a
raked, pointed bow restored the boat with no added detail.
[A brick game](../casebook/2026-10-03-brick-rider-game-icon.md) — a narrow top bump read
as a funnel (L44's chimney); flattening it to about 2.4:1 restored the toy stud.
Folded into `CONCEPTING.md` §4.

## L60 — Fuse the second element into a part of the noun; attaching it names a tool
When the identity needs a second element — a trail, a character, a motion —
make it **one part of the object that already exists** instead of attaching it
beside or behind. An attached element turns the pair into a tool, a scene or
a diagram; a fused one is still the noun.
*Why:* two masses read as their most familiar combination before they read as
your story (L1, L31), and the most familiar combination of a thing plus a
trailing band is a brush, a rocket, a broom or a comet.
*Evidence:* [a seafaring game](../casebook/2026-10-05-waywake-wake-sail.md) — every
vessel-plus-wake layout named a tool; the sail that streams off the tile edge
*as* the wake was the first to name a boat.
[A brick game](../casebook/2026-10-03-brick-rider-game-icon.md) — a core character on
or above a brick read as an avatar bust or an org chart; the core as the brick's
second, oversized stud read as one object at 16px.
Folded into `DESIGN_PLAYBOOK.md` §6.

## L61 — A round body is a face until proven otherwise
A disc with one notch, or a small round head with two dots, is read as an emoji
or an avatar before anything else. Run the neighbourhood (`iconflow
neighbours`) on every round-bodied finalist, keep facial dots at least **128
units apart** (at 64–90 units two eyes fuse into a minus or no-entry sign),
and prefer an **enclosed, off-axis counter** to an edge-open chip.
*Why:* faces are the most practised gestalt there is; a round silhouette with
any symmetric feature is matched to one first.
*Evidence:* [a brick game](../casebook/2026-10-03-brick-rider-game-icon.md) — a round
head centred on a block was the user/avatar bust, and 80-unit eyes became a
minus sign at 16px. [A candidate-shell favicon](../casebook/2026-10-18-mesh-field-notes-candidate-shell.md)
— an edge-open chip in an egg sat inside the collision radius of several emoji
faces; an enclosed off-axis hole kept the idea collision-free.
Folded into `CONCEPTING.md` §4. Measured by `iconflow budget` (separating gaps).

## L62 — Snap load-bearing edges to the 64-unit grid after you pick the winner
Once a finalist wins, move every edge that carries the idea — lids, cell walls,
label edges, a colour split — onto multiples of **64 units**, the 16px pixel
grid on a 1024 viewBox. The same geometry 32 units off the grid draws its edges
as two-tone smears in the real 16px and 32px frames.
*Why:* an edge between two pixels is rendered as both, half-strength; on the
grid it is one crisp pixel. That half-pixel is the difference between a legible
and a "blurry" first review.
*Evidence:* [a colour-system specimen jar](../casebook/2026-10-18-color-system-specimen-jar.md)
— a lid at 96–256 smeared in the ICO frame; snapped to 128–256 it was crisp and
lifted legibility and scalability to 5. [A keyhole grid mark](../casebook/2026-10-18-keyhole-grid-mark.md)
— 72-unit bars and 148-unit cells smeared at 32px; 64-unit bars and 160-unit
cells on 64-unit multiples were crisp.
Folded into `DESIGN_PLAYBOOK.md` §2.

## L63 — Audit the adaptive crop on the real background, and give the crop its own composition
A maskable or adaptive icon is the mark composed on the **configured
background**, and its audit means nothing on any other one. A full-bleed square
mark passes on white and fails on its own ink background, or the other way
round. When it fails, do not round the mark's corners or shrink its cells to
please a circle: lower `[build] maskable_scale` or link a `maskable_svg` — the
crop gets its own composition, the brand mark keeps its geometry.
*Why:* the crop is a platform transform, and a transform must not dictate the
mark (L18). A square's corner sits at 1.41× its half-width, so a full-bleed
square needs room the default 0.8 composition does not give.
*Evidence:* [a keyhole grid mark](../casebook/2026-10-18-keyhole-grid-mark.md) — `check
--config` passed the grid on white while `ship` failed it at 12% on the ink
background; the owner's original full-bleed draft then failed at 0.8 and passed
at `maskable_scale = 0.7` unchanged, where the shipped mark had rounded its
outer corners to 140 units to fit.
*Mechanized:* `iconflow/audit.py` gives `check`, `review` and `ship` one audit
on the configured background (`tests/test_audit.py`); `maskable_scale` and
`maskable_svg` reshape the PWA and Android crops together (`docs/OUTPUT_TARGETS.md`).

## L64 — Grow a family against its tightest pair, and probe its hardest members first
Before drawing a whole set, draw the **hardest few** — the most confusable pair,
the member with the colour detail, the one that is not like the others — and
let them decide the grammar. While the set grows, re-run `iconflow family`
after each addition: the nearest pair moves closer as members are added, so
budget every new member against the twin floor and redraw the closest pair
before adding the next.
*Why:* a grammar that works on the easy members fails on the hard ones, and a
family's weakest pair is a property of the whole set, not of the newest member.
*Evidence:* [the IconFlow emote family](../casebook/2026-10-05-iconflow-emote-family.md)
— two directions were probed on the hardest four members (joy, sob, heart
eyes, thumbs up) and the probe chose the card over a round sticker head; the
nearest pair then fell from 0.50 at 24 members to 0.39 at 55.
Folded into `FAMILY.md`.

## L67 — A mark that only survives is not finished
Give the object something to do, and make the second idea out of a part the
object already has. Do this before any pixel budget.
*Why:* every gate in the toolkit asks whether a mark survives, so the easiest
way through them is a tidy dark object with one accent. It recurred across the first gallery.
*Evidence:* twelve gallery subjects from August 2026 redrawn with the same nouns
([before and after](STORY_MARKS.md)). The owner had called the originals dated;
both generations pass the automated check. The owner accepted all twelve redraws on 2026-12-31.
Folded into `STORY_MARKS.md`, `CONCEPTING.md` and `REVIEW_CHECKLIST.md`.

## L68 — Near-black is not a safe body colour
Do not build a transparent mark from ink with a small accent. On a dark tab the
body goes and the accent is left floating. Give the largest mass a mid-tone.
*Evidence:* the same twelve pairs at 16px on white and `#202124`: the ink-bodied
originals (moka pot, umbrella, watering can, scissors) keep only their coral part.

## L69 — Give the moving part room to change the outline
Cover the interior. Can you still see which part moved? A swinging leaf seen
edge-on disappears into its frame. Turn it towards the viewer until the gap
opens. Keep small discoveries inside the shape once that motion is legible.

*Evidence:* the [open door](../casebook/2026-12-31-open-door-landscape.md)
lost its tombstone profile when the leaf swung out. The [bell](../casebook/2026-08-12-gathering-hand-bell.md)
swings its ladle past the rim. The [jar](../casebook/2026-08-12-honeycomb-jar.md)
gives its raised lid the space a diving bee had occupied.

## L70 — Check the brief without the author's name
Hide the signature and repeat the product job. If the theme disappears,
start again from the action. Keep a persona when people come for that
character (L10).

*Evidence:* [Somebody under the key](../casebook/2027-01-01-somebody-under-the-key.md)
lost the snow and gained a response to a keypress. The
[planning site](../casebook/2026-06-19-tgs-planning-site.md) likewise got
its folded map from the task of finding a route.

## L71 — A contrast needs to survive without its colour
When a mark is two things side by side, make them differ three ways: in
lightness, in the hand that drew them, and in one shape. Then look at the pair
in grey and in one colour. Two strong hues of the same lightness merge.
*Evidence:* IconFlow's own mark passed every gate in
[orange and violet](../casebook/2027-01-02-iconflow-half-cat.md) and lost its
split in grey. The owner asked whether the colours were the best choice;
[crayon and pixels](../casebook/2027-01-02-iconflow-half-cat-crayon.md) replaced it.

## L72 — Draw a hairline contour as two filled shapes
A stroke thinner than one output pixel is spread over two and turns grey. Fill
the outer contour with ink, then lay a slightly smaller body on top. Both edges
can sit on the grid, and the colour behind never shows outside the line.
*Evidence:* the crayon Half Cat had a grey row above its head at 16px until its
outline stopped being a stroke.

## L73 — A tray face is ink, and only the template opens it
Eyes cut out of a coloured tray icon take the colour of the bar: dark on a dark
bar, white on a light one. Draw them in ink and use `tray_template_mode =
"knockout"`, which keeps the silhouette and opens the ink.
*Evidence:* an outside reviewer refused the crayon Half Cat for white eyes on a
light bar. *Mechanized:* `assemble.to_template`, `tests/test_build.py`.

## L74 — A moving mark rests on the still one
Start and end the loop on the exact mark, and let the motion explain something
the still mark already shows. Draw it once as an SVG and film that file for the
other formats, so a correction reaches all of them. With reduced motion it is
simply the mark.
*Evidence:* the [Half Cat](../casebook/2027-01-02-iconflow-half-cat-crayon.md) loop
ends when the last pixel lands and the cat winks. A test compares its resting
frame with the master, pixel by pixel.

## L75 — Give a larger size something only it can hold
More pixels make edges sharper and nothing else. Ask what the extra room is for.
Keep the far view the same: the addition should disappear into the mark's own
colours until someone comes close.
*Evidence:* at 4096px one pixel of Half Cat is wide enough for a whole 16px icon,
so each holds one in the cell's own colour. From across the room it is the mark.
