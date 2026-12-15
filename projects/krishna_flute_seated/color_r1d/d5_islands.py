"""r1d: small paint islands (< MAXA mm2, one host label all round) per (island label, host label), before / after.
python d5_islands.py MESH [--fix OUT --pairs yellow:gold,gold:black]  (fix = island takes its host label)"""
import sys, json, argparse
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, meshops
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
N = ["skin", "black", "white", "gold", "yellow", "green"]
ap = argparse.ArgumentParser(); ap.add_argument("mesh"); ap.add_argument("--fix"); ap.add_argument("--pairs", default="")
ap.add_argument("--maxa", type=float, default=0.3); a = ap.parse_args()
z, V, F, L = r.load(a.mesh); A = r.job.areas(V, F)
fa, fb, _ = meshops.face_adjacency(F, len(V))
same = L[fa] == L[fb]
nc, cp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F),) * 2), directed=False)
ca = np.bincount(cp, A, nc)
d = ~same
# host labels per component: set of labels across its border
pairs = np.unique(np.r_[np.c_[cp[fa[d]], L[fb[d]]], np.c_[cp[fb[d]], L[fa[d]]]], axis=0)
nh = np.bincount(pairs[:, 0], minlength=nc); host = np.full(nc, -1); host[pairs[:, 0]] = pairs[:, 1]
lab = np.zeros(nc, int); lab[cp] = L
isl = (ca < a.maxa) & (nh == 1)
out = {}
for k in np.flatnonzero(isl):
    key = f"{N[lab[k]]}_in_{N[host[k]]}"; o = out.setdefault(key, [0, 0.0]); o[0] += 1; o[1] += float(ca[k])
out = {k: [v[0], round(v[1], 3)] for k, v in sorted(out.items(), key=lambda t: -t[1][0])}
print(json.dumps(out))
if a.fix:
    want = [tuple(N.index(x) for x in p.split(":")) for p in a.pairs.split(",") if p]
    ch = np.zeros(len(F), bool)
    for (i, h) in want:
        ks = np.flatnonzero(isl & (lab == i) & (host == h)); m = np.isin(cp, ks); L[m] = h; ch |= m
    z["l"] = L.astype(np.uint8); np.savez(a.fix, **z)
    print("fixed", int(ch.sum()), "faces", round(float(A[ch].sum()), 3), "mm2 ->", a.fix)
