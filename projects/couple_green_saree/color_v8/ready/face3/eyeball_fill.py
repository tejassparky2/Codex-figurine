"""face3: eye corners (owner circles 2026-12-15).  The clay eyeball is a sphere; skin-labelled faces that lie ON that
sphere (inside the lids) at the corners are eyeball left in skin.  Fit a sphere to each eye's white faces, take skin
faces within TOL mm of it with a radial normal, grown from the eye's own white/black faces, and paint them white.
usage: eyeball_fill.py in.npz out.npz [TOL] [--dbg]"""
import sys
from pathlib import Path
import numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); import v8
a = [x for x in sys.argv[1:] if not x.startswith("--")]; DBG = "--dbg" in sys.argv
TOL = float(a[2]) if len(a) > 2 else 0.06
z = dict(np.load(a[0])); V = z["v"]; F = z["f"]; L = z["l"].copy(); PROT = z.get("protect", np.zeros(len(L), bool))
C = V[F].mean(1); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); ar = np.linalg.norm(fn, axis=1) / 2
nu = fn / np.maximum(2 * ar, 1e-12)[:, None]
hd = v8.heads()["bride"]
E = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1).reshape(-1, 2), 1); fid = np.repeat(np.arange(len(F)), 3)
key = E[:, 0] * len(V) + E[:, 1]; o = np.argsort(key); ks = key[o]; s = np.where(ks[1:] == ks[:-1])[0]
fa = fid[o][s]; fb = fid[o][s + 1]
L2 = L.copy(); tot = 0
for eye in ("eye_l", "eye_r"):
    ic = np.asarray(hd[eye]["iris"]); win = np.linalg.norm(C - ic, axis=1) < 3.2
    w = win & (L == 2)
    X = C[w]; A = np.c_[2 * X, np.ones(len(X))]; b = (X ** 2).sum(1)
    sol, *_ = np.linalg.lstsq(A, b, rcond=None); cen = sol[:3]; r = np.sqrt(sol[3] + cen @ cen)
    res = np.abs(np.linalg.norm(X - cen, axis=1) - r)
    dist = np.linalg.norm(C - cen, axis=1); rad = (C - cen) / np.maximum(dist, 1e-9)[:, None]
    on = win & (np.abs(dist - r) < TOL) & ((nu * rad).sum(1) > 0.7)
    cand = on & (L == 0) & ~PROT
    grow = cand | (win & ((L == 1) | (L == 2)) & on)
    m = grow[fa] & grow[fb]
    G = sp.coo_matrix((np.ones(m.sum()), (fa[m], fb[m])), shape=(len(F), len(F)))
    nc, cc = connected_components(G, directed=False)
    seedc = np.unique(cc[win & (L == 2) & grow])
    pick = cand & np.isin(cc, seedc)
    L2[pick] = 4 if DBG else 2; tot += ar[pick].sum()
    print("%s sphere r %.3f mm (fit residual median %.3f, p90 %.3f); eyeball skin -> white %d faces %.3f mm2" % (eye, r, np.median(res), np.percentile(res, 90), pick.sum(), ar[pick].sum()))
z["l"] = L2; np.savez(a[1], **z)
