"""A4 owner circle: skin patches on the raised-arm SLEEVE next to the gold cuff -> white (sleeve). Skin components of
2-40 mm2 within 6 mm of the circled spot (1.5, -17.2, 78.5) (hand 451 mm2 and face/neck are far bigger and stay).
usage: a4_sleeve.py in.npz out.npz"""
import sys, json, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
IN, OUT = sys.argv[1], sys.argv[2]
z = dict(np.load(IN)); V = z["v"].astype(float); F = z["f"]; L = z["l"].astype(np.int16)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2; c = V[F].mean(1)
P0 = np.array([1.5, -17.2, 78.5]); ids = np.flatnonzero(L == 0); n = len(ids)
vf = coo_matrix((np.ones(3 * n), (F[ids].ravel(), np.repeat(np.arange(n), 3))), shape=(len(V), n)).tocsr()
_, cl = connected_components(vf.T @ vf, directed=False)
a = np.bincount(cl, ar[ids]); cen = np.stack([np.bincount(cl, c[ids, k] * ar[ids]) for k in range(3)], 1) / a[:, None]
pick = np.flatnonzero((a > 0.5) & (a < 40) & (np.linalg.norm(cen - P0, axis=1) < 6.0))
m = np.isin(cl, pick); L[ids[m]] = 2
info = dict(components=[dict(mm2=round(float(a[k]), 2), c=cen[k].round(1).tolist()) for k in pick], to_white_mm2=round(float(ar[ids[m]].sum()), 2))
z["l"] = L; np.savez(OUT, **z); json.dump(info, open("a4_sleeve.json", "w"), indent=1); print(info)
