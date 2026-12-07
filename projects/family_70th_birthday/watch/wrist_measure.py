"""Measure mom's wrist glue seam (mom forearm cap <-> boy-part hand cap) and the arm cross-sections around it.
Writes wrist.npz: centre c, axis n (forearm -> hand), basis u, w, and 2-D section polylines at offsets t (mm)."""
import numpy as np
from pathlib import Path
from scipy import sparse
from scipy.sparse.csgraph import connected_components
P = Path(__file__).resolve().parents[1] / "color" / "parts"

def load(n):
    z = np.load(P / f"{n}.npz"); return z["v"].astype(float), z["f"].astype(np.int64), z["cap"].astype(bool), z["l"]

def comps(V, F, idx):
    sub = F[idx]
    m = sparse.coo_matrix((np.ones(sub.size), (np.repeat(np.arange(len(idx)), 3), sub.ravel())), shape=(len(idx), len(V))).tocsr()
    return connected_components(m @ m.T, directed=False)[1]

Vm, Fm, cm, lm = load("mom"); Vb, Fb, cb, lb = load("boy")
idx = np.flatnonzero(cm); lab = comps(Vm, Fm, idx)
best = None
for k in np.unique(lab):
    ii = idx[lab == k]; cz = Vm[Fm[ii]].mean(axis=(0, 1))
    a = Vm[Fm[ii]]; ar = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1).sum() / 2
    print(f"mom cap piece {k}: {len(ii)} faces, {ar:.1f} mm2, centre {np.round(cz, 2)}")
    if np.linalg.norm(cz - np.array([62.06, -14.21, 61.32])) < 2: best = (ii, cz, ar)
ii, c, ar = best
pts = Vm[np.unique(Fm[ii])]
_, s, vt = np.linalg.svd(pts - pts.mean(0)); n = vt[2]
# n from forearm (mom body side) to hand
mom_c = Vm.mean(0)
if np.dot(c - mom_c, n) < 0: n = -n
c = pts.mean(0)
print("wrist cap", round(ar, 1), "mm2, centre", np.round(c, 2), "axis n", np.round(n, 3), "flatness rms", round(s[2] / np.sqrt(len(pts)), 3))
d = np.abs((pts - c) @ n); print("cap vertices off the plane: max", round(d.max(), 3))
up = np.array([0, 0, 1.0]); u = up - n * up.dot(n); u /= np.linalg.norm(u); w = np.cross(n, u)
print("u (up-ish)", np.round(u, 3), "w", np.round(w, 3))
print("mom body centre", np.round(mom_c, 1), "-> body direction in (u,w):", np.round([(mom_c - c) @ u, (mom_c - c) @ w], 1))
# outer skin both parts (non-cap)
V = np.vstack([Vm, Vb]); F = np.vstack([Fm[~cm], Fb[~cb] + len(Vm)]); L = np.concatenate([lm[~cm], lb[~cb]])
near = np.linalg.norm(V[F].mean(1) - c, axis=1) < 9
F = F[near]; L = L[near]
secs = {}
for t in np.arange(-3, 3.01, 0.25):
    o = c + n * t; dd = (V - o) @ n; s3 = np.sign(dd[F])
    cross = (s3.min(1) < 0) & (s3.max(1) > 0)
    segs = []
    for f in F[cross]:
        q = []
        for a_, b_ in ((0, 1), (1, 2), (2, 0)):
            da, db = dd[f[a_]], dd[f[b_]]
            if (da < 0) != (db < 0):
                p = V[f[a_]] + (V[f[b_]] - V[f[a_]]) * (da / (da - db)); q.append([(p - c) @ u, (p - c) @ w])
        if len(q) == 2: segs.append(q)
    segs = np.array(segs)
    # keep only segments within 7 mm of the axis (the wrist, not the boy's shoulder)
    if len(segs): segs = segs[np.linalg.norm(segs.mean(1), axis=1) < 5]
    secs[round(t, 2)] = segs
    if len(segs):
        p = segs.reshape(-1, 2)
        print(f"t {t:+.2f}: {len(segs)} segs, u {p[:,0].min():+.2f}..{p[:,0].max():+.2f}, w {p[:,1].min():+.2f}..{p[:,1].max():+.2f}")
np.savez("wrist.npz", c=c, n=n, u=u, w=w, **{f"s{t:+.2f}": v for t, v in secs.items()})
