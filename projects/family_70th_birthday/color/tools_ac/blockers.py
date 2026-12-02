"""Which surfaces block a straight insertion: for A fixed, B moving along d, the cells where B's far side passes A's
near side; reports, for both parts, the blocking faces' colours, positions and area (to decide which to trim).
usage: python blockers.py parts_dir A[,A2] B[,B2] dx dy dz"""
import sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parents[1]
D = H / sys.argv[1]
N = ["skin","black","white","lblue","silver","brown","red","gold","tan","pink"]
def load(names):
    Ps, Ls = [], []
    for n in names.split(","):
        z = np.load(D / f"{n}.npz"); V, F = z["v"].astype(float), z["f"].astype(np.int64)
        Ps.append(V[F].mean(1)); Ls.append(np.asarray(z["l"]).astype(int))
    return np.concatenate(Ps), np.concatenate(Ls)
A, LA = load(sys.argv[2]); B, LB = load(sys.argv[3])
d = np.array(list(map(float, sys.argv[4:7]))); d /= np.linalg.norm(d)
a = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
u = np.cross(d, a); u /= np.linalg.norm(u); v = np.cross(d, u)
cell = 0.25
lo = np.minimum(np.c_[A @ u, A @ v].min(0), np.c_[B @ u, B @ v].min(0)) - 1
def keys(P):
    k = np.floor((np.c_[P @ u, P @ v] - lo) / cell).astype(np.int64); return k[:, 0] * 1000000 + k[:, 1]
ka, kb = keys(A), keys(B); ta, tb = A @ d, B @ d
ua, ia = np.unique(ka, return_inverse=True); amin = np.full(len(ua), np.inf); np.minimum.at(amin, ia, ta)
ub, ib = np.unique(kb, return_inverse=True); bmax = np.full(len(ub), -np.inf); np.maximum.at(bmax, ib, tb)
com, xa, xb = np.intersect1d(ua, ub, return_indices=True)
pen = bmax[xb] - amin[xa]; bad = com[pen > 0.25]
pa = np.isin(ka, bad); pb = np.isin(kb, bad)
# blocking faces of A: those within (amin .. bmax) in their cell = A in front of B's far side
amin_f = dict(zip(com, amin[xa])); bmax_f = dict(zip(com, bmax[xb]))
selA = pa & (ta < np.array([bmax_f.get(k, -np.inf) for k in ka]) - 0.25)
selB = pb & (tb > np.array([amin_f.get(k, np.inf) for k in kb]) + 0.25)
for nm, P, L, s in (("A (fixed)", A, LA, selA), ("B (moving)", B, LB, selB)):
    if not s.any():
        print(nm, "none"); continue
    print(f"{nm}: {s.sum()} faces, colours", {N[k]: int(c) for k, c in zip(*np.unique(L[s], return_counts=True))},
          "bbox", P[s].min(0).round(1), P[s].max(0).round(1))
print(f"max overlap {pen.max():.2f} mm in {int((pen > 0.25).sum())} cells ({(pen > 0.25).sum() * cell * cell:.1f} mm2)")

# clusters of blocking cells (by B position), each with its max overlap and the colours on both sides
from scipy import ndimage as ndi
pc = dict(zip(com, pen))
kk = np.array(sorted(set(bad)))
ij = np.c_[kk // 1000000, kk % 1000000]
grid = np.zeros(ij.max(0) - ij.min(0) + 3, bool); o = ij.min(0) - 1
grid[ij[:, 0] - o[0], ij[:, 1] - o[1]] = True
lab, nlab = ndi.label(grid, structure=np.ones((3, 3)))
cl = lab[ij[:, 0] - o[0], ij[:, 1] - o[1]]
rows = []
for c in range(1, nlab + 1):
    ks = kk[cl == c]
    mp = max(pc[k] for k in ks)
    sa = selA & np.isin(ka, ks); sb = selB & np.isin(kb, ks)
    ca = {N[k]: int(n) for k, n in zip(*np.unique(LA[sa], return_counts=True))}
    cb = {N[k]: int(n) for k, n in zip(*np.unique(LB[sb], return_counts=True))}
    w = B[sb].mean(0) if sb.any() else A[sa].mean(0)
    rows.append((mp, len(ks) * cell * cell, w, ca, cb))
rows.sort(key=lambda r: -r[0])
for mp, ar, w, ca, cb in rows[:10]:
    print(f"  cluster max {mp:4.2f} mm, {ar:5.1f} mm2 at x {w[0]:6.1f} y {w[1]:5.1f} z {w[2]:5.1f}   fixed {ca}   moving {cb}")
