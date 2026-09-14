#!/usr/bin/env python3
"""Stage 2 helper -- report which renders contain spectacles.

    python3 scripts/detect_spectacles.py projects/$NAME/renders_fixed

Prints one line per image.  Use it to decide which renders need the
`fix_spectacles` touch-up pass:

    python3 scripts/generate_render.py <that image> -o <dir> -s fix_spectacles -q low
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import fal_utils
from _common import add_common_args, image_files, parallel_map

DETECT = "fal-ai/moondream2/object-detection"


def check(src: Path) -> bool:
    result = fal_utils.subscribe(DETECT, {
        "image_url": fal_utils.upload(src),
        "object": "eyeglasses",
    })
    objs = result.get("objects") or []
    found = len(objs) > 0
    print(f"  {'YES' if found else ' no'}  {src.name}")
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="image file or directory")
    add_common_args(ap)
    a = ap.parse_args(argv)

    srcs = image_files(a.input, a.limit)
    print(f"detect_spectacles: {len(srcs)} image(s)")
    res = parallel_map(check, srcs, workers=a.workers, label="image")
    hits = [str(p) for p, r, e in res if r]
    print(f"\n{len(hits)} image(s) with spectacles")
    for h in hits:
        print(f"  {h}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
