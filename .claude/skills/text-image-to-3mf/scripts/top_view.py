#!/usr/bin/env python3
"""top_view: look straight down on a paint_color 3MF (keychains, plaques, signs, coasters: anything flat).

    python top_view.py part.3mf out.png [--px-per-mm 12] [--front]

Orbit renders look at flat parts edge-on, so this is the check for "is every letter there, the right colour, nothing
bleeding": faces are drawn in the filament colours from the project, sorted by height (painter's order), lit by
their normal. --front looks along +Y at the front face instead (a standing name, a side quote).
Reads exactly what the slicer reads (paint_color codes + filament_colour). Needs numpy, matplotlib."""
import argparse
import json
import re
import zipfile

import numpy as np

PAINT = ["4", "8", "0C", "1C", "2C", "3C", "4C", "5C", "6C", "7C", "8C", "9C", "AC", "BC", "CC", "DC"]


def load(path):
    z = zipfile.ZipFile(path)
    names = [n for n in z.namelist() if n.endswith(".model")]
    V, F, P, off = [], [], [], 0
    for n in names:
        s = z.read(n).decode("utf-8", "replace")
        v = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', s), float)
        if not len(v):
            continue
        tri = re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"([^/]*)/>', s)
        F.append(np.array([t[:3] for t in tri], int) + off); V.append(v); off += len(v)
        P += [(re.search(r'paint_color="([^"]+)"', t[3]) or [None, ""])[1] for t in tri]
    cols = ["#808080"]
    if "Metadata/project_settings.config" in z.namelist():
        cols = json.loads(z.read("Metadata/project_settings.config")).get("filament_colour", cols)
    slot = np.array([PAINT.index(p) if p in PAINT else 0 for p in P])
    return np.concatenate(V), np.concatenate(F), slot, cols


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model"); ap.add_argument("out")
    ap.add_argument("--px-per-mm", type=float, default=12); ap.add_argument("--front", action="store_true")
    g = ap.parse_args()
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    V, F, slot, cols = load(g.model)
    if g.front:                                   # look along +Y: x right, z up, depth = -y
        V = V[:, [0, 2, 1]] * [1, 1, -1]
    T = V[F]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    vis = n[:, 2] > 0.05
    T, n, slot = T[vis], n[vis], slot[vis]
    order = np.argsort(T[:, :, 2].max(1))
    rgb = np.array([[int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)] for c in cols])
    light = np.clip(0.35 + 0.65 * (n @ np.array([-0.3, 0.4, 0.87])), 0.2, 1)[:, None]
    fc = np.clip(rgb[np.minimum(slot, len(rgb) - 1)] * light, 0, 1)
    lo, hi = V[:, :2].min(0), V[:, :2].max(0); size = (hi - lo) * g.px_per_mm / 100 + 0.2
    fig = plt.figure(figsize=size, dpi=100); ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
    ax.add_collection(PolyCollection(T[order][:, :, :2], facecolors=fc[order], edgecolors="none", antialiased=False))
    ax.set_xlim(lo[0] - 1, hi[0] + 1); ax.set_ylim(lo[1] - 1, hi[1] + 1); ax.set_aspect("equal")
    fig.savefig(g.out, facecolor="white"); print("->", g.out, f"{len(T)} faces facing the camera, colours {cols}")


if __name__ == "__main__":
    main()
