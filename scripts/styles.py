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

_HAIR = (" HAIR: solid dark, no ombre and no lighter tips -- tips that fade "
         "lighter cannot be reproduced in filament and print as stray "
         "skin-coloured strands.")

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
    eyes = _TRUE_EYES if name == "realistic" else (
        "Preserve the large oversized eyes with their broad areas of pure "
        "bright white matte sclera. Do not shrink them, do not shade the "
        "whites.")
    return KEEP + " " + eyes + _HAIR


if __name__ == "__main__":
    for k, v in STYLES.items():
        prop = v["proportion"] or "none (true proportions)"
        print(f"{k:10s} {v['label']:10s} base={v['base']:6s} "
              f"proportion={prop}")
        print(f"           {v['blurb']}")
