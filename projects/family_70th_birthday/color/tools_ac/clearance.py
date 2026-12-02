"""Build assembly clearance into the parts: for a straight insertion (A fixed, B moving along d), every surface point
of B that would pass through A on the way in is pushed back along -d by the overlap + GAP, but ONLY where B lies
within CONTACT mm of A at its final place (hidden glue/contact zones); if B there is not a contact surface, A's
contact surface is pushed forward instead.  Visible surfaces are never moved; anything left is reported.
usage: python clearance.py parts_dir A[,A2] B[,B2] dx dy dz"""
import sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parents[1]
D = H / sys.argv[1]
GAP, CONTACT, CELL, MAXPUSH = 0.15, 2.0, 0.25, 3.0
names_a, names_b = sys.argv[2].split(","), sys.argv[3].split(",")
d = np.array(list(map(float, sys.argv[4:7]))); d /= np.linalg.norm(d)
parts = {n: dict(np.load(D / f"{n}.npz")) for n in names_a + names_b}
a_ = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
u = np.cross(d, a_); u /= np.linalg.norm(u); v = np.cross(d, u)
def samples(names):
    """sample points = vertices + face centroids + edge midpoints; each maps to vertex ids (to push)."""
    out = []
    for n in names:
        V = parts[n]["v"].astype(float); F = parts[n]["f"].astype(np.int64)
        pts = [V, V[F].mean(1), (V[F[:, 0]] + V[F[:, 1]]) / 2, (V[F[:, 1]] + V[F[:, 2]]) / 2, (V[F[:, 2]] + V[F[:, 0]]) / 2]
        own = [np.arange(len(V))[:, None].repeat(3, 1), F, F[:, [0, 1, 1]], F[:, [1, 2, 2]], F[:, [2, 0, 0]]]
        out.append((n, np.concatenate(pts), np.concatenate(own)))
    return out
def cells(P, lo):
    k = np.floor((np.c_[P @ u, P @ v] - lo) / CELL).astype(np.int64); return k[:, 0] * 1000000 + k[:, 1]
for it in range(6):
    SA, SB = samples(names_a), samples(names_b)
    A = np.concatenate([x[1] for x in SA]); B = np.concatenate([x[1] for x in SB])
    lo = np.minimum(np.c_[A @ u, A @ v].min(0), np.c_[B @ u, B @ v].min(0)) - 2
    ka, kb = cells(A, lo), cells(B, lo); ta, tb = A @ d, B @ d
    ua, ia = np.unique(ka, return_inverse=True); amin = np.full(len(ua), np.inf); np.minimum.at(amin, ia, ta)
    ub, ib = np.unique(kb, return_inverse=True); bmax = np.full(len(ub), -np.inf); np.maximum.at(bmax, ib, tb)
    com, xa, xb = np.intersect1d(ua, ub, return_indices=True)
    pen = bmax[xb] - amin[xa]
    badk = com[pen > GAP * 0.5]
    print(f"round {it}: max overlap {pen.max():.2f} mm in {(pen > 0.25).sum()} cells ({(pen > 0.25).sum() * CELL * CELL:.1f} mm2)")
    if not (pen > 0.1).any():
        break
    amin_c = dict(zip(com, amin[xa]))
    vtree_a = cKDTree(np.concatenate([parts[n]["v"].astype(float) for n in names_a]))
    near_b = vtree_a.query(B, k=1, distance_upper_bound=CONTACT)[0] <= CONTACT
    inb = np.isin(kb, badk)
    amin_v = np.array([amin_c.get(k, np.inf) for k in kb[inb]])
    need = np.zeros(len(B)); need[inb] = np.clip(tb[inb] - (amin_v - GAP), 0, MAXPUSH)
    vis = int(((need > 0) & ~near_b).sum()); need[~near_b] = 0
    off = 0; tot = 0
    for n, pts, own in SB:
        nb_ = need[off:off + len(pts)]; off += len(pts)
        vneed = np.zeros(len(parts[n]["v"]))
        for j in range(3):
            np.maximum.at(vneed, own[:, j], nb_)
        parts[n]["v"] = (parts[n]["v"].astype(float) - vneed[:, None] * d[None]).astype(parts[n]["v"].dtype)
        tot += int((vneed > 0).sum())
    print(f"   pushed back {tot} vertices of {'+'.join(names_b)} (max {need.max():.2f} mm); visible blockers left: {vis} samples")
for n, z in parts.items():
    np.savez(D / f"{n}.npz", **z)
