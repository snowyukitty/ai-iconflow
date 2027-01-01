# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Small-size-first metadata for IconFlow's technique scaffolds.

Each preset demonstrates a technique on a different subject. The SVG names
the job, the cue that has to survive at 16 px and a part to swap. A product
mark still needs its own concept and a new review.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True, slots=True)
class StyleSpec:
    """One structurally distinct preset family exposed by ``iconflow new``."""

    slug: str
    name: str
    technique: str
    best_for: str
    small_size_rule: str
    tray_strategy: str
    structural_model: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


STYLE_CATALOG = (
    StyleSpec(
        "flat-geometric",
        "Flat geometric",
        "Balance two discs on a seesaw. Match the coloured slice to the disc in flight.",
        "utilities, dashboards, and precise product tools",
        "Leave air between the smaller disc and the plank.",
        "Draw a mark-only tray version with the triangle, plank and flying disc.",
        "primitive-fill",
    ),
    StyleSpec(
        "gradient-glow",
        "Gradient glow",
        "Light the balloon from its burner. Confine the glow to the fabric.",
        "creative, premium, and modern software",
        "Separate the basket from the canopy even when the flare disappears.",
        "Draw a mark-only tray version with a solid canopy, two cables and a basket.",
        "masked-luminous-core",
    ),
    StyleSpec(
        "line-mark",
        "Line mark",
        "Bend a single stroke into a hanger. Break its rhythm with a stray sock.",
        "editorial sites, developer tools, and minimal systems",
        "Leave the hook open and check the wire against both backgrounds.",
        "Keep the hook and let the sock interrupt the lower bar.",
        "uniform-contour",
    ),
    StyleSpec(
        "mascot",
        "Soft mascot",
        "Stuff a hamster cheek until it shuts one eye. Round the joints of the outline.",
        "consumer products with an identity-owned character",
        "Enlarge the eyes and keep the cheek lopsided. Save the wink for larger sizes.",
        "Use the ears and bulging cheek with two eye holes.",
        "character-silhouette",
    ),
    StyleSpec(
        "duotone-cut",
        "Duotone cut",
        "Bite through the coating of an ice pop. Show the inner colour along the bite.",
        "design tools, modern SaaS, and data products",
        "Cut into the outer edge and let the drip fall straight down.",
        "Cut the bite into the main outline. Keep the handle clear.",
        "split-plane-fill",
    ),
    StyleSpec(
        "stencil-cut",
        "Stencil cut",
        "Cut a spare key out of the original. Use the same pattern at two sizes.",
        "security, industrial, and print-led identities",
        "Leave a solid band around the cutout and a deep step behind the tooth.",
        "Use the same stencil in both polarities. Inspect the hole at tray size.",
        "negative-space-plate",
    ),
    StyleSpec(
        "pixel-grid",
        "Pixel grid",
        "Build two cherries and the claw that caught them from whole pixels.",
        "games, terminal tools, and deliberately retro products",
        "Draw on the final pixel grid. Stagger the fruit and keep the stems joined.",
        "Use stepped edges with one clear cut between the two fruits.",
        "integer-pixel-blocks",
    ),
    StyleSpec(
        "isometric",
        "Isometric",
        "Slice a cake on a slant. Carry the cream seam across its cut face.",
        "storage, 3D, infrastructure, and spatial products",
        "Keep the bright stripe between the layers and separate the berry from the crust.",
        "Show the wedge from the side with one cream seam cut out.",
        "multi-face-projection",
    ),
    StyleSpec(
        "cut-paper",
        "Cut paper",
        "Lift a butterfly out of an open book with offset layers of coloured paper.",
        "publishing, craft, education, and friendly productivity",
        "Keep the centre fold open. Merge paper edges that fuse at small sizes.",
        "Join the wings to the centre fold and cut a notch into the spine.",
        "offset-paper-layers",
    ),
    StyleSpec(
        "enamel-pin",
        "Enamel pin",
        "Raise a crab over a brass rim. Separate enamel fills with a metal edge.",
        "community, events, playful utilities, and collectible identities",
        "Cut the claws deep enough to read after the glint disappears.",
        "Keep the forks of the claws and cut a slot along the rim.",
        "outlined-inlay",
    ),
    StyleSpec(
        "blueprint",
        "Blueprint",
        "Measure a model plane from tip to tip. Show the ribs inside one wing.",
        "engineering, architecture, CAD, and system tools",
        "Separate the tail from the wings. Drop the dimension lines at small sizes.",
        "Make a mark-only aircraft silhouette. Cut one long slot in the exposed wing.",
        "technical-construction",
    ),
    StyleSpec(
        "stained-glass",
        "Stained glass",
        "Light a reading lamp through panes of coloured glass. Set the pull swinging.",
        "creative, cultural, music, and expressive products",
        "Keep the glass bright to the edge. Separate the pull from the stem.",
        "Keep the stand, shade and pull. Punch a single pane out of the shade.",
        "faceted-leading",
    ),
    StyleSpec(
        "risograph",
        "Risograph",
        "Print a ridge over a peak. Let the two inks mix to cast a shadow.",
        "indie publishing, events, music, and experimental tools",
        "Keep the two summits uneven and the overlap wide enough to read on charcoal.",
        "Combine the peaks and cut along the boundary of the shadow.",
        "offset-ink-plates",
    ),
    StyleSpec(
        "clay",
        "Clay",
        "Rest a book on an easy chair. Compress one arm under its weight.",
        "friendly consumer software, learning, and creative tools",
        "Keep the seat low between two round arms. Leave air under the chair.",
        "Cut out the seat and leave one arm lower than the other.",
        "rounded-explicit-volume",
    ),
    StyleSpec(
        "cel-shaded",
        "Cel shaded",
        "Tip a roller skate onto its brake. Cut one sharp shadow across the boot.",
        "games, animation, fandom, and energetic consumer products",
        "Separate the wheels so the tilt survives in silhouette.",
        "Trace the skate and keep the gap between the wheels open.",
        "inked-hard-shadow",
    ),
    StyleSpec(
        "chrome",
        "Chrome",
        "Bend the horizon over a helmet. Clip a desert skyline to the visor.",
        "music, games, creator tools, and high-energy premium products",
        "Keep a bright strip of sky above the dark ridge.",
        "Cut the visor into the shell. Omit the reflections.",
        "banded-specular-volume",
    ),
    StyleSpec(
        "ink-brush",
        "Ink brush",
        "Touch a kingfisher to its reflection with the tip of a tapered stroke.",
        "editorial, culture, craft, wellness, and expressive creator products",
        "Hold the eye open and the bill sharp. Add dry brush cuts only at larger sizes.",
        "Use the bird alone with a cut for the eye.",
        "tapered-calligraphic-mass",
    ),
    StyleSpec(
        "woodcut",
        "Woodcut",
        "Bend a fir in the wind. Follow its lean with a gouge through the field.",
        "animals, folklore, craft, culture, and story-led products",
        "Keep two broad furrows as the fine cuts fade.",
        "Join the tree to the slope and cut out the two widest furrows.",
        "carved-relief-mass",
    ),
    StyleSpec(
        "glass-stack",
        "Glass stack",
        "Clink two tilted glasses. Keep the drinks level behind translucent rims.",
        "collaboration, spatial, media, and modern cross-platform products",
        "Keep both stems and feet separate beneath the overlap.",
        "Use the rims and stems. Cut out the bowls.",
        "crisp-alpha-overlap",
    ),
    StyleSpec(
        "woven",
        "Woven",
        "Fold two ribbons into a heart. Pass each strip over and under in turn.",
        "relationships, networks, exchange, communities, and connected systems",
        "Keep the bands two pixels wide with a visible shadow at each crossing.",
        "Replace the crossing shadows with gaps and check the tails remain distinct.",
        "interlaced-band-topology",
    ),
)

PRESETS = tuple(style.slug for style in STYLE_CATALOG)


def _validate_catalog() -> None:
    slugs = [style.slug for style in STYLE_CATALOG]
    models = [style.structural_model for style in STYLE_CATALOG]
    if len(slugs) < 10:
        raise RuntimeError("IconFlow must expose at least ten technique families")
    if len(slugs) != len(set(slugs)):
        raise RuntimeError("IconFlow style slugs must be unique")
    if len(models) != len(set(models)):
        raise RuntimeError("IconFlow style families must be structurally distinct")


_validate_catalog()
