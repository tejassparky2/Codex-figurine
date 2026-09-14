#!/usr/bin/env python3
"""Stage 1a -- detect and crop each person out of a group photo.

Skip this entirely if you already have one photo per person.

    python3 scripts/extract_people.py projects/$NAME/input -o projects/$NAME/extracted

Uses Moondream2 object detection via fal.ai.  Detection is cheap; run it freely.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

import fal_utils
from _common import add_common_args, ensure_dir, image_files, parallel_map, skip_existing

ENDPOINT = "fal-ai/moondream2/object-detection"


def _boxes(objects, width: int, height: int):
    """Normalise whatever box shape the endpoint returns into pixel LTRB.

    Moondream has shipped both normalised 0-1 and pixel coordinates, and both
    x_min/y_min and x/y/width/height spellings, so accept all of them rather
    than trusting one.
    """
    out = []
    for o in objects or []:
        if not isinstance(o, dict):
            continue
        box = o.get("bbox") or o.get("box") or o
        if isinstance(box, (list, tuple)) and len(box) == 4:
            x0, y0, x1, y1 = [float(v) for v in box]
        elif all(k in box for k in ("x_min", "y_min", "x_max", "y_max")):
            x0, y0 = float(box["x_min"]), float(box["y_min"])
            x1, y1 = float(box["x_max"]), float(box["y_max"])
        elif all(k in box for k in ("xmin", "ymin", "xmax", "ymax")):
            x0, y0 = float(box["xmin"]), float(box["ymin"])
            x1, y1 = float(box["xmax"]), float(box["ymax"])
        elif all(k in box for k in ("x", "y", "width", "height")):
            x0, y0 = float(box["x"]), float(box["y"])
            x1, y1 = x0 + float(box["width"]), y0 + float(box["height"])
        else:
            continue
        if max(x0, y0, x1, y1) <= 1.5:      # normalised
            x0, x1 = x0 * width, x1 * width
            y0, y1 = y0 * height, y1 * height
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        if (x1 - x0) > 4 and (y1 - y0) > 4:
            out.append((x0, y0, x1, y1))
    # left to right, so numbering is predictable
    return sorted(out, key=lambda b: b[0])


def extract(src: Path, out_dir: Path, obj: str, padding: float, base: str | None):
    im = Image.open(src).convert("RGB")
    w, h = im.size
    result = fal_utils.subscribe(ENDPOINT, {
        "image_url": fal_utils.upload(src),
        "object": obj,
    })
    boxes = _boxes(result.get("objects"), w, h)
    if not boxes:
        print(f"  !! no '{obj}' found in {src.name}")
        return []

    stem = base or f"{src.stem}_{obj}"
    written = []
    for i, (x0, y0, x1, y1) in enumerate(boxes, start=1):
        pw, ph = (x1 - x0) * padding, (y1 - y0) * padding
        crop = (max(0, int(x0 - pw)), max(0, int(y0 - ph)),
                min(w, int(x1 + pw)), min(h, int(y1 + ph)))
        dest = out_dir / f"{stem}_{i}{src.suffix.lower()}"
        if skip_existing(dest):
            written.append(dest)
            continue
        im.crop(crop).save(dest)
        print(f"  -> {dest.name}  {crop[2]-crop[0]}x{crop[3]-crop[1]}")
        written.append(dest)
    return written


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="image file or directory of group photos")
    add_common_args(ap)
    ap.add_argument("--padding", type=float, default=0.05,
                    help="padding fraction around each crop (default 0.05)")
    ap.add_argument("--object", default="person",
                    help="what to detect: person (default), dog, cat, ...")
    ap.add_argument("--name", default=None,
                    help="base name for crops (default <stem>_<object>_<i>)")
    a = ap.parse_args(argv)

    out_dir = ensure_dir(a.output_dir or Path(a.input).parent / "extracted")
    srcs = image_files(a.input, a.limit)
    print(f"extract_people: {len(srcs)} image(s) -> {out_dir}")

    results = parallel_map(
        lambda p: extract(p, out_dir, a.object, a.padding, a.name),
        srcs, workers=a.workers, label="photo")
    total = sum(len(r) for _, r, e in results if r)
    print(f"done: {total} crop(s)")
    return 0 if total else 1


if __name__ == "__main__":
    sys.exit(main())
