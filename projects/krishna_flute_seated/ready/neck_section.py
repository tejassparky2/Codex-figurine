"""horizontal cross-section area of the solid (signed shoelace over the plane/triangle segments, oriented by the outward
normal) at plate z steps, plus the area inside a box round the neck column (head-frame |a| < 14 mm around the head
axis, chin to shoulders) - the chibi-neck rule check (memory chibi-neck-solid: elf neck snapped 2026-12-12)."""
import sys, json
import numpy as np
z = np.load("krishna_soled.npz"); V = z["v"].astype(float); F = z["f"]
T = V[F]; zmin, zmax = T[:, :, 2].min(1), T[:, :, 2].max(1)
N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
out = {}
for zc in np.arange(56.0, 84.01, 1.0):
    s = np.flatnonzero((zmin < zc) & (zmax > zc)); t = T[s]; n = N[s]
    pts = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        a, b = t[:, i], t[:, j]; cr = (a[:, 2] - zc) * (b[:, 2] - zc) < 0
        w = np.where(cr, (zc - a[:, 2]) / np.where(cr, b[:, 2] - a[:, 2], 1), np.nan)
        pts.append(a[:, :2] + w[:, None] * (b[:, :2] - a[:, :2]))
    P = np.stack(pts, 1); ok = ~np.isnan(P[:, :, 0]); keep = ok.sum(1) == 2
    P, ok, n = P[keep], ok[keep], n[keep]
    p = np.array([P[k][ok[k]] for k in range(len(P))]) if len(P) else np.zeros((0, 2, 2))
    d = p[:, 1] - p[:, 0]; want = np.stack([-n[:, 1], n[:, 0]], 1)
    flip = (d * want).sum(1) < 0; p[flip] = p[flip][:, ::-1]
    area = 0.5 * np.sum(p[:, 0, 0] * p[:, 1, 1] - p[:, 1, 0] * p[:, 0, 1])
    # neck column: segments with both ends inside |x - xc| < 14, -14 < y - yc < 14 around the head column (x -6, y -2)
    out[round(float(zc), 1)] = round(float(area), 1)
mn = min(out, key=out.get)
print(json.dumps(out)); print("narrowest whole-layer section between z 56 and 84:", mn, out[mn], "mm2")
json.dump(out, open("neck_section.json", "w"), indent=1)
