"""v14_flakes.py IN OUT [maxarea=1.0] : round each eye (3D boxes below the brows), black pieces that are NOT the traced lash / iris (protect)
and smaller than maxarea mm2 go to skin: old lash-ridge flakes in the lid crease and a corner blob the front-view trace cannot see."""
import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = dict(np.load(sys.argv[1])); MAXA = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16); pr = z["protect"].astype(bool); C = V[F].mean(1)
BOX = {"R": (-42.5, -30.5, -40, -28, 118.0, 124.0), "L": (-31.5, -19.5, -38, -26, 120.0, 126.3)}
A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
for nm, (x0, x1, y0, y1, z0, z1) in BOX.items():
    inb = (C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 1] > y0) & (C[:, 1] < y1) & (C[:, 2] > z0) & (C[:, 2] < z1)
    P_ = 3.0; big = (C[:, 0] > x0 - P_) & (C[:, 0] < x1 + P_) & (C[:, 1] > y0 - P_) & (C[:, 1] < y1 + P_) & (C[:, 2] > z0 - P_) & (C[:, 2] < z1 + P_)
    sel = np.nonzero(big & (L == 1) & ~pr)[0]
    if not len(sel): continue
    # edges shared between selected faces
    loc = -np.ones(len(F), np.int64); loc[sel] = np.arange(len(sel))
    e = np.concatenate([F[sel][:, [0, 1]], F[sel][:, [1, 2]], F[sel][:, [2, 0]]]); e.sort(1); fi = np.tile(np.arange(len(sel)), 3)
    key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key); k2 = key[o]; same = np.nonzero(k2[1:] == k2[:-1])[0]
    a, b = fi[o][same], fi[o][same + 1]
    n, lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(len(sel),) * 2), directed=False)
    area = np.bincount(lab, A[sel], n)
    # a piece touching a protected lash/iris face through a vertex is a hidden lash wall: keep it
    pv = np.zeros(len(V), bool); pv[F[inb & pr & (L == 1)].ravel()] = True
    touch = np.bincount(lab, pv[F[sel]].any(1).astype(float), n) > 0
    # a piece reaching the box top is the brow: keep
    Q = 0.3; edge = ~((C[sel, 0] > x0 - P_ + Q) & (C[sel, 0] < x1 + P_ - Q) & (C[sel, 1] > y0 - P_ + Q) & (C[sel, 1] < y1 + P_ - Q) & (C[sel, 2] > z0 - P_ + Q) & (C[sel, 2] < z1 + P_ - Q))
    top = np.bincount(lab, edge.astype(float), n) > 0                     # piece cut by the search box (hair, brow beyond it): keep
    drop = (area < MAXA) & ~top
    m = sel[drop[lab]]; L[m] = 0
    print(nm, "black pieces", n, "-> skin", int(drop.sum()), "pieces,", round(float(A[m].sum()), 3), "mm2")
z["l"] = L; np.savez(sys.argv[2], **z)
