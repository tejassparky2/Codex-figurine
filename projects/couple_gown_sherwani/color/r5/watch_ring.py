"""Paint the groom's watch rim gold (art: dark dial, light rim; white is not loaded at that height, gold is).
The rim is picked in the near face-on view (angle_views camera: target (42,-18,58), half 4, yaw -30, 400 px):
faces seen inside the annulus centre (102,118) px, radii 77..97 px, label black -> gold. Rendered at K x the size so
small faces are caught. A plane/circle fit in 3D failed (the rim is not planar: only a crescent or a broken ring).
usage: watch_ring.py part_in.npz part_out.npz [r0=77] [r1=97] [K=3]"""
import sys, numpy as np, rt
S = 130 / 150; DZ = -0.8667
a = sys.argv; z = dict(np.load(a[1])); r0 = float(a[3]) if len(a) > 3 else 77; r1 = float(a[4]) if len(a) > 4 else 97
K = int(a[5]) if len(a) > 5 else 3
v = (z["v"].astype(float) - [0, 0, DZ]) / S; F = z["f"]; L = z["l"].copy()
sc = rt.Scene(V=v, F=F, L=L); cam = rt.cam_at((42, -18, 58), 4, -30, 0, 400 * K)
ids = np.asarray(sc.R.ids(cam)).astype(np.int64); ids[ids >= len(F)] = -1
yy, xx = np.mgrid[0:400 * K, 0:400 * K] / K; rr = np.hypot(xx - 102, yy - 118)
fs = np.unique(ids[(rr > r0) & (rr < r1) & (ids >= 0)]); fs = fs[L[fs] == 1]
L[fs] = 3; z["l"] = L; A = 0.5 * np.linalg.norm(np.cross(v[F[fs, 1]] - v[F[fs, 0]], v[F[fs, 2]] - v[F[fs, 0]]), axis=1)
print("ring faces %d, %.2f mm2 at print" % (len(fs), A.sum() * S * S)); np.savez_compressed(a[2], **z)
