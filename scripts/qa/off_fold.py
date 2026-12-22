"""off_fold.py MESH.npz [--pal ..] [--min 1.0] [--vis VIS.npz] [--sheet OUT.jpg] : every place where a colour edge runs over SMOOTH clay instead of a sculpted fold, or a colour patch is tiny.  (owner 2026-12-23, three
circles on Krishna: "Why this didn't got catched?" - the zoom sweep only draws, and the eye let small ones pass.)  Prints a numbered list; every row must be repaired or answered in writing before a file goes out."""
import argparse, sys, numpy as np
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / "scripts"), str(R / "scripts" / "qa")]
import npz_store  # noqa: F401
from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as CC
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("mesh"); ap.add_argument("--pal", default=""); ap.add_argument("--min", type=float, default=1.0); ap.add_argument("--fold", type=float, default=12); ap.add_argument("--near", type=float, default=.25); ap.add_argument("--patch", type=float, default=3.); ap.add_argument("--json"); a = ap.parse_args()
z = np.load(a.mesh); V, F, L = z["v"].astype(float), z["f"].astype(np.int64), z["l"].astype(int); C = V[F].mean(1); cr = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = np.linalg.norm(cr, axis=1); N = cr / np.maximum(ar, 1e-12)[:, None]; ar /= 2
e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); k = e[:, 0] * len(V) + e[:, 1]; o = np.argsort(k, kind="stable"); f = np.tile(np.arange(len(F)), 3)[o]; q = np.flatnonzero(k[o][1:] == k[o][:-1]); A, B, E = f[q], f[q + 1], e[o][q]
s = ((C[B] - C[A]) * N[A]).sum(1); ang = np.degrees(np.arccos(np.clip((N[A] * N[B]).sum(1), -1, 1))) * np.sign(s); big = (ar[A] > 1e-6) & (ar[B] > 1e-6); mid = (V[E[:, 0]] + V[E[:, 1]]) / 2; ln = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
fold = cKDTree(mid[big & (ang > a.fold)]); bd = np.flatnonzero(L[A] != L[B]); off = bd[fold.query(mid[bd], distance_upper_bound=a.near)[0] == np.inf]
g = cKDTree(mid[off]).query_pairs(.45, output_type="ndarray"); n, c = CC(coo_matrix((np.ones(len(g)), (g[:, 0], g[:, 1])), shape=(len(off),) * 2), directed=False); tot = np.bincount(c, ln[off], n); same = L[A] == L[B]; m, p = CC(coo_matrix((np.ones(same.sum()), (A[same], B[same])), shape=(len(F),) * 2), directed=False); pa = np.bincount(p, ar, m)
names = [x.split("=")[0] for x in a.pal.split(",")] if "=" in a.pal else [f"c{i}" for i in range(9)]; rows = []
for i in np.argsort(-tot):
    if tot[i] < a.min: break
    w = off[c == i]; pr = np.sort(np.c_[L[A[w]], L[B[w]]], 1); u, ct = np.unique(pr, axis=0, return_counts=True); b = u[ct.argmax()]; nn = N[A[w]].mean(0) + N[B[w]].mean(0); rows.append(("edge", round(float(tot[i]), 1), f"{names[b[0]]}/{names[b[1]]}", mid[w].mean(0).round(1).tolist(), [round(float(np.degrees(np.arctan2(-nn[0], -nn[1])))), round(float(np.degrees(np.arcsin(np.clip(nn[2] / max(np.linalg.norm(nn), 1e-9), -1, 1)))))]))
for i in np.flatnonzero((pa > .15) & (pa < a.patch)):
    w = np.flatnonzero(p == i); nn = (N[w] * ar[w, None]).sum(0); rows.append(("patch", round(float(pa[i]), 2), names[L[w[0]]], np.average(C[w], axis=0, weights=ar[w]).round(1).tolist(), [round(float(np.degrees(np.arctan2(-nn[0], -nn[1])))), round(float(np.degrees(np.arcsin(np.clip(nn[2] / max(np.linalg.norm(nn), 1e-9), -1, 1)))))]))
for i, r in enumerate(rows, 1): print(f"{i:3d} {r[0]:5s} {r[1]:6} {'mm ' if r[0] == 'edge' else 'mm2'} {r[2]:14s} at {r[3]} yaw,elev {r[4]}")
print(f"{len(rows)} places to look at; colour edge off the folds {ln[off].sum():.0f} of {ln[bd].sum():.0f} mm")
if a.json: import json; Path(a.json).write_text(json.dumps(rows))
