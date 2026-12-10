"""A5 speck check: colour islands (edge-connected faces of one label) < 0.5 mm2 per label, A4 vs A5, and where the new
ones are (eye window / cuff / button / other).  usage (cwd work/): a5_islands.py a4.npz a5.npz"""
import sys, json, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def islands(path):
    z = np.load(path); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); L[L == 5] = 3
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    E = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fid = np.tile(np.arange(len(F)), 3)
    E.sort(1); key = E[:, 0] * len(V) + E[:, 1]; o = np.argsort(key); k = key[o]; f = fid[o]
    same = k[1:] == k[:-1]; a, b = f[:-1][same], f[1:][same]; ok = L[a] == L[b]
    A = coo_matrix((np.ones(ok.sum()), (a[ok], b[ok])), shape=(len(F), len(F)))
    n, cl = connected_components(A, directed=False)
    car = np.bincount(cl, ar); cen = np.stack([np.bincount(cl, V[F].mean(1)[:, j] * ar) for j in range(3)], 1) / car[:, None]
    lab = np.zeros(n, np.int64); lab[cl] = L
    sm = np.flatnonzero(car < 0.5)
    return [[int(lab[i]), round(float(car[i]), 3), cen[i].round(1).tolist()] for i in sm]
r = {}
for tag, p in (("A4", sys.argv[1]), ("A5", sys.argv[2])):
    s = islands(p); r[tag] = dict(n=len(s), by_label={int(q): sum(1 for x in s if x[0] == q) for q in range(6)}, list=s)
    print(tag, r[tag]["n"], r[tag]["by_label"])
J = json.load(open("a3_color.json"))["face_frame"]; o = np.array(J["o"])
new = [x for x in r["A5"]["list"] if not any(np.linalg.norm(np.array(x[2]) - np.array(y[2])) < 0.3 and x[0] == y[0] for y in r["A4"]["list"])]
for x in new:
    x.append("eyes" if np.linalg.norm(np.array(x[2]) - o) < 22 else "other")
print("new small islands in A5:", len(new)); [print(" ", x) for x in new]
json.dump(dict(A4=r["A4"]["by_label"], A5=r["A5"]["by_label"], new=new), open("a5_islands.json", "w"), indent=1)
