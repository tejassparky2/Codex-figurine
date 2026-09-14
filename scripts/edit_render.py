#!/usr/bin/env python3
"""Stage 2 -- targeted, local edits to an approved render.

    python3 scripts/edit_render.py approved/me.png -o approved/me_notikka.png \\
        -p "Remove the tikka from the forehead."

For a pointed change to one small region (remove a tikka, blacken glasses).
The instruction is automatically suffixed with "DO NOT CHANGE ANYTHING ELSE."
and runs at -q low, because a light touch is the whole point.

For a whole-image transformation -- restyling, converting to a printable look --
use generate_render.py with a style instead.

ALWAYS branch a new edit off the pristine approved image, never off a previous
edit.  Chained edits degrade fast; the image goes visibly "deep fried" after
two or three passes.  This script refuses inputs that look like its own output
unless you pass --chain.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import fal_utils

ENDPOINT = "openai/gpt-image-2/edit"
GUARD = " DO NOT CHANGE ANYTHING ELSE."
MARK = "_edit"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image", help="the pristine approved render")
    ap.add_argument("-p", "--prompt", required=True, help="what to change")
    ap.add_argument("-o", "--output", default=None)
    ap.add_argument("-q", "--quality", default="low",
                    choices=["low", "medium", "high"])
    ap.add_argument("--chain", action="store_true",
                    help="allow editing a previous edit (degrades the image)")
    a = ap.parse_args(argv)

    src = Path(a.image)
    if not src.exists():
        sys.exit(f"no such file: {src}")
    if MARK in src.stem and not a.chain:
        sys.exit(
            f"{src.name} looks like a previous edit.\n"
            "Chained edits go visibly 'deep fried'. Branch off the pristine\n"
            "approved image instead, or pass --chain if you really mean it.")

    dest = Path(a.output) if a.output else src.with_name(f"{src.stem}{MARK}.png")
    prompt = a.prompt.strip()
    if not prompt.upper().endswith("ANYTHING ELSE."):
        prompt += GUARD

    print(f"edit_render: {src.name} -> {dest.name}  (-q {a.quality})")
    print(f"  prompt: {prompt}")
    result = fal_utils.subscribe(ENDPOINT, {
        "prompt": prompt,
        "image_urls": [fal_utils.upload(src)],
        "quality": a.quality,
        "output_format": "png",
        "num_images": 1,
    })
    fal_utils.download(fal_utils.first_image_url(result), dest)
    print(f"  -> {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
