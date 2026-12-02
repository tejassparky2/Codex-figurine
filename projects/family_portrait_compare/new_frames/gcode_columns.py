"""Stability check on the real G-code: the check that would have caught the v4 glasses failure (2026-12-02).
The slicer's "floating regions" warning and gcode_islands.py only ask "does every layer have something under it".
They say nothing about WHAT is under it: v4 stood on 16 pins whose printed cross-section was 0.65-1.2 mm2 for up to
7 mm.  On the A1 the pins were knocked over and everything above printed in mid-air.

This draws every extrusion of every layer (0.05 mm grid, 0.42 mm wide), labels the separate islands per layer, and
follows each island upward.  It reports:
  - first layer: every island's own area (without brim), and the total;
  - thin columns: an island smaller than THIN mm2 that stays that small for more than TALL mm of height (a pin);
  - slender columns: islands under 6 mm2, with height and height / narrow width, for information;
  - the number of separate islands at each millimetre of height.
Exit code 1 when a thin column is found.
usage: python gcode_columns.py plate_1.gcode [--thin 2.0] [--tall 2.0]
"""
import re
import sys

import numpy as np
from scipy import ndimage
from skimage.draw import line

PX, W = 0.05, 0.42
if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
    print(__doc__)
    sys.exit(0)
path = sys.argv[1]
THIN = float(sys.argv[sys.argv.index("--thin") + 1]) if "--thin" in sys.argv else 2.0
TALL = float(sys.argv[sys.argv.index("--tall") + 1]) if "--tall" in sys.argv else 2.0
num = re.compile(r"([XYZEF])(-?\d*\.?\d+)")
layers, cur, x, y, feat = [], None, 0.0, 0.0, ""
for ln in open(path, encoding="utf-8", errors="replace"):
    if ln.startswith("; Z_HEIGHT:"):
        cur = []
        layers.append((float(ln.split(":")[1]), cur))
        continue
    if ln.startswith("; FEATURE:"):
        feat = ln.split(":")[1].strip()
        continue
    if not ln.startswith(("G1 ", "G0 ", "G2 ", "G3 ")):
        continue
    d = dict((k, float(v)) for k, v in num.findall(ln.split(";")[0]))
    nx, ny = d.get("X", x), d.get("Y", y)
    if d.get("E", 0) > 0 and cur is not None and (nx != x or ny != y) and feat not in ("Custom", "Brim", "Skirt"):
        cur.append((x, y, nx, ny))
    x, y = nx, ny
layers = [(z, c) for z, c in layers if c]
allseg = np.array([s for _, c in layers for s in c])
lo = allseg[:, :2].min(0) - 1
hi = allseg[:, [0, 1]].max(0) + 1
shape = tuple(((hi - lo) / PX).astype(int) + 1)
st = ndimage.generate_binary_structure(2, 1)
rad = int(round(W / 2 / PX))
S8 = np.ones((3, 3))


def raster(segs):
    g = np.zeros(shape, bool)
    for x0, y0, x1, y1 in segs:
        r, c = line(int((x0 - lo[0]) / PX), int((y0 - lo[1]) / PX), int((x1 - lo[0]) / PX), int((y1 - lo[1]) / PX))
        g[r, c] = True
    return ndimage.binary_fill_holes(ndimage.binary_dilation(g, st, iterations=rad))


Z = [z for z, _ in layers]
g0 = raster(layers[0][1])
lab, n = ndimage.label(g0, structure=S8)
a0 = ndimage.sum(g0, lab, range(1, n + 1)) * PX * PX
print(f"{len(layers)} layers to z {Z[-1]:.2f} mm")
print(f"first layer: {n} island(s), {a0.sum():.0f} mm2 without brim; each: {sorted(np.round(a0, 1))}")
# follow islands upward.  run[i] for an island = (height of the thin run so far, min area, start z)
prev_lab, prev_run = None, {}
thin_cols, slender, counts = [], [], []
for k, (z, segs) in enumerate(layers):
    g = raster(segs)
    lab, n = ndimage.label(g, structure=S8)
    counts.append(n)
    areas = ndimage.sum(g, lab, range(1, n + 1)) * PX * PX
    dt = ndimage.distance_transform_edt(g) * PX
    wid = 2 * ndimage.maximum(dt, lab, range(1, n + 1))
    lh = z - (Z[k - 1] if k else 0.0)
    run = {}
    for i in range(1, n + 1):
        a = areas[i - 1]
        if a >= 6.0:
            continue
        m = lab == i
        h0, amin, wmin, z0 = 0.0, a, wid[i - 1], z - lh
        if prev_lab is not None:
            below = np.unique(prev_lab[m])
            below = below[below > 0]
            cands = [prev_run[b] for b in below if b in prev_run]
            if cands and len(below) == 1:
                h0, amin0, wmin0, z0 = cands[0]
                amin, wmin = min(a, amin0), min(wid[i - 1], wmin0)
        ii, jj = np.nonzero(m)
        run[i] = (h0 + lh, amin, wmin, z0)

        rec = (h0 + lh, amin, wmin, z0, lo[0] + ii.mean() * PX, lo[1] + jj.mean() * PX, max(a, 0))
        (thin_cols if amin < THIN else slender).append(rec)
    prev_run = {i: v for i, v in run.items()}
    prev_lab = lab


def tops(recs, key):
    """keep the tallest record per column (same start z and about the same place)"""
    best = {}
    for h, amin, wmin, z0, cx, cy, a in recs:
        k_ = (round(z0, 2), round(cx / 1.5), round(cy / 1.5))
        if k_ not in best or h > best[k_][0]:
            best[k_] = (h, amin, wmin, z0, cx, cy)
    return sorted(best.values(), key=key)


# a thin column counts only while it stays thin: recompute runs using thin islands only
bad = [t for t in tops([r for r in thin_cols if r[1] < THIN], key=lambda t: -t[0]) if t[0] > TALL]
print(f"thin columns (island under {THIN} mm2 for more than {TALL} mm of height): {len(bad)}")
for h, amin, wmin, z0, cx, cy in bad[:40]:
    print(f"   x {cx:6.1f} y {cy:6.1f}: from z {z0:.2f}, {h:.2f} mm tall, min section {amin:.2f} mm2, "
          f"narrow width {wmin:.2f} mm, height/width {h / max(wmin, 0.05):.1f}")
sl = [t for t in tops(slender + thin_cols, key=lambda t: -t[0] / max(t[2], 0.05)) if t[0] > TALL]
print(f"slender columns under 6 mm2 and over {TALL} mm tall, for information: {len(sl)}; worst height/width "
      + (f"{sl[0][0] / sl[0][2]:.1f} ({sl[0][0]:.1f} mm tall, {sl[0][2]:.2f} mm wide, min {sl[0][1]:.1f} mm2)" if sl else "-"))
zs = np.array(Z)
print("separate islands by height: " + ", ".join(f"{int(a)}-{int(a) + 1} mm: {max(c for c, z_ in zip(counts, Z) if a <= z_ < a + 1)}"
                                                for a in np.arange(0, np.ceil(zs.max())) if ((zs >= a) & (zs < a + 1)).any()))
sys.exit(1 if bad else 0)
