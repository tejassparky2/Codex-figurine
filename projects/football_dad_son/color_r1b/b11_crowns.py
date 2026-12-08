"""Owner 2026-12-08 19:07: "theeth dont look perfectly colored there are patches" (boy).  b10 (grow white across
non-crease edges) leaked onto the gums/lips: the clay has no crease there -> discarded.  Cause of the patches: b5 kept
white only within 1.0 mm behind the row front, and the arch curves back at the corners, so the end crowns came out half
skin.  Fix = whole CROWNS: split the mouth box into pieces along concave clay creases (> CREASE deg); a piece is a crown
when it is small (< AMAX mm2) and already partly white (>= FMIN of its area): paint it all white.  Pieces that leak into
the gum are big and are skipped.  Labels only.  usage: b11_crowns.py in.npz out.npz [CREASE=15] [AMAX=4] [FMIN=0.2]"""
import sys, json
import numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
CREASE = float(sys.argv[3]) if len(sys.argv) > 3 else 15.0
AMAX = float(sys.argv[4]) if len(sys.argv) > 4 else 4.0
FMIN = float(sys.argv[5]) if len(sys.argv) > 5 else 0.2
z = dict(np.load(sys.argv[1]))
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); L0 = L.copy()
C = V[F].mean(1)
N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = 0.5 * np.linalg.norm(N, axis=1); N /= np.maximum(2 * A, 1e-12)[:, None]
box = (C[:, 0] > 12.5) & (C[:, 0] < 26.5) & (C[:, 1] > -40) & (C[:, 1] < -25) & (C[:, 2] > 121.5) & (C[:, 2] < 129.5)
ids = np.nonzero(box)[0]; loc = -np.ones(len(F), np.int64); loc[ids] = np.arange(len(ids))
Fs = F[ids]
E = np.sort(np.concatenate([Fs[:, [0, 1]], Fs[:, [1, 2]], Fs[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(ids)), 3)
o = np.lexsort((E[:, 1], E[:, 0])); E = E[o]; fid = fid[o]
same = (E[1:] == E[:-1]).all(1); fa = ids[fid[:-1][same]]; fb = ids[fid[1:][same]]
ang = np.degrees(np.arccos(np.clip((N[fa] * N[fb]).sum(1), -1, 1)))
conc = (((C[fb] - C[fa]) * N[fa]).sum(1) > 0) | (((C[fa] - C[fb]) * N[fb]).sum(1) > 0)
ok = ~(conc & (ang > CREASE))
G = sp.coo_matrix((np.ones(ok.sum() * 2), (np.r_[loc[fa[ok]], loc[fb[ok]]], np.r_[loc[fb[ok]], loc[fa[ok]]])), shape=(len(ids),) * 2)
n, cc = connected_components(G, directed=False)
ar = np.bincount(cc, weights=A[ids], minlength=n)
wa = np.bincount(cc, weights=A[ids] * (L[ids] == 2), minlength=n)
frac = wa / np.maximum(ar, 1e-12)
crown = (ar < AMAX) & (frac >= FMIN) & (frac < 1.0) & ((L[ids] == 0) | (L[ids] == 2)).astype(float).__ge__(0).all()
pick = np.isin(cc, np.nonzero((ar < AMAX) & (frac >= FMIN) & (frac < 0.999))[0]) & (L[ids] == 0)
L[ids[pick]] = 2
rep = dict(pieces=int(n), crowns_filled=int(len(np.unique(cc[pick]))), skin_to_white_mm2=round(float(A[ids[pick]].sum()), 3),
           crease_deg=CREASE, amax=AMAX, fmin=FMIN,
           filled=[dict(area=round(float(ar[k]), 2), white_before=round(float(frac[k]), 2),
                        at=np.average(C[ids[cc == k]], axis=0, weights=A[ids[cc == k]]).round(2).tolist()) for k in np.unique(cc[pick])])
z["l"] = L.astype(z["l"].dtype)
np.savez_compressed(sys.argv[2], **z)
print(json.dumps(rep, indent=0))
