"""Floating check on the real G-code: draw every extrusion move of each layer on a 0.05 mm grid (0.42 mm wide), and
list each printed island that has no extrusion under it in the layer below.  This checks what the printer will
actually lay down (thin post tips that the slicer drops would show up here), not the mesh.
usage: python gcode_islands.py plate_1.gcode [min_area_mm2]
"""
import re
import sys

import numpy as np
from scipy import ndimage
from skimage.draw import line

PX, W = 0.05, 0.42
path = sys.argv[1]
amin = float(sys.argv[2]) if len(sys.argv) > 2 else 0.02
layers, cur, z = [], [], None
x = y = 0.0
rel_e = True
num = re.compile(r"([XYZE])(-?\d*\.?\d+)")
for ln in open(path, encoding="utf-8", errors="replace"):
    if ln.startswith("; Z_HEIGHT:") or ln.startswith(";Z:"):
        if cur:
            layers.append((z, cur))
        cur, z = [], float(ln.split(":")[1])
        continue
    if ln.startswith("M82"):
        rel_e = False
    if not (ln.startswith("G1 ") or ln.startswith("G0 ") or ln.startswith("G2 ") or ln.startswith("G3 ")):
        continue
    d = dict((k, float(v)) for k, v in num.findall(ln.split(";")[0]))
    nx, ny = d.get("X", x), d.get("Y", y)
    if d.get("E", 0) > 0 and z is not None and (nx != x or ny != y):
        cur.append((x, y, nx, ny))
    x, y = nx, ny
if cur:
    layers.append((z, cur))
allseg = np.array([s for _, c in layers for s in c])
lo = allseg[:, [0, 1]].min(0) - 1
hi = allseg[:, [0, 1]].max(0) + 1
shape = tuple(((hi - lo) / PX).astype(int) + 1)
rad = int(round(W / 2 / PX))
st = ndimage.generate_binary_structure(2, 1)


def raster(segs):
    g = np.zeros(shape, bool)
    for x0, y0, x1, y1 in segs:
        r, c = line(int((x0 - lo[0]) / PX), int((y0 - lo[1]) / PX), int((x1 - lo[0]) / PX), int((y1 - lo[1]) / PX))
        g[r, c] = True
    return ndimage.binary_dilation(g, st, iterations=rad)


prev, bad = None, []
for k, (zk, segs) in enumerate(layers):
    g = raster(segs)
    if prev is not None:
        lab, n = ndimage.label(g)
        under = ndimage.binary_dilation(prev, st, iterations=2)
        for i in range(1, n + 1):
            isl = lab == i
            a = isl.sum() * PX * PX
            if a >= amin and not (isl & under).any():
                ii, jj = np.nonzero(isl)
                bad.append((zk, lo[0] + ii.mean() * PX, lo[1] + jj.mean() * PX, a))
    prev = g
print(f"{len(layers)} layers; {len(bad)} printed island(s) with nothing under them (>= {amin} mm2)")
for zk, xx, yy, a in bad:
    print(f"   z={zk:.2f}  x={xx:.1f} y={yy:.1f}  {a:.2f} mm2")
