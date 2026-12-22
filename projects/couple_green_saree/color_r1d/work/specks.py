"""list / merge label pieces smaller than MAX mm2 (merge into the neighbour label sharing most edges), skipping prot.
usage: specks.py in.npz prot.npy MAX [out.npz]"""
import sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = dict(np.load(sys.argv[1])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
prot = np.load(sys.argv[2]).astype(bool); MAX = float(sys.argv[3])
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
e = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), 1)
fid = np.repeat(np.arange(len(F)), 3); key = e[:, 0] * (len(V) + 1) + e[:, 1]; o = np.argsort(key); ks = key[o]
same = ks[1:] == ks[:-1]; fa = fid[o][:-1][same]; fb = fid[o][1:][same]
for it in range(3):
    sl = L[fa] == L[fb]
    n, lab = connected_components(coo_matrix((np.ones(sl.sum()), (fa[sl], fb[sl])), shape=(len(F), len(F))), directed=False)
    ar = np.bincount(lab, A); pr = np.bincount(lab, prot.astype(float)) > 0
    small = (ar < MAX) & ~pr
    sf = small[lab]
    if not sf.any(): break
    # neighbour label votes
    d = L[fa] != L[fb]
    votes = {}
    x = np.r_[fa[d], fb[d]]; y = np.r_[L[fb[d]], L[fa[d]]]; w = np.r_[np.ones(d.sum()), np.ones(d.sum())]
    k = sf[x]; x, y = x[k], y[k]
    cnt = coo_matrix((np.ones(len(x)), (lab[x], y)), shape=(n, 8)).toarray()
    newl = cnt.argmax(1)
    chg = sf & (cnt[lab].sum(1) > 0)
    C = V[F].mean(1)
    print(f"round {it}: {small.sum()} pieces < {MAX} mm2, {chg.sum()} faces; first at", [C[np.flatnonzero(lab == q)[0]].round(1).tolist() for q in np.flatnonzero(small)[:8]])
    L[chg] = newl[lab[chg]]
if len(sys.argv) > 4:
    z["l"] = L.astype(np.int16); np.savez(sys.argv[4], **z); print("wrote", sys.argv[4])
