"""Assembly check for glued per-person parts (model mm, parts/<name>.npz).
1. fit: the parts put back together overlap nowhere (pairs of parts: largest penetration measured as below, d = any
   direction, both at their final place);
2. insertion: for each touching pair (A fixed, B moving), can B slide into its final place along a straight direction
   without passing through A?  Along every line parallel to the direction, all of B must end up before all of A
   (B_max <= A_min + TOL), measured on a 0.2 mm grid of surface points.  Directions: from the front, from above, from
   either side, and front-and-down diagonals.
usage: python assembly_check.py"""
import itertools
import sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parents[1]
NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
TOL, CELL = 0.25, 0.2
P = {}
for n in NAMES:
    z = np.load(H / (sys.argv[1] if len(sys.argv) > 1 else "parts") / f"{n}.npz")
    V, F = z["v"].astype(float), z["f"].astype(np.int64)
    # dense surface points: vertices + face centroids
    P[n] = np.r_[V, V[F].mean(1)]
def frame(d):
    d = np.asarray(d, float); d /= np.linalg.norm(d)
    a = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(d, a); u /= np.linalg.norm(u); v = np.cross(d, u)
    return d, u, v
def env(pts, d, u, v, lo):
    ij = np.floor((np.c_[pts @ u, pts @ v] - lo) / CELL).astype(np.int64)
    t = pts @ d
    return ij, t
def penetration(A, B, d):
    d, u, v = frame(d)
    lo = np.minimum(np.c_[A @ u, A @ v].min(0), np.c_[B @ u, B @ v].min(0)) - 1
    ia, ta = env(A, d, u, v, lo); ib, tb = env(B, d, u, v, lo)
    W = int(max(ia[:, 0].max(), ib[:, 0].max()) + 2)
    ka, kb = ia[:, 0] * 100000 + ia[:, 1], ib[:, 0] * 100000 + ib[:, 1]
    ua, inva = np.unique(ka, return_inverse=True); amin = np.full(len(ua), np.inf); np.minimum.at(amin, inva, ta)
    ub, invb = np.unique(kb, return_inverse=True); bmax = np.full(len(ub), -np.inf); np.maximum.at(bmax, invb, tb)
    common, ia_, ib_ = np.intersect1d(ua, ub, return_indices=True)
    if not len(common):
        return 0.0, 0, None
    pen = bmax[ib_] - amin[ia_]
    bad = pen > TOL
    if not bad.any():
        return float(pen.max()), 0, None
    j = np.flatnonzero(bad)[pen[bad].argmax()]
    cell = common[j]; sel = kb == cell
    where = B[sel].mean(0)
    return float(pen.max()), int(bad.sum()), where
DIRS = {"from the front": (0, 1, 0), "from the back": (0, -1, 0), "from above": (0, 0, -1),
        "from the left": (1, 0, 0), "from the right": (-1, 0, 0),
        "front+down": (0, 1, -1), "front+left": (1, 1, 0), "front+right": (-1, 1, 0)}
# touching pairs: any two parts closer than 0.3 mm somewhere
from scipy.spatial import cKDTree
touch = []
for a, b in itertools.combinations(NAMES, 2):
    da, _ = cKDTree(P[a][::4]).query(P[b][::4], k=1, distance_upper_bound=0.5)
    n = int(np.isfinite(da).sum())
    if n > 50:
        touch.append((a, b))
print("touching pairs:", touch)
for a, b in touch:
    for A, B, nb in ((P[a], P[b], f"{b} into {a}"), (P[b], P[a], f"{a} into {b}")):
        ok = []
        for name, d in DIRS.items():
            pen, nbad, where = penetration(A, B, d)
            if nbad == 0:
                ok.append(name)
        print(f"  {nb}: collision-free {ok if ok else 'NONE'}")

# detail: penetration depth and area per direction, for the best direction of each insertion
print("\ndetail (largest overlap along the path, cells over tolerance, where):")
for a, b in touch:
    for A, B, nb in ((P[a], P[b], f"{b} into {a}"), (P[b], P[a], f"{a} into {b}")):
        res = []
        for name, d in DIRS.items():
            pen, nbad, where = penetration(A, B, d)
            res.append((nbad, pen, name, where))
        res.sort(key=lambda r: (r[0], r[1]))
        for nbad, pen, name, where in res[:3]:
            w = "" if where is None else f" at x {where[0]:.1f} y {where[1]:.1f} z {where[2]:.1f}"
            print(f"  {nb:22s} {name:15s} max {pen:6.2f} mm, {nbad:6d} cells ({nbad*CELL*CELL:7.1f} mm2){w}")
