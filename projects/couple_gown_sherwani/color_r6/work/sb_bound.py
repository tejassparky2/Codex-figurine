"""front view of the sideburn: per row, the band's black run and the depth-continuous surface segment holding it
(the most black the front can show without painting a surface that is not joined to the band in that row).
usage: sb_bound.py part.npz X,Y,Z [yaw] [z0 z1]"""
import sys; sys.path.insert(0, ".")
import numpy as np, r6, hmap, snapview
a = sys.argv; d = r6.load(a[1]); seed = np.array([float(x) for x in a[2].split(",")])
yaw = float(a[3]) if len(a) > 3 else 0.0; z0, z1 = (float(a[4]), float(a[5])) if len(a) > 5 else (-1.8, 1.8)
V, F, L = d["v"], d["f"], d["l"]; ppm = 120; half = 2.5
pr = hmap.Proj(V, F, seed, snapview.view_dir(yaw), [0, 0, 1], half, ppm, r6.ball(V, F, seed, 2 * half))
lab = np.where(pr.ids >= 0, L[np.maximum(pr.ids, 0)], -1); B = lab == r6.BLACK; D = pr.D
sx, sy, _ = pr.pix(seed[None]); sx, sy = float(sx[0]), float(sy[0])
rows = []
for y in range(int(sy - z1 * ppm), int(sy - z0 * ppm) + 1):
    xs = np.flatnonzero(B[y])
    if not len(xs):
        continue
    runs = np.split(xs, np.flatnonzero(np.diff(xs) > 1) + 1)
    r = min(runs, key=lambda r: abs((r[0] + r[-1]) / 2 - sx))
    lo, hi = r[0], r[-1]
    while lo > 0 and np.isfinite(D[y, lo - 1]) and abs(D[y, lo - 1] - D[y, lo]) < 0.15: lo -= 1
    while hi < pr.W - 1 and np.isfinite(D[y, hi + 1]) and abs(D[y, hi + 1] - D[y, hi]) < 0.15: hi += 1
    jr = D[y, min(hi + 1, pr.W - 1)] - D[y, hi]; jl = D[y, max(lo - 1, 0)] - D[y, lo]
    zz = seed[2] + (sy - y) / ppm
    rows.append((zz, (r[-1] - r[0] + 1) / ppm, (hi - lo + 1) / ppm, (r[0] - lo) / ppm, (hi - r[-1]) / ppm, jl, jr))
R = np.array(rows)
print(f"{'z':>7} {'black':>6} {'segment':>7} {'skinL':>6} {'skinR':>6} {'jumpL':>6} {'jumpR':>6}")
for k in range(0, len(R), max(1, len(R) // 24)):
    print(" ".join(f"{v:7.2f}" for v in R[k]))
th = R[:, 1] < 0.44
print(f"rows {len(R)}; black < 0.44 in {th.mean()*100:.0f}%; of those the segment itself < 0.44 in "
      f"{(R[th, 2] < 0.44).mean()*100:.0f}%; median black {np.median(R[:,1]):.3f}, median segment {np.median(R[:,2]):.3f}")
