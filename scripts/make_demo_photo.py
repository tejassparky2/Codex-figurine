#!/usr/bin/env python3
"""Test helper -- generate a synthetic "client photo" so the pipeline can be
exercised end to end without using a real person's likeness.

    python3 scripts/make_demo_photo.py projects/livetest/input
    python3 scripts/make_demo_photo.py projects/livetest/input --group

NOT part of the production flow. In a real job, `input/` holds the client's
own photograph and this script is never run.

Uses fal's GPT-Image-2 text-to-image endpoint. If that is unavailable on the
account, falls back to a locally drawn placeholder so the rest of the pipeline
can still be tested -- the render quality will be poor, but every API call
downstream is exercised for real.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import fal_utils
from _common import ensure_dir

T2I = "openai/gpt-image-2"

SOLO = (
    "A photorealistic candid portrait photograph of a fictional adult person, "
    "shown from head to knees, standing upright and facing the camera in a "
    "relaxed pose. Plain light grey studio backdrop, soft even lighting. "
    "The person wears a plain deep-blue shirt and dark trousers. Natural skin "
    "texture, short dark hair, warm friendly expression, no spectacles. "
    "Sharp focus, 50mm lens look. No text, no watermark, no border."
)

GROUP = (
    "A photorealistic candid group photograph of two fictional adults standing "
    "side by side, full body, facing the camera against a plain light grey "
    "studio backdrop with soft even lighting. The person on the left wears a "
    "deep-red top, the person on the right a deep-green top. Clear separation "
    "between them. Natural skin texture, warm friendly expressions. "
    "No text, no watermark, no border."
)


def generate(dest: Path, prompt: str, quality: str) -> Path:
    print(f"  generating {dest.name} via {T2I} (-q {quality})")
    result = fal_utils.subscribe(T2I, {
        "prompt": prompt,
        "quality": quality,
        "output_format": "png",
        "num_images": 1,
        "image_size": "portrait_4_3",
    })
    fal_utils.download(fal_utils.first_image_url(result), dest)
    return dest


def fallback(dest: Path, group: bool) -> Path:
    """Locally drawn stand-in, used only if the text-to-image call fails."""
    from PIL import Image, ImageDraw

    print(f"  !! falling back to a locally drawn placeholder: {dest.name}")
    w, h = (1024, 768) if group else (768, 1024)
    im = Image.new("RGB", (w, h), (224, 224, 226))
    d = ImageDraw.Draw(im)
    people = [(0.30, (170, 40, 45)), (0.70, (30, 110, 60))] if group \
        else [(0.50, (27, 60, 158))]
    for cx_frac, shirt in people:
        cx = int(w * cx_frac)
        head_r = int(min(w, h) * 0.10)
        cy = int(h * 0.26)
        d.ellipse((cx - head_r, cy - head_r, cx + head_r, cy + head_r),
                  fill=(214, 168, 130))
        d.ellipse((cx - head_r, cy - int(head_r * 1.15),
                   cx + head_r, cy + int(head_r * 0.15)), fill=(38, 30, 26))
        bw = int(head_r * 1.9)
        d.rounded_rectangle((cx - bw, cy + head_r, cx + bw, int(h * 0.72)),
                            radius=int(head_r * 0.5), fill=shirt)
        d.rounded_rectangle((cx - int(bw * 0.85), int(h * 0.72),
                             cx + int(bw * 0.85), int(h * 0.95)),
                            radius=int(head_r * 0.3), fill=(44, 46, 58))
    im.save(dest)
    return dest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out_dir")
    ap.add_argument("--group", action="store_true",
                    help="two people in one frame, to exercise extract_people.py")
    ap.add_argument("--name", default=None)
    ap.add_argument("-q", "--quality", default="medium",
                    choices=["low", "medium", "high"])
    a = ap.parse_args(argv)

    out = ensure_dir(a.out_dir)
    stem = a.name or ("group_photo" if a.group else "client_photo")
    dest = out / f"{stem}.png"
    if dest.exists() and dest.stat().st_size > 0:
        print(f"  = {dest.name} exists, skipping")
        return 0

    prompt = GROUP if a.group else SOLO
    try:
        generate(dest, prompt, a.quality)
    except Exception as exc:  # noqa: BLE001
        print(f"  text-to-image failed: {exc}")
        fallback(dest, a.group)
    print(f"  -> {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
