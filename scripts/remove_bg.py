#!/usr/bin/env python3
"""Stage 1b -- remove the background, composite on white, crop, pad to square.

    python3 scripts/remove_bg.py projects/$NAME/input -o projects/$NAME/nobg

BiRefNet v2 via fal.ai.  The square padding is not cosmetic: both the image
model in Stage 2 and the review PDF assume square inputs.
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

import requests
from PIL import Image

import fal_utils
from _common import add_common_args, ensure_dir, image_files, parallel_map, skip_existing

ENDPOINT = "fal-ai/birefnet/v2"


def _fetch(url: str) -> Image.Image:
    if url.startswith("data:"):
        import base64
        return Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1])))
    r = requests.get(url, timeout=180)
    r.raise_for_status()
    return Image.open(io.BytesIO(r.content))


def square_on_white(cut: Image.Image, pad_frac: float = 0.06) -> Image.Image:
    """Composite RGBA on white, crop to the subject, pad to a square canvas."""
    cut = cut.convert("RGBA")
    alpha = cut.getchannel("A")
    bbox = alpha.getbbox()
    if bbox:
        cut = cut.crop(bbox)

    white = Image.new("RGB", cut.size, (255, 255, 255))
    white.paste(cut, mask=cut.getchannel("A"))

    w, h = white.size
    side = int(max(w, h) * (1.0 + 2 * pad_frac))
    canvas = Image.new("RGB", (side, side), (255, 255, 255))
    canvas.paste(white, ((side - w) // 2, (side - h) // 2))
    return canvas


def run_one(src: Path, out_dir: Path, pad: float):
    dest = out_dir / f"{src.stem}.png"
    if skip_existing(dest):
        return dest
    result = fal_utils.subscribe(ENDPOINT, {
        "image_url": fal_utils.upload(src),
        "output_format": "png",
        "refine_foreground": True,
    })
    cut = _fetch(fal_utils.first_image_url(result))
    out = square_on_white(cut, pad)
    out.save(dest)
    print(f"  -> {dest.name}  {out.size[0]}x{out.size[1]}")
    return dest


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="image file or directory")
    add_common_args(ap)
    ap.add_argument("--pad", type=float, default=0.06,
                    help="white margin as a fraction of the long side (default 0.06)")
    a = ap.parse_args(argv)

    out_dir = ensure_dir(a.output_dir or Path(a.input).parent / "nobg")
    srcs = image_files(a.input, a.limit)
    print(f"remove_bg: {len(srcs)} image(s) -> {out_dir}")

    res = parallel_map(lambda p: run_one(p, out_dir, a.pad),
                       srcs, workers=a.workers, label="image")
    ok = sum(1 for _, r, e in res if r)
    print(f"done: {ok}/{len(srcs)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
