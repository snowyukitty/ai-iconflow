---
slug: iconflow-half-cat
date: 2027-01-02
project: IconFlow product identity
targets: web,tauri,electron,tray
essence: proof
style_family: flat-geometric
signature_device: one cat in two halves; the left is smooth, the right is its own 16px icon drawn cell for cell
device_family: dual-reading
device_detail: cat face split down the middle in two colours; smooth curves on one side, sixteen-cell stairs on the other, one grin and one tongue across the seam
concept_lens: story
cliche_avoided: generic flow arrow, AI sparkles, stack of export sizes
status: reviewed
scores_first: legibility=4 distinctiveness=3 balance=3 color=3 scalability=4 craft=3
scores_final: legibility=5 distinctiveness=4 balance=4 color=4 scalability=5 craft=4
iterations: 9
---

## Summary
IconFlow promises that an icon is still itself at 16 pixels. Half Cat is that
sentence as a face: the left half is a smooth drawing, the right half is its own
16px icon, one cell for each pixel. The pixel half is the same drawing at every
size. Up to 48px the smooth side borrows it, so the two halves match.

The idea came from a question. The owner looked at a finished flamingo and asked
about a cat that was only a distractor in a blind test. Its charm was a face that
looks at you and a joke that takes one sentence.

Two fresh sessions of a model from another company read shuffled, unlabelled
native 16px rows on light and dark. The first orange drawing was "a front-facing
orange cat face" (0.90). The two-colour drawing was "a cat face split vertically
into two colors" (0.92), and both times it was the one the reader would draw from
memory. They stand in for a test with people and are not one.

This flat orange and violet version was replaced the same day, before it was
published, by [crayon and pixels](2027-01-02-iconflow-half-cat-crayon.md).

## What failed first
- **All orange.** The joke was there from the start, but at 16px it was simply an
  orange cat, among many. Two colours carried the split down to 16px. Real cats
  with a face in two halves made it believable.
- **Computed pixels.** Sampling the mirrored smooth half gave a true pixel half
  with an ear like a chimney. The order had to turn round: set the 16px face by
  hand, then draw the smooth half to meet it at the seam.
- **Mixed pixel sizes.** An early mouth used smaller squares where the grid was
  too coarse. It looked broken, and it was no longer true.
- **More event.** A loose ear pixel, a raised paw and a paw in front each cost
  the face its size. The face was the event.
- **Three other cats**, one pushing a pixel off a desk, one poured into a square
  and one with a tail for the letter i, are in the archive.
- **The launcher copy was refused as another mark.** The check split a picture by
  light and dark, and two mid tones have no such split. It now also compares
  colour by colour, and an
  outside reviewer showed that the first version let a face without eyes pass. It
  now allows only the soft edge of another scale.

- **A hairline down the nose.** The halves met exactly on one line, so at odd
  scales the ground showed through. The smooth half now runs under the pixels and
  three patches cross the seam. The first repair also ran into the tray icon's
  open mouth, which only the target sheet showed.

An outside reviewer first refused the launcher check, then approved the finished
pictures and code with eight smaller notes. Its strongest case for the old pika:
a better silhouette in one colour, and no change of drawing between 48 and 64px.

## Known cost
In one colour it is a cat's head like many others: the split needs its two
colours. Orange is only 2.4:1 on a yellow page, so the homepage draws the cat
with an outline. A cat face is a common subject, and a quick web search for a
half-pixel cat mark is not a clearance search.

## Lessons
<!-- One reusable rule per bullet. `- [ ]` = not yet distilled into the docs;
     flip to `- [x]` after promoting it (see docs/EVOLUTION.md). -->
- [ ] When a mark contains its own small version, set the small one by hand first and draw the large one to meet it.
- [ ] A pixel drawing inside a mark uses one cell size. A finer square for a hard detail turns it into decoration.
- [x] If the idea is a contrast between two halves, check that the contrast is still there at 16px. Shape alone may vanish; a second colour may carry it.
- [ ] Shapes that meet on one line need an overlap, or a hairline shows at odd scales. Check every linked source after adding it.
- [ ] Ask the owner which distractor they looked at. A test sheet can find a better idea than the finalists on it.
