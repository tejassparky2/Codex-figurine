"""Gaps inside printed letters (owner 2026-12-11: base letters "had small gap and didn't printed well"): rasterise the
extrusion lines of one filament on each layer at their line width (0.05 mm px) and measure uncovered pixels ENCLOSED
by printed material (holes inside the strokes).  usage: gcode_letter_gaps.py plate_1.gcode TOOL [--width 0.42]"""
import re, sys, numpy as np
from scipy import ndimage
g, tool = sys.argv[1], int(sys.argv[2]); W = float(sys.argv[sys.argv.index("--width") + 1]) if "--width" in sys.argv else 0.42
px = 0.05; lh = 0.2; cur = None; z = 0.0; x = y = 0.0; segs = {}; feat = ""; e_rel = True
for line in open(g, errors="ignore"):
    if line.startswith("; FEATURE:") or line.startswith(";TYPE:"): feat = line.split(":", 1)[1].strip()
    m = re.match(r"T(\d+)\b", line)
    if m: cur = int(m.group(1))
    if line.startswith("; Z_HEIGHT:"): z = float(line.split(":")[1])
    if line.startswith("; LAYER_HEIGHT:"): lh = float(line.split(":")[1])
    if line.startswith(("G1", "G0", "G2", "G3")):
        mx = re.search(r"X([-\d.]+)", line); my = re.search(r"Y([-\d.]+)", line); me = re.search(r"E([-\d.]+)", line)
        nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
        if me and float(me.group(1)) > 0 and cur == tool and line.startswith("G1") and "Prime" not in feat and "Wipe" not in feat:
            segs.setdefault(round(z, 3), []).append((x, y, nx, ny, float(me.group(1)), lh))
        x, y = nx, ny
tot_gap = 0.0; rows = []
for zz in sorted(segs):
    S = np.array(segs[zz]); P2 = S[:, :4].reshape(-1, 2); lo = P2.min(0) - 1; hi = P2.max(0) + 1
    n = np.ceil((hi - lo) / px).astype(int) + 1; cov = np.zeros(n, bool)
    gx, gy = np.mgrid[0:n[0], 0:n[1]]
    area = np.pi * 0.875 ** 2
    for x0, y0, x1, y1, e, h in S:
        L = max(np.hypot(x1 - x0, y1 - y0), 1e-6)
        w = min(max(e * area / (L * h) if L > 0.05 else W, 0.1), 1.0)   # real line width from the extruded volume
        r = w / 2 / px; a = np.array([(x0 - lo[0]) / px, (y0 - lo[1]) / px]); b = np.array([(x1 - lo[0]) / px, (y1 - lo[1]) / px])
        i0, j0 = np.floor(np.minimum(a, b) - r - 1).astype(int); i1, j1 = np.ceil(np.maximum(a, b) + r + 1).astype(int)
        X = gx[i0:i1, j0:j1]; Y = gy[i0:i1, j0:j1]; d = b - a; ll = max(d @ d, 1e-9)
        t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / ll, 0, 1)
        cov[i0:i1, j0:j1] |= (X - a[0] - t * d[0]) ** 2 + (Y - a[1] - t * d[1]) ** 2 <= r * r
    holes = ndimage.binary_fill_holes(cov) & ~cov
    holes &= ~ndimage.binary_opening(holes, iterations=4)      # letter counters (o, e, a) are wide: keep only slivers < ~0.4 mm
    lab, nh = ndimage.label(holes); sizes = ndimage.sum(holes, lab, range(1, nh + 1)) * px * px if nh else np.array([])
    gap = sizes.sum(); tot_gap += gap
    rows.append((zz, cov.sum() * px * px, gap, int((sizes > 0.01).sum()) if nh else 0))
for zz, a, gp, k in rows: print(f"z {zz:6.2f}: printed {a:7.1f} mm2, enclosed gaps {gp:5.2f} mm2 in {k} spots")
print(f"TOTAL enclosed gaps {tot_gap:.2f} mm2 over {len(rows)} layers")
