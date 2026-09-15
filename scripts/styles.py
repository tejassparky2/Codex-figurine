#!/usr/bin/env python3
"""The three figurine looks a client can choose from.

    python scripts/styles.py            # print them

Each style is a recipe for the Stage-2 render, not a post-process. The look has
to be baked into the ART, because everything downstream can only redistribute
colour that already exists in the model (EXP-029): a feature that is not large
and flat in the render does not survive Tripo's texture bake, and no palette
recovers it.

Three fields per style:

  base        which prompt key in generate_render.py to start from
  proportion  the second pass. "proportion_fix" enlarges the head to ~40% of
              frame -- correct for a stylised figurine, WRONG for a realistic
              one, where the whole point is true proportions
  extra       appended to the prompt

PIXAR and FUNKY carry the big-eye instruction; REALISTIC deliberately does not,
and says so explicitly, because a prompt that omits an instruction is not the
same as one that forbids it -- the base pixar prompt drifts toward large eyes
on its own unless told otherwise.

The hair note is in every style: tips that fade lighter cannot be reproduced in
filament and print as stray skin-coloured strands (EXP-030).
"""
from __future__ import annotations

# House rules. These go into EVERY look, because each one is a filament
# constraint rather than a matter of taste:
#
#   hair     a gradient cannot be printed. Ombre tips land in the skin slot and
#            print as stray skin-coloured strands through the hair (EXP-030).
#   clothing shaded fabric drags every fold toward the dark end, which is what
#            put facial shadow in the hair slot on a bust (EXP-043). Flat
#            colour quantises cleanly; a gradient never does.
#   eyes     an eye that is merely shaded disappears at a handful of filaments.
#            It has to be a graphic shape: white, iris, lash line.
#   brows    the same black as the hair, so they cannot half-land in the skin
#            slot and break up.
#   iris     BLACK, never brown. A brown iris sits a few shades from skin and
#            quantises into the skin slot, so the eye loses its centre.
#   jewels   one flat gold, the SAME gold as the border, so the two share a
#            filament instead of spending two -- and that gold must contrast
#            with SKIN. Gold and skin sit in the same corner of Lab and are
#            separable only by chroma. Measured on a bust that failed: 80.3% of
#            every warm pixel fell inside one 10-wide chroma band, so the
#            necklace, earrings and whole saree border printed in skin colour.
#            No palette can undo that; only the render can (EXP-051).
#   border   a plain line, no motifs. A woven pattern is finer than the nozzle
#            and prints as noise, so it must not be in the art at all.
#   finish   a photographed painted PRINT, not a digital render. Baked shading
#            is what drags a shaded region into the wrong filament (EXP-046),
#            so the art should carry as little of it as it can.
_HAIR = (
    " HAIR: FULL BLACK and completely solid -- one flat black, no ombre, no "
    "lighter tips, no brown or grey strands, no highlights. A gradient cannot "
    "be printed in filament: lighter tips land in the skin slot and come out "
    "as stray skin-coloured hairs.\n"
    "CLOTHING: every garment in FLAT SOLID COLOUR -- one even colour per "
    "garment, no shading, no gradients, no sheen, no fabric texture. Borders "
    "and trim may be a second flat colour with a hard edge.\n"
    "EYEBROWS: solid, unbroken, clearly separated from the hairline, in the "
    "SAME FULL BLACK as the hair.\n"
    "EYES: crisp and readable -- a clean bright WHITE sclera either side of "
    "the iris, and a SOLID BLACK iris and pupil with a hard edge. The iris "
    "must be BLACK, never brown, hazel, amber or grey: a brown iris is only a "
    "few shades from skin, so it is quantised into the skin slot and the eye "
    "loses its centre. Add a distinct black upper lash line. No soft shading "
    "and no blending between eye and eyelid.\n"
    "JEWELLERY: every piece -- necklace, earrings, bangles, rings, chains -- "
    "in ONE FLAT DEEP ANTIQUE GOLD, the SAME gold as the garment border, so "
    "both print from a single filament. That gold must be CLEARLY DARKER AND "
    "MUCH MORE SATURATED THAN THE SKIN -- a rich brassy amber, not a pale "
    "champagne or beige. If the gold and the skin are the same tone they "
    "are quantised into the SAME filament and the jewellery vanishes into "
    "the face. No silver, no pearls, no gemstones, no two-tone metal.\n"
    "BORDER AND TRIM: a PLAIN SOLID LINE of that same gold, of even width. "
    "NO woven motifs, NO embroidery, NO scalloping, NO paisley, NO repeated "
    "pattern of any kind. Fine pattern is finer than a nozzle and prints as "
    "noise, so it must not be in the art at all.\n"
    "FINISH: this must look like a PHYSICAL 3D-PRINTED PAINTED STATUE "
    "photographed in plain daylight -- flat matte paint on solid plastic. NOT "
    "a digital render: no gloss, no specular highlights, no rim lighting, no "
    "subsurface skin glow, no depth-of-field, no studio reflections. Baked "
    "shading is what drags a shaded region into the wrong filament, so the "
    "art must carry as little of it as possible.")

_BIG_EYES = (
    "EYES ARE THE TOP PRIORITY AFTER LIKENESS: make the eyes large and "
    "oversized like a collectible toy figurine, clearly bigger than realistic "
    "proportions. Each eye must show a broad area of PURE BRIGHT WHITE sclera "
    "on BOTH sides of the iris -- flat, matte, pure white, with no grey tint, "
    "no shading and no glossy reflection washing across it. The iris and pupil "
    "must be solid very dark brown or black, maximum contrast against the "
    "white. Add a bold dark eyelash line above each eye. The whites must still "
    "read as clean white when the figure is viewed small, from two metres away."
)

_TRUE_EYES = (
    "EYES: keep the eyes at NATURAL, REALISTIC size and shape -- do NOT "
    "enlarge them, do not make them cartoon or doll-like. They must match the "
    "proportions in the photograph. Still give each eye a clearly visible "
    "white sclera and a solid dark iris with crisp edges, because a soft or "
    "shaded eye disappears entirely when reproduced in a few filaments -- but "
    "the SIZE stays true to the person."
)

STYLES = {
    "pixar": {
        "label": "Pixar",
        "blurb": "Stylised 3D-animation look. Big expressive eyes, large head.",
        "base": "pixar",
        "proportion": "proportion_fix",
        "extra": _BIG_EYES + _HAIR,
    },
    "realistic": {
        "label": "Realistic",
        "blurb": "Closer to the photo. True proportions, natural eyes.",
        "base": "pixar",
        "proportion": None,          # no head enlargement -- that is the point
        "extra": (
            "Keep REALISTIC HUMAN PROPORTIONS throughout: normal head size "
            "relative to the body, natural limb lengths, natural posture. Do "
            "NOT make this chibi, doll-like or caricatured. This is a faithful "
            "miniature of the person, simplified only as far as printing "
            "requires. " + _TRUE_EYES +
            " Simplify clothing into large clean areas of solid colour and "
            "keep every colour as it is in the photograph." + _HAIR),
    },
    "statue": {
        "label": "Statue",
        "blurb": "Portrait bust, head and shoulders. Realistic, matte paint.",
        "base": "pixar",
        "proportion": None,          # a bust is never chibi
        "extra": (
            "Make a PORTRAIT BUST, not a full figure: head, neck and shoulders "
            "only, ending in a clean horizontal cut across the upper chest, "
            "the way a memorial or commemorative bust is made. Nothing below "
            "the chest, no arms below the shoulder, no base or plinth.\n"
            "REALISTIC HUMAN PROPORTIONS and a faithful likeness -- this is a "
            "portrait, not a caricature. Do not enlarge the head. " +
            _TRUE_EYES +
            " A bust is read entirely from the face, so the eyes and brows "
            "must carry it." +
            " Finish it as MATTE PAINTED sculpture: flat even paint over "
            "smooth sculpted forms, no gloss, no specular highlights, no "
            "reflections. Clothing simplified into large areas of solid colour "
            "with crisp edges." + _HAIR),
    },
    "funky": {
        "label": "Funky",
        "blurb": "Bold Funko-style vinyl. Oversized square head, flat colour.",
        "base": "funko",
        "proportion": "proportion_fix",
        "extra": (
            "Bold, playful and graphic. Large squared-off head, small compact "
            "body, chunky simplified forms and confident flat blocks of "
            "saturated colour with hard edges and no soft gradients. " +
            _BIG_EYES + _HAIR),
    },
}

KEEP = (
    "CRITICAL: keep the face, eye size and shape, hairstyle, skin tone and "
    "every clothing colour exactly as they are. Change proportions only."
)


def get(name: str):
    key = (name or "").strip().lower()
    if key not in STYLES:
        raise KeyError(f"unknown style {name!r}. Choose: "
                       f"{', '.join(STYLES)}")
    return STYLES[key]


def keep_prompt(name: str) -> str:
    """Second-pass text: re-state the style's eye rule so the proportion pass
    cannot quietly undo it."""
    st = get(name)
    # Any look built on natural proportions keeps natural eyes. Testing
    # the NAME rather than the style itself is how Statue nearly
    # inherited the big-eye rule it explicitly forbids.
    natural = _TRUE_EYES[:40] in get(name)["extra"]
    eyes = _TRUE_EYES if natural else (
        "Preserve the large oversized eyes with their broad areas of pure "
        "bright white matte sclera. Do not shrink them, do not shade the "
        "whites.")
    return KEEP + " " + eyes + _HAIR





# --------------------------------------------------------------------------
# Painting templates, one per look.
#
# The colour stage is NOT style-neutral, and treating it as one is how a
# realistic figure lost its eyebrows: a 0.7 mm morphological open is harmless
# on a chibi head, whose brows are ~3 mm thick, and erases the brows on a
# realistic head, where they are ~1 mm. The same argument applies to every
# threshold -- a bust is mostly one skin tone, a Funky figure is deliberately
# flat, a Pixar figure has large features that tolerate aggressive cleanup.
#
#   slots       (print, hifi) suggested filament counts
#   smooth      boundary smoothing strength
#   despeckle   isolated islands under this many mm2 are absorbed
#   min_area    a colour holding less than this in a layer is not worth a
#               toolchange
#   keep_area   never touch a coherent component at least this big
#   opens       morphological opens, in MILLIMETRES, applied to
#               ("light", "dark") slots; None means do not open that end
#   pal         extra flags for palette_from_input.py. Every look uses
#               --from-model: clustering the ART and pushing it onto the model
#               left 2 of 5 slots owning under 0.3% of the surface and a third
#               sitting dE 26 from everything it collected, so three filaments
#               were idle or wrong and their regions were scavenged by
#               neighbours -- which is what a colour leak IS. Clustering the
#               MODEL makes that impossible (EXP-050).
#   hair_black  print the darkest slot as true black rather than the muddy
#               dark brown the texture actually holds. Hair, eyebrows, lashes
#               and pupils all live in that slot, and a client reads them as
#               BLACK -- a bust whose dark slot printed #3C2B25 looked like
#               the brows had faded. This changes only the PRINTED colour;
#               the gathering still uses the model's real tone (EXP-032).
# --------------------------------------------------------------------------
PAINT = {
    "pixar": {
        "pal": ("--from-model", "--no-mid-dark"),
        "slots": (5, 9), "smooth": 8, "despeckle": 0.5, "hair_black": True,
        "min_area": 1.5, "keep_area": 1.0,
        "opens": {"light": 1.0, "dark": None},
        "why": ("Chibi features are large, so a light-slot open safely removes "
                "the filter fringe. The dark end is left alone -- it carries "
                "brows, lashes and pupils."),
    },
    "realistic": {
        "pal": ("--from-model", "--no-mid-dark"),
        "slots": (5, 9), "smooth": 8, "despeckle": 0.4, "hair_black": True,
        "min_area": 1.0, "keep_area": 0.6,
        "opens": {"light": None, "dark": None},
        "why": ("Facial features are physically small on a true-proportioned "
                "head: measured, a 0.7 mm open erased the eyebrows, and a "
                "1.5 mm2 toolchange threshold erased the bindi. No opens, and "
                "smaller area thresholds."),
    },
    "funky": {
        "pal": ("--from-model", "--no-mid-dark"),
        "slots": (4, 8), "smooth": 12, "despeckle": 0.8, "hair_black": True,
        "min_area": 2.0, "keep_area": 1.2,
        "opens": {"light": 1.2, "dark": 0.8},
        "why": ("The look is deliberately flat graphic blocks, so smooth hard "
                "and clean aggressively. Fewer slots suit it: gradients are "
                "not wanted."),
    },
    "statue": {
        "pal": ("--from-model", "--no-mid-dark"),
        "slots": (5, 9), "smooth": 8, "despeckle": 0.4, "hair_black": True,
        "min_area": 1.0, "keep_area": 0.6,
        "opens": {"light": None, "dark": None},
        "why": ("A bust is nearly all face, so the slots must be spent there: "
                "at 4 slots the hair, brows, lashes, irises AND facial shadow "
                "all shared one brown, and the eyes printed as a dark blob. "
                "Five gives black its own slot. Same small-feature care as "
                "Realistic."),
    },
}


def paint_template(name: str):
    """Painting parameters for a look, falling back to the realistic (safe,
    small-feature) template for an unknown name."""
    return PAINT.get((name or "").strip().lower(), PAINT["realistic"])


def detect_style(stem: str):
    """Which look produced this model, from the approved render's name."""
    low = (stem or "").lower()
    for k in STYLES:
        if k in low:
            return k
    return None


if __name__ == "__main__":
    for k, v in STYLES.items():
        p = PAINT[k]
        prop = v["proportion"] or "none (true proportions)"
        print(f"{k:10s} {v['label']:10s} proportion={prop}")
        print(f"           {v['blurb']}")
        print(f"           slots {p['slots']}  smooth {p['smooth']}  "
              f"despeckle {p['despeckle']}  min_area {p['min_area']}  "
              f"opens {p['opens']}")
        print(f"           {p['why']}")
        print()


def to_lab_L(hexs: str) -> float:
    """Lab lightness of a hex colour. Used to find the darkest palette slot."""
    h = hexs.strip().lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    def lin(u):
        return u / 12.92 if u <= 0.04045 else ((u + 0.055) / 1.055) ** 2.4
    y = 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
    fy = y ** (1 / 3) if y > 0.008856 else 7.787 * y + 16 / 116
    return 116 * fy - 16
