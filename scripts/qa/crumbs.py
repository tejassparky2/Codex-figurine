"""crumbs.py MESH.npz [--min .5] : colour pieces smaller than --min mm2 (the print gate limit), open edges; one line each"""
import argparse, sys; from pathlib import Path; import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parents[1])]; import npz_store  # noqa
from scipy import sparse; from scipy.sparse.csgraph import connected_components as cc
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("mesh"); ap.add_argument("--min", type=float, default=.5); A = ap.parse_args()
z = np.load(A.mesh); v, f, l = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int); a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 2; c = v[f].mean(1)
E = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1); k = E[:, 0] * len(v) + E[:, 1]; o = np.argsort(k, kind="stable"); m = k[o][1:] == k[o][:-1]; t = np.tile(np.arange(len(f)), 3)[o]; x, y = t[:-1][m], t[1:][m]; s = l[x] == l[y]
n, g = cc(sparse.coo_matrix((np.ones(s.sum()), (x[s], y[s])), shape=(len(f),) * 2), directed=False); ar = np.bincount(g, a, n); first = np.unique(g, return_index=True)[1]; bad = np.flatnonzero(ar < A.min); _, q = np.unique(k, return_counts=True)
print(f"{A.mesh}: open edges {(q == 1).sum()}, colour pieces {n}, smaller than {A.min} mm2: {len(bad)} (dust under 0.02: {(ar < .02).sum()})")
for i in sorted(bad, key=lambda i: -ar[i])[:15]: print(f"  {ar[i]:.2f} mm2 colour {l[first[i]]} at {np.round(c[first[i]], 1).tolist()}")
