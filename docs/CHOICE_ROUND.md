<!-- SPDX-License-Identifier: CC-BY-SA-4.0
     SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
     Reusing this prose requires attribution and the same license.
     Applying the methods it describes requires nothing: icons you design
     with IconFlow are entirely yours. See LICENSES.md section 1. -->
# The choice round — original, 1, 2, 3, and the owner picks

Every other check in IconFlow asks whether a mark **survives**. None of them
asks whether anybody would miss it. When the maker scores their own work and
ships at four, the cheapest way through is a tidy shape that nobody loves, and
the casebook shows it: the final averages of all six axes sit just above the
floor. The person whose opinion settles the matter was never asked, and never
recorded.

A choice round asks them. It shows the icon a project has now beside two to
five new ones, at the sizes people really see, and keeps the answer.

Use it when an existing icon is being replaced, when several projects are
redrawn together, or whenever the owner is there to answer. Without an owner,
the normal review is still the gate.

## 1. Read the project's own world first

Before a word of the brief, look at what the project already has: its
characters, its pictures, its jokes, how it talks. An app whose introduction
has a light-shy moth should not be offered three rectangles. Then write three
lines:

- **The moment.** What the user feels: *the next screen is so bright I have to
  squint.*
- **What happens in the picture.** Who does what: *a moth whose two pupils do
  not match.*
- **What stays when small.** The one thing 16px may not lose, and what it may.

And name the ready-made answer you are not going to draw.

## 2. Three ideas means three verbs

Make about nine thumbnails, 40px each, on light and dark, before any master.
Some of the best relations between shapes only show up when the shapes are
next to each other, so a list of concepts in words is not enough. Choose three
in which **something different happens**: *squint*, *go to bed*, *be the
screens*. The same character in three outfits, or one object from three
angles, is one idea.

Each gets two looks:

- **First look**: what anyone would say it is, in one short sentence.
- **Second look**: what they find a moment later, in the same drawing. The
  dog's three tiles still line up. The worm is a misprint.

If the second look needs explaining, it is not in the drawing yet.

## 3. Draw for the size people love, then for the size they see

Draw the large picture first, with its face, its material and its light. Then
make the 16px rung as its own drawing decision (`DETAIL_LADDER.md`): move,
enlarge or merge parts. The 16px rules are rules for that rung. They are not a
reason to leave the face out of the large one.

## 4. Build the page

```toml
schema = 1
id = "round-1"
title = { en = "Which face should each of these have?", zh = "這幾個，該長什麼樣子？" }

[[project]]
id = "lumendeck"
title = "LumenDeck"
purpose = "Several monitors, one brightness, day and night."
original = "lumendeck/original.svg"     # SVG or a bitmap; leave out for a new project

[[project.idea]]
id = "a"
svg = "lumendeck/a.svg"
verb = "squint"
name = "Two screens, two eyes"
first = "A furry creature whose eyes do not match."
second = "Each eye reflects a screen; the glaring one has shrunk its pupil to a dot."
keep = "One dark eye, one bright eye."
favourite = true                        # the maker's own; at most one, shown after the pick
by = "Ada"                              # optional: who drew it, shown after the pick
```

Every text is a string, or a table with `en` and `zh`. Paths are relative to
the file.

```bash
iconflow choose build round.toml --out work/round-1
```

The command stops being quiet (exit 1, the page is still written) when the
ideas are not really different:

| Code | Meaning |
|---|---|
| `choice-same-verb` | two ideas of one project name the same verb |
| `choice-twins` | two ideas are one shape at 16px, by the measure `neighbours` uses |
| `choice-unstated` | an idea has no first look, second look or part to keep |

It does not say which idea is good. No number here does.

The page is one self-contained file. Every option gets the same picture size,
the same browser tab, taskbar and home screen, each drawn from its own rung.
**The stories and your favourite stay shut until that project has been
picked**, so the first answer belongs to the eye. The owner can change their
mind afterwards, take none, keep the original, or say what to borrow from
another. Do not tell them your favourite in the message that carries the page.
Mix the order, too: a favourite that is always first is a hint.

Under every option there are two more buttons: a heart, and a crossed heart for
"not for me". They are separate from the pick and do not open the stories. Use
them for the drawings that almost won: a loved drawing without a project is
material for the next one, and a kind of picture that is passed over every time
is a direction to leave.

## 5. Record the answer, and read it next time

```bash
iconflow choose record round.toml picks.json --ledger owner/choices.jsonl
iconflow choose stats --ledger owner/choices.jsonl
```

`record` checks that the picks answer these exact drawings and appends one line
per project: what was shown, the first pick, the final pick, whether it was
made before the stories were open, and the owner's words. It never rewrites a
line. Hearts are kept as `loved` and `passed`; a project with hearts and no pick
is recorded as still open. The ledger is somebody's taste, so there is no default place for it, and
it does not belong in a public repository unless that person says so.

Read `stats` before the next brief. Look at what won over what, and at the
notes. A handful of choices is one person's taste, not a rate to optimise.
Keeping the original is a good outcome: it cost a page instead of an identity.

**Ask what it resembles.** Give somebody who has not read the stories an
untitled, numbered sheet, and ask one more question: "Which existing logo,
mascot or character does any number remind you of?" The maker cannot see this
about their own drawing. In one round two readers, asked separately, named the
same two famous characters; both drawings were changed before the owner saw
them, and so could not fall in love with a mark that belongs to someone else.

**A second round.** When the owner takes an idea and asks for a better one, the
thing to beat is their pick, not the old icon. Give that drawing as `original`
and name it: `baseline = { en = "Your last pick", zh = "你上次選的" }`. The picks
file still says `original`, which then means "I keep what I chose". Read what
they passed over before drawing: a kind of picture they skipped every time is a
stronger hint than any single note.

## 6. Then finish it

A choice says which idea, not that the drawing is done. The picked mark goes on
through `check`, `review` and `ship` as usual (`REVIEW_CHECKLIST.md`), with the
owner's note applied first. Nothing that was not picked is shipped.
