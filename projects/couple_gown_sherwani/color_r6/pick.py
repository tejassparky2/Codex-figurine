"""Pick a fixture point from the data: where the BEFORE part has colour `col` and the AFTER part has (almost) none of it
within r (kind not), or the reverse (kind colour: AFTER has it, BEFORE lacks it).  Judged faces = those turned to
view_dir (normal . view_dir < 0.2), the same rule as pipeline/fixtures.py.
usage: pick.py before.npz after.npz X Y Z SEARCH r col [not|colour]"""
import sys
import numpy as np
from scipy.spatial import cKDTree
import r6

NAMES = {"skin": 0, "black": 1, "white": 2, "gold": 3, "purple": 4}


def shares(d, P, r, lab, view=(0, 1, 0), cen_r=None):
    V, F, L = d["v"], d["f"], d["l"]
    C = V[F].mean(1); N, A = r6.normals(V, F)
    m = np.linalg.norm(C - cen_r[0], axis=1) < cen_r[1] + r + 0.1
    idx = np.flatnonzero(m & ((N @ np.asarray(view, float)) < 0.2))
    t = cKDTree(C[idx])
    out = []
    for p in P:
        j = idx[t.query_ball_point(p, r)]
        a = A[j].sum()
        out.append((A[j][L[j] == lab].sum(), a))
    return np.array(out)


if __name__ == "__main__":
    a = sys.argv
    db, da = r6.load(a[1]), r6.load(a[2])
    c = np.array([float(x) for x in a[3:6]]); S, r = float(a[6]), float(a[7]); lab = NAMES[a[8]]
    kind = a[9] if len(a) > 9 else "not"
    src, other = (db, da) if kind == "not" else (da, db)
    V, F, L = src["v"], src["f"], src["l"]; C = V[F].mean(1); N, _ = r6.normals(V, F)
    cand = np.flatnonzero((np.linalg.norm(C - c, axis=1) < S) & (L == lab) & ((N @ [0, 1, 0]) < 0.2))
    P = C[cand[:: max(1, len(cand) // 1500)]]
    sb = shares(db, P, r, lab, cen_r=(c, S)); sa = shares(da, P, r, lab, cen_r=(c, S))
    if kind == "not":
        score = sb[:, 0] - 20 * sa[:, 0]; ok = sa[:, 0] <= 0.02
    else:
        fa = sa[:, 0] / np.maximum(sa[:, 1], 1e-9); fb = sb[:, 0] / np.maximum(sb[:, 1], 1e-9)
        score = -fb + (fa >= 0.97) * 10; ok = fa >= 0.97
    o = np.argsort(-score)[:5]
    for i in o:
        print(np.round(P[i], 3).tolist(), "before", np.round(sb[i], 3).tolist(), "after", np.round(sa[i], 3).tolist(), "ok", ok[i])
