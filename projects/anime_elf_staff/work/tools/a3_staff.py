"""A3 staff by SHAPE (coordinator): orb = sphere fit on the largest red Tripo component at the top -> conforming cut on
|p - c| - R (the orb / bezel crease) -> orb red, everything else of the Tripo top (crescent, bezel/neck, collar section
with rings) gold; ribbon (kind 4) red; collar ring (kind 8, t 25.7-29.5) red; rod (kind 7) red; bottom tip (t < t_gold)
gold (plane cut already in a3_color).   in/out: staff_a3_col.npz"""
import sys, json, numpy as np
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from pipeline import conforming_cut as CC
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
z = np.load("staff_a3_col.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); K = z["kind"].astype(np.int64)
RGB, PAR = z["rgb"], z["parent"]
G = json.load(open("a2c_frame.json")); m, d = np.array(G["m"]), np.array(G["d"])
c = V[F].mean(1); t = (c - m) @ d
cand = (L == 5) & np.isin(K, [0, 1, 9]) & (t > 45)
E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); fi = np.tile(np.arange(len(F)), 3)
key = E[:, 0] * (len(V) + 1) + E[:, 1]; o = np.argsort(key, kind="stable"); k = key[o]; s_ = np.flatnonzero(k[1:] == k[:-1])
fa, fb = fi[o][s_], fi[o][s_ + 1]; same = cand[fa] & cand[fb]
nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))), directed=False)
comp = np.where(cand, comp, -1); big = np.bincount(comp[comp >= 0]).argmax()
P = V[np.unique(F[comp == big])]
A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1); sol = np.linalg.lstsq(A, b, rcond=None)[0]
ctr = sol[:3]; R = float(np.sqrt(sol[3] + ctr @ ctr)); res = np.abs(np.linalg.norm(P - ctr, axis=1) - R)
print("orb sphere c", ctr.round(3), "R %.3f" % R, "rms %.3f" % np.sqrt((res ** 2).mean()), "p95 %.3f" % np.percentile(res, 95))
dv = np.linalg.norm(V - ctr, axis=1) - (R - 0.12)       # cut just inside the sphere surface: the bezel crease
tv = (V - m) @ d
sv = np.where((dv < 1.5) & (tv > 40), dv, np.nan)
pid = np.arange(len(F)); V, F, arrs, ncut = CC.split(V, F, sv, [L, K, pid]); L, K, pid = arrs; RGB, PAR = RGB[pid], PAR[pid]
c = V[F].mean(1); t = (c - m) @ d; dvf = (np.linalg.norm(V - ctr, axis=1) - (R - 0.12))[F].mean(1)
top = np.isin(K, [0, 1, 2, 3, 9]) & (t > 29.5)
L[top] = 3                                               # crescent, bezel / neck, collar section with rings: gold
L[top & (dvf > 0) & (np.linalg.norm(c - ctr, axis=1) < R + 0.4)] = 5   # orb surface: red
L[K == 4] = 5; L[K == 1] = 5; L[K == 8] = 5;   # kind 1 = A1 ribbon strips (t 29.7-54)
L[(K == 7) & (t > G["t_gold"])] = 5
n_ = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = np.linalg.norm(n_, axis=1) / 2
print("cut faces", ncut, "faces", len(F), "red %.1f gold %.1f mm2" % (ar[L == 5].sum(), ar[L == 3].sum()))
for kk in np.unique(K):
    mm = K == kk; print(" kind", kk, {int(q): round(float(ar[mm & (L == q)].sum()), 1) for q in np.unique(L[mm])})
np.savez("staff_a3_col.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.int16), rgb=RGB, parent=PAR, kind=K.astype(np.int8))
json.dump(dict(orb_c=ctr.tolist(), orb_r=R, fit_rms=float(np.sqrt((res ** 2).mean())), cut=int(ncut), red=float(ar[L == 5].sum()), gold=float(ar[L == 3].sum())), open("a3_staff.json", "w"), indent=1)
