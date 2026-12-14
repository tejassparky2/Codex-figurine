"""q3 (owner "Hair colors still uncolored"): list SKIN regions on the sculpted hair clay of the adopted ChatGPT round-3
check (scripts/clay_follow_trial/trial2.py masks2_TAG_bride.npz: hair_mass | hair_strand, 30 mm head ball), whole
head; components >= MINA mm2 with position in the bride frame (u right, v up, n out) and the area-weighted crease.
usage: q3_hairlist.py IN.npz TAG [MINA]"""
import sys, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, '.'); import v8
src, tag = sys.argv[1], sys.argv[2]; MINA = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3
z = np.load(src); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]
m = np.load(f"../../../scripts/clay_follow_trial/masks2_{tag}_bride.npz")
idx = m["idx"]; hair = m["hair_mass"] | m["hair_strand"]
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
o, R, U, N, D = v8.frame("bride")
sel = idx[hair & (L[idx] == 0)]
out = {"src": src, "tag": tag, "hair_clay_mm2": round(float(A[idx[hair]].sum()), 2),
       "skin_on_hair_clay_mm2": round(float(A[sel].sum()), 3), "black_on_hair_clay_mm2": round(float(A[idx[hair & (L[idx] == 1)]].sum()), 2)}
if len(sel):
    M = coo_matrix((np.ones(3 * len(sel)), (np.repeat(np.arange(len(sel)), 3), F[sel].ravel())), shape=(len(sel), len(V))).tocsr()
    nc, cp = connected_components(M @ M.T, directed=False); ca = np.bincount(cp, A[sel], nc)
    c = V[F[sel]].mean(1) - o
    comps = []
    for i in np.argsort(-ca):
        if ca[i] < MINA: break
        k = cp == i; w = A[sel][k]; p = (c[k] * w[:, None]).sum(0) / w.sum()
        comps.append(dict(mm2=round(float(ca[i]), 3), u=round(float(p @ R), 2), v=round(float(p @ U), 2), n=round(float(p @ N), 2),
                          faces=int(k.sum())))
    out["components_ge_%.1f" % MINA] = comps
    out["n_small"] = int((ca < MINA).sum()); out["small_mm2"] = round(float(ca[ca < MINA].sum()), 3)
print(json.dumps(out, indent=1))
json.dump(out, open(f"work/port/q3_hairlist_{tag}.json", "w"), indent=1)
