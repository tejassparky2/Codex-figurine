"""Render a before/after paint and sculpt comparison at the eight replay yaws."""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

from art_replay import crops, views
from pipeline import model
from preview_sheets import label_strip
from replay_colouring import YAWS, write_json


def load(paths, palette):
    m = [model.load(path, palette) for path in paths]
    offset = np.cumsum([0, *[len(p.V) for p in m[:-1]]])
    return (np.concatenate([p.V for p in m]), np.concatenate([p.F + o for p, o in zip(m, offset)]),
            np.concatenate([p.L for p in m]))


def gallery(before, after, palette, art, out):
    first = load(before, palette)
    second = load(after, palette)
    lo, hi = np.minimum(first[0].min(0), second[0].min(0)), np.maximum(first[0].max(0), second[0].max(0))
    rgb = np.stack([model.hex_rgb(h) for h in model.read_palette(palette)])
    old = views(first, lo, hi, rgb)
    del first
    new = views(second, lo, hi, rgb)
    del second
    out.mkdir(parents=True, exist_ok=False)
    coverage = []
    for yaw, earlier, current in zip(YAWS, old, new):
        lab0, z0, grey, paint0, _ = earlier
        lab1, z1, _, paint1, _ = current
        changed = lab0 != lab1
        both = (lab0 >= 0) & (lab1 >= 0)
        changed[both] |= np.abs(z0[both] - z1[both]) > 0.04
        items = [grey, paint0, paint1]
        captions = [f"Grey sculpt {yaw:+d}", "Before", "After"]
        if yaw == 0 and art:
            approved = ImageOps.contain(Image.open(art).convert("RGB"), (grey.shape[1], grey.shape[0]))
            card = Image.new("RGB", (grey.shape[1], grey.shape[0]), "white")
            card.paste(approved, ((card.width - approved.width) // 2, (card.height - approved.height) // 2))
            items.append(np.asarray(card))
            captions.append("Approved art")
        label_strip(items, captions).save(out / f"overview_{yaw:+04d}.jpg", quality=90)
        groups = cv2.dilate(changed.astype(np.uint8), np.ones((13, 13), np.uint8))
        n, _, stats, _ = cv2.connectedComponentsWithStats(groups, connectivity=8)
        patches = [{"box_xywh": row[:4].tolist()} for row in stats[1:]]
        crops(patches, earlier, current, out, yaw, names=("Grey sculpt", "Before", "After"))
        coverage.append({"yaw": yaw, "changed_pixels": int(changed.sum()), "visible_regions": n - 1})
    write_json(out / "coverage.json", coverage)
    return coverage


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--before", type=Path, nargs="+", required=True)
    p.add_argument("--after", type=Path, nargs="+", required=True)
    p.add_argument("--palette", type=Path, required=True)
    p.add_argument("--art", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    gallery(a.before, a.after, a.palette, a.art, a.out)


if __name__ == "__main__":
    main()
