"""hair_edge_score sliver fix: skin component(s) <= MAXA mm2 within R mm of a reported spot (part-frame 'at'), -> black
(separate skin components only: the big forehead component is kept).  usage: m16_sliver.py IN OUT x,y,z [x,y,z ...]"""
import sys, json, os
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import m_common as mc
IN, OUT = sys.argv[1], sys.argv[2]; PTS = [np.array([float(t) for t in s.split(",")]) for s in sys.argv[3:]]
R = float(os.environ.get("R", 0.6)); MAXA = float(os.environ.get("MAXA", 0.15))
z, m = mc.load_m("groom", IN); v, F, L = z["v"], z["f"], z["l"].copy()
_, ar = mc.r6.normals(z["V"], F)
C = v[F].mean(1); info = []
for P in PTS:
    ball = np.linalg.norm(C - P, axis=1) < 2.5
    idx = np.flatnonzero(ball & (L == mc.SKIN))
    # face adjacency via shared edges inside idx
    e = np.sort(np.concatenate([F[idx][:, [0, 1]], F[idx][:, [1, 2]], F[idx][:, [2, 0]]]), 1)
    fi = np.tile(np.arange(len(idx)), 3)
    key = e[:, 0].astype(np.int64) * (int(F.max()) + 1) + e[:, 1]
    o = np.argsort(key); ks = key[o]; same = ks[1:] == ks[:-1]
    a_, b_ = fi[o][:-1][same], fi[o][1:][same]
    n, comp = connected_components(coo_matrix((np.ones(len(a_)), (a_, b_)), shape=(len(idx),) * 2), directed=False)
    near = np.linalg.norm(C[idx] - P, axis=1) < R
    for c in np.unique(comp[near]):
        sel = idx[comp == c]; A = float(ar[sel].sum())
        if A > MAXA:
            info.append(dict(at=P.tolist(), comp_mm2=round(A, 3), action="kept (too big)")); continue
        L[sel] = mc.BLACK; info.append(dict(at=P.tolist(), comp_mm2=round(A, 4), action="-> black"))
z["l"] = L; mc.save_m("groom", OUT, z, m)
print(json.dumps(info)); json.dump(info, open(mc.CHK / f"m16_sliver_{OUT}.json", "w"))
