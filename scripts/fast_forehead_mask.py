"""Protect projected forehead paint above the designed eye windows during a crease trial."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np


def forehead(vertices, faces, window_text, scale, sole_cut):
    words = window_text.split()
    eye_windows = [tuple(map(float, words[i+1:i+5])) for i, v in enumerate(words) if v == "--win"][:4]
    if len(eye_windows) != 4:
        raise ValueError("expected two eye windows for each person in the couple fast pass")
    x, _, z = (np.asarray(vertices)[faces].mean(1) / scale).T
    z += sole_cut
    mask = np.zeros(len(faces), dtype=bool)
    for a, b in zip(eye_windows[::2], eye_windows[1::2]):
        top = max(a[3], b[3])
        height = max(a[3] - a[2], b[3] - b[2])
        mask |= (x >= min(a[0], b[0])) & (x <= max(a[1], b[1])) & (z >= top - height / 2) & (z <= top + height)
    return mask


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("part", type=Path)
    p.add_argument("view_args", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--scale", type=float, required=True)
    p.add_argument("--sole-cut", type=float, required=True)
    a = p.parse_args()
    with np.load(a.part) as z:
        mask = forehead(z["v"], z["f"], a.view_args.read_text(), a.scale, a.sole_cut)
    np.save(a.out, mask)
    print(f"{a.part.name}: {mask.sum():,} faces inside the projected forehead mask")


if __name__ == "__main__":
    main()
