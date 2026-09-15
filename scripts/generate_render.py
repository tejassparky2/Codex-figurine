#!/usr/bin/env python3
"""Stage 2 -- pixarification, proportion fixing and targeted touch-ups.

    # pass 1: style
    python3 scripts/generate_render.py projects/$NAME/nobg -o projects/$NAME/renders \\
        -s pixar -q medium -v 2

    # pass 2: proportions (REQUIRED for pixar, not optional)
    python3 scripts/generate_render.py projects/$NAME/renders -o projects/$NAME/renders_fixed \\
        -s proportion_fix -q medium

renders_fixed/ is what ships to the client.  renders/ is an intermediate.

COST: -q high is roughly 3-4x -q medium, and every pixar job is TWO passes, so
`high` everywhere means four top-tier generations per person.  Default to
medium; reserve high for the single final approved pose.

NOTE the default style is `funko`, matching the original tool.  Pass -s pixar
explicitly for pixar work.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import fal_utils
from _common import add_common_args, ensure_dir, image_files, parallel_map, skip_existing

ENDPOINT = "openai/gpt-image-2/edit"

NO_EXTRAS = ("Pure white background. No base, no plinth, no pedestal, no ground "
             "shadow, no text, no logo, no watermark, no signature, no border.")

STYLES = {
    # ------------------------------------------------------------------
    "pixar": (
        "Transform this person into a DreamWorks/Pixar-style 3D animated "
        "character figurine.\n"
        "TOP PRIORITY: the figurine must be immediately recognisable as THIS "
        "specific person. Preserve the face shape, jawline, nose, eyes, "
        "hairstyle and hair colour, facial hair, skin tone, spectacles and "
        "every distinctive feature. Likeness matters more than stylisation.\n"
        "Render it as a collectible vinyl figurine: soft rounded forms, smooth "
        "matte surfaces, clean readable silhouette, gentle even studio "
        "lighting, no harsh speculars.\n"
        "Simplify the clothing to large single-colour areas with decorative "
        "golden or silver borders and trim. No patterns, no prints, no text on "
        "the garments.\n"
        "Full body, standing upright, facing the camera, weight on both feet, "
        "arms relaxed at the sides, warm neutral expression. " + NO_EXTRAS
    ),
    # ------------------------------------------------------------------
    "funko": (
        "Turn this person into a Funko Pop style vinyl figurine: oversized "
        "squared-off head, small simple body, arms folded across the chest, "
        "simple closed-mouth smile, large solid black eyes, minimal facial "
        "detail.\n"
        "Keep the hairstyle, hair colour, skin tone, spectacles and clothing "
        "colours recognisably those of the person in the photo.\n"
        "Flat matte vinyl surfaces, single-colour clothing, clean silhouette, "
        "standing upright facing the camera. " + NO_EXTRAS
    ),
    # ------------------------------------------------------------------
    "proportion_fix": (
        "Re-proportion this figurine into a chibi-style collectible.\n"
        "Enlarge the head until it occupies roughly 40% of the image height, "
        "and shrink the body to a short, compact, sturdy build with short "
        "limbs.\n"
        "THIS IS A PROPORTION CHANGE ONLY. Keep the face, hairstyle, facial "
        "hair, spectacles, skin tone, clothing design and every clothing "
        "colour EXACTLY as they are. Same pose, same camera angle, same "
        "rendering style. " + NO_EXTRAS
    ),
    # ------------------------------------------------------------------
    "proportion_fix_pet": (
        "Re-proportion this animal figurine into a sturdy standing "
        "collectible.\n"
        "KEEP THE HEAD AT ITS NATURAL SIZE -- do not enlarge it. Thicken the "
        "legs and body slightly so the figure stands solidly and reads as a "
        "printable figurine. Straighten the stance so all four feet are level "
        "on the same plane.\n"
        "Keep the fur colour, markings, face and every identifying detail "
        "EXACTLY as they are. Same rendering style. " + NO_EXTRAS
    ),
    # ------------------------------------------------------------------
    # For art that is ALREADY a figurine -- a client render, a model sheet,
    # a photo of a painted statue. The job is to strip the shading so each
    # region quantises onto one filament, and NOTHING else. The pixar style
    # cannot do this: it ends with "standing upright, facing the camera,
    # weight on both feet, arms relaxed at the sides", so it stood a seated
    # Krishna up, dropped his butter pot and deleted the base.
    "flatten": (
        "Repaint this figurine for multi-filament 3D printing.\n"
        "THIS IS A COLOUR CHANGE ONLY. Keep the POSE, the camera angle, the "
        "composition, the proportions, the base or plinth, and EVERY object "
        "in the image EXACTLY as they are. Do not stand the figure up, do "
        "not change what it is holding or leaning on, do not remove or add "
        "anything, do not restyle the character. If it is seated it stays "
        "seated; if it holds something it keeps holding it.\n"
        "Replace all shading with FLAT SOLID COLOUR: one even colour per "
        "region, hard edges between regions, no gradients, no blending, no "
        "gloss, no specular highlights, no rim light, no reflections, no "
        "ambient shadow and no depth of field. Each region must be a single "
        "uniform colour a printer could reproduce with one filament.\n"
        "Keep every edge and silhouette crisp. Remove fine engraved pattern, "
        "carving and surface texture -- detail finer than a print nozzle "
        "becomes noise. " + NO_EXTRAS
    ),
    # ------------------------------------------------------------------
    "fix_spectacles": (
        "Make the spectacles black and slightly thick, with a clearly visible "
        "solid frame around both lenses and across the bridge. "
        "DO NOT CHANGE ANYTHING ELSE."
    ),
}


def build_prompt(style: str, extra: str | None) -> str:
    if style not in STYLES:
        raise SystemExit(
            f"unknown style {style!r}. Available: {', '.join(sorted(STYLES))}")
    p = STYLES[style]
    if extra:
        p += "\n" + extra.strip()
    return p


def render_one(src: Path, out_dir: Path, prompt: str, quality: str,
               variants: int, fmt: str = "png"):
    written = []
    for i in range(1, variants + 1):
        dest = out_dir / (f"{src.stem}.{fmt}" if variants == 1
                          else f"{src.stem}_v{i}.{fmt}")
        if skip_existing(dest):
            written.append(dest)
            continue
        result = fal_utils.subscribe(ENDPOINT, {
            "prompt": prompt,
            "image_urls": [fal_utils.upload(src)],
            "quality": quality,
            "output_format": fmt,
            "num_images": 1,
        })
        fal_utils.download(fal_utils.first_image_url(result), dest)
        print(f"  -> {dest.name}")
        written.append(dest)
    return written


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="image file or directory")
    add_common_args(ap)
    ap.add_argument("-s", "--style", default="funko", choices=sorted(STYLES),
                    help="style key (default funko -- pass pixar explicitly)")
    ap.add_argument("-q", "--quality", default="medium",
                    choices=["low", "medium", "high"],
                    help="generation quality (default medium; high is 3-4x the cost)")
    ap.add_argument("-v", "--variants", type=int, default=1,
                    help="options per image (default 1; use 2 to give the client a choice)")
    ap.add_argument("-e", "--extra", default=None,
                    help='text appended to the prompt, e.g. -e "red saree with gold border"')
    ap.add_argument("--format", default="png", choices=["png", "jpeg", "webp"])
    a = ap.parse_args(argv)

    out_dir = ensure_dir(a.output_dir or Path(a.input).parent / "renders")
    srcs = image_files(a.input, a.limit)
    prompt = build_prompt(a.style, a.extra)

    print(f"generate_render: style={a.style} quality={a.quality} "
          f"variants={a.variants}")
    print(f"  {len(srcs)} image(s) -> {out_dir}")
    if a.quality == "high":
        print("  ** -q high: 3-4x the cost of medium. Reserve it for the "
              "final approved pose. **")

    res = parallel_map(
        lambda p: render_one(p, out_dir, prompt, a.quality, a.variants, a.format),
        srcs, workers=a.workers, label="image")
    ok = sum(len(r) for _, r, e in res if r)
    print(f"done: {ok} render(s)")

    if a.style in ("pixar", "funko"):
        nxt = "proportion_fix"
        print(f"\nnext: proportion pass (required)\n"
              f"  python3 scripts/generate_render.py {out_dir} "
              f"-o {Path(out_dir).parent / 'renders_fixed'} -s {nxt} -q medium")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
