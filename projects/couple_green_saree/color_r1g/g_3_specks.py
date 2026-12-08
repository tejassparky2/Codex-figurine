"""r1f F3: specks in her eye + brow boxes only: connected same-label components (edge-connected, labels skin / black /
white) smaller than MAXA mm2 take the label they share the longest boundary with (repeat until none).  Single Tripo
triangles left by the conforming cut + ball filter (gate: 57 specks vs 25 in r1e).
usage: f3_specks.py in.npz out.npz      (env MAXA, default 0.02 mm2)"""
import sys, os, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "color_r1e"))
import r1e  # noqa
MAXA = float(os.environ.get("MAXA", 0.02))
z = r1e.load(sys.argv[1], "bride"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
cap = z["cap"].astype(bool)
o, eu, ev, en, _ = r1e.frame("bride")
C = V[F].mean(1); q = C - o; a, b, h = q @ eu, q @ ev, q @ en
A = r1e.areas(V, F)
box = (((np.abs(a) > 1.5) & (np.abs(a) < 7.6) & (b > -1.7) & (b < 1.7)) |
       ((np.abs(a) > 1.2) & (np.abs(a) < 7.6) & (b > 0.7) & (b < 3.7))) & (h > -4.0) & ~cap
e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fi = np.tile(np.arange(len(F)), 3)
key = np.minimum(e[:, 0], e[:, 1]) * len(V) + np.maximum(e[:, 0], e[:, 1])
o_ = np.argsort(key, kind="stable"); ks = key[o_]; same = ks[1:] == ks[:-1]
fa, fb = fi[o_][:-1][same], fi[o_][1:][same]
L0 = L.copy(); info = {"MAXA": MAXA, "passes": []}
for it in range(5):
    m = (L[fa] == L[fb]) & box[fa] & box[fb]
    n, cc = connected_components(coo_matrix((np.ones(m.sum()), (fa[m], fb[m])), shape=(len(F), len(F))), directed=False)
    ar = np.bincount(cc, A, n)
    # components fully inside the box (any face outside the box -> keep)
    outside = np.zeros(n, bool); outside[cc[~box]] = True
    small = (ar < MAXA) & ~outside
    cand = small[cc] & box & np.isin(L, [0, 1, 2])
    if not cand.any():
        break
    # boundary votes: for each small component, neighbour labels across its boundary edges
    bd = (cc[fa] != cc[fb])
    x = np.r_[fa[bd], fb[bd]]; y = np.r_[fb[bd], fa[bd]]
    k = cand[x]; x, y = x[k], y[k]
    votes = {}
    for c_, l_ in zip(cc[x], L[y]):
        votes.setdefault(c_, np.zeros(6))[l_] += 1
    nch = 0
    for c_, v in votes.items():
        f_ = np.flatnonzero(cc == c_) if False else None
        new = int(np.argmax(v))
        sel = (cc == c_)
        if new != L[sel][0]:
            L[sel] = new; nch += 1
    info["passes"].append({"small_components": int(len(votes)), "changed": nch})
    if nch == 0:
        break
chg = L != L0
info["changed_mm2"] = {f"{x_}->{y_}": round(float(A[chg & (L0 == x_) & (L == y_)].sum()), 4)
                       for x_ in range(6) for y_ in range(6) if x_ != y_ and (chg & (L0 == x_) & (L == y_)).any()}
info["changed_faces"] = int(chg.sum())
z["l"] = L.astype(np.int16)
r1e.save(sys.argv[2], z, "bride")
json.dump(info, open(sys.argv[2] + ".json", "w"), indent=1); print(json.dumps(info))
