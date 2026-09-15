#!/usr/bin/env python3
"""Reduce client art to exactly N printable colours WITHOUT redrawing it.

When the client's art is already the figurine they want, regenerating it
through an image model is the wrong tool: the pixar style prompt ends with
"standing upright, facing the camera, weight on both feet", so it stood a
seated Krishna up, removed his butter pot and deleted the base. The pose, the
props and the composition are the client's; only the colours are ours to change.

So this touches nothing but colour. Every pixel keeps its position. The subject
is over-clustered in Lab, each cluster is assigned to one of the target slots,
and every pixel takes its slot's colour. The result is the same picture with
flat regions a filament can reproduce.

Assignment is nearest-in-Lab by default, but --force lets a region be sent
somewhere its colour would not send it: a brown clay pot is nearer black than
gold, yet painting it brass is what frees a whole filament. That decision
belongs to whoever is paying for the print, not to a distance metric.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from palette_from_input import to_lab, salient_palette, to_rgb, hexes  # noqa


def parse_hex(h):
    h = h.strip().lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--slots", required=True,
                    help="comma-separated target colours, e.g. "
                         "#111111,#4A79C0,#D2A02E,#3F7030,#F2F0EA")
    ap.add_argument("--names", default="",
                    help="optional comma-separated labels, same order")
    ap.add_argument("--over", type=int, default=14,
                    help="clusters to split the art into before assigning "
                         "(default 14)")
    ap.add_argument("--force", action="append", default=[],
                    metavar="#SRC=SLOT",
                    help="send the cluster nearest #SRC to slot N (1-based), "
                         "whatever the distance says")
    ap.add_argument("--bg-white", action="store_true",
                    help="leave near-white background untouched")
    a = ap.parse_args()

    im = Image.open(a.image).convert("RGB")
    arr = np.asarray(im, float)
    h, w, _ = arr.shape
    flat = arr.reshape(-1, 3)
    lab = to_lab(flat)

    if a.bg_white:
        C = np.hypot(lab[:, 1], lab[:, 2])
        bg = (lab[:, 0] > 92) & (C < 6)
    else:
        bg = np.zeros(len(flat), bool)
    subj = ~bg
    print(f"  {im.size[0]}x{im.size[1]}, {subj.sum():,} subject pixels "
          f"({100*bg.mean():.1f}% treated as background)")

    slots = [parse_hex(x) for x in a.slots.split(",")]
    names = [x.strip() for x in a.names.split(",")] if a.names else \
            [f"slot {i+1}" for i in range(len(slots))]
    slab = to_lab(np.array(slots, float))

    cent, share = salient_palette(lab[subj], np.ones(int(subj.sum())),
                                  a.over, alpha=0.5)
    d = np.linalg.norm(cent[:, None, :] - slab[None, :, :], axis=2)
    assign = d.argmin(1)

    for spec in a.force:
        src, dst = spec.split("=")
        tgt = to_lab(np.array([parse_hex(src)], float))[0]
        k = int(np.linalg.norm(cent - tgt, axis=1).argmin())
        assign[k] = int(dst) - 1
        print(f"  --force {src} -> {names[int(dst)-1]} "
              f"(cluster {hexes(to_rgb(cent))[k]}, "
              f"{100*share[k]:.1f}% of the art)")

    print("\n  cluster -> slot")
    for i, (hx, sh) in enumerate(zip(hexes(to_rgb(cent)), share)):
        print(f"     {hx}  {100*sh:5.1f}%  ->  {names[assign[i]]}")

    near = np.linalg.norm(lab[subj][:, None, :] - cent[None, :, :],
                          axis=2).argmin(1)
    out = flat.copy()
    idx = np.flatnonzero(subj)
    out[idx] = np.array(slots, float)[assign[near]]
    if a.bg_white:
        out[bg] = [255, 255, 255]

    print("\n  final coverage of the subject")
    lbl = assign[near]
    for j, nm in enumerate(names):
        print(f"     {nm:10s} {hexes(np.array([slots[j]]))[0]}  "
              f"{100*(lbl == j).mean():5.1f}%")

    Image.fromarray(out.reshape(h, w, 3).astype(np.uint8)).save(a.out)
    print(f"\n  -> {a.out}")


if __name__ == "__main__":
    main()
