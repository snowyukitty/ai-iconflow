---
slug: iconflow-sixteen
date: 2027-01-02
project: IconFlow product identity
targets: web,tauri,electron,tray
essence: proof
style_family: flat-geometric
signature_device: a flamingo stands on one small block and bends to look at it; the block holds its own 16px icon
device_family: character-silhouette
device_detail: arched neck with an open void, head lowered beside a solid block, the block holding the 16px glyph one cell per pixel inside a one-cell frame
concept_lens: story
cliche_avoided: generic flow arrow, AI sparkles, stack of export sizes
status: reviewed
scores_first: legibility=3 distinctiveness=4 balance=3 color=3 scalability=3 craft=3
scores_final: legibility=4 distinctiveness=4 balance=4 color=4 scalability=4 craft=4
iterations: 20
---

## Summary
IconFlow's own mark had to do what the product promises: stay itself at 16
pixels. A flamingo stands on one small block and bends down to look at it. Up to
48px that is all there is. Above 48px it gains an eye, a wing and a foot, and the
block shows what it is looking at: the flamingo's own 16px icon, one cell for
each pixel.

Judged by the designer, so the six scores are a technical gate. It was finished
and approved by an outside reviewer, and never published: shown the sheets, the
owner asked about a cat instead. See
[Half Cat](2027-01-02-iconflow-half-cat.md). The final drawing, read blind after
its last colour change, scored 0.45 and 0.55, well under the 0.7 to 0.9 below.

Blind evidence came from fresh sessions of a model from another company, shown
only unlabelled native 16px files in shuffled order on a light and a dark row.
It stands in for a test with people and is not one. Three readers of sets that
included the flamingo named it (confidence 0.7 to 0.9). In the last set of
thirteen it was ranked first for finding in a row of tabs, but not among the
three easiest to redraw from memory. In five reads nobody could name the
pika it would replace.

## What failed first
- **A mountain goat on one pixel** was the favourite for ten passes. Large, its
  sixteen horn rings and one coral pixel were the best drawing of the sitting.
  Blind at 16px it was "a dark horned head", then "a pendant". Two rounds of
  fixes did not move that, so the idea was dropped, not the details.
- **A stick of flower candy**, the same picture at both ends, was the exact
  metaphor for the product. No blind reader could say what it was.
- **The pika with a larger bouquet** read as a hamster or a bear.
- **An elephant tossing the square missing from between its legs** was the
  fastest to read of all. It was set aside because the developer world already
  has several elephants, and because nobody noticed where the square came from.
- **The flamingo itself** first had a dark leg and a dark bill; both vanished on
  a dark tab. Its bill also met the head edge to edge, which left a hairline
  that only the silhouette strip showed.
- **The first finished version did not pass its independent review.** The bill
  had a cream base that vanished on white and on the yellow launcher, which bit
  a piece out of the face at large sizes only. Pale cells of the inner icon sat
  on the rim of the block and cut its edge; a one-cell blue frame turned "a bad
  paste" into a small picture. Body on launcher yellow was 2.7:1. And the
  homepage showed the flamingo in the header while the pika ran the camera. The
  same outside reviewer, a different product from both authors, approved the
  repaired drawing with advisories only.

## Known cost
The joke needs the large drawing: at 16px the block is only a blue square, by
design. Flamingos are a common subject. The blind readings were made before the
bill colour and the frame changed, and no person was tested.

## Lessons
<!-- One reusable rule per bullet. `- [ ]` = not yet distilled into the docs;
     flip to `- [x]` after promoting it (see docs/EVOLUTION.md). -->
- [ ] A mark can hold its own 16px icon: 16 cells of 16 units are whole pixels at 64px. Give the cells a one-cell frame so no pale cell touches the rim, and bind them to a real render with a test.
- [ ] Test an accent colour on a dark tab by its own contrast. An indigo bill at 1.4:1 vanished although the body passed; a violet at 2.3:1 came back.
- [ ] Before replacing a product mark, separate the character from the mark. Pages may use the same file for the logo, an actor and a teaching example.
- [ ] Detail added above the small size must stay inside the small outline. Check every added colour, not only the body, against every ground the mark ships on.
- [ ] When a site has characters, let the new mark do its own gesture with a prop that is already there. Here the camera took the place of the block.
