"""Owner 2026-12-08 19:26 (Orca, boy's mouth from below): "theeth not colored properly and why inside has white", then
"trace the clay geometry and color".  Teeth colour = the tooth CLAY only:
  1. white pieces deep inside the mouth (area-weighted mean y > YIN, i.e. > ~3 mm behind the front crowns; here one
     22.1 mm2 strip at y -31.5..-28.2) -> skin: inside the mouth is skin (RULES 4.3, no white/black inside);
  2. front crowns traced on the clay: split the mouth box along concave clay creases (> CREASE deg); every piece in the
     front arc (mean y < YIN) that is small (< AMAX mm2) and touches the teeth (>= FMIN white) is painted ALL white;
  3. one-ring opening both ways on white|skin (spikes / notches).
Labels only (same triangles, watertight).  usage: b13_teeth_clay.py in.npz out.npz"""
import sys, json
import numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
CREASE, AMAX, FMIN, YIN = 15.0, 4.0, 0.05, -32.5
z = dict(np.load(sys.argv[1]))
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); L0 = L.copy()
C = V[F].mean(1)
N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = 0.5 * np.linalg.norm(N, axis=1); N /= np.maximum(2 * A, 1e-12)[:, None]
box = (C[:, 0] > 12.5) & (C[:, 0] < 26.5) & (C[:, 1] > -40) & (C[:, 1] < -25) & (C[:, 2] > 121.5) & (C[:, 2] < 129.5)
ids = np.nonzero(box)[0]; loc = -np.ones(len(F), np.int64); loc[ids] = np.arange(len(ids)); nf = len(F)
FV = sp.csr_matrix((np.ones(3 * nf), (np.repeat(np.arange(nf), 3), F.ravel())), shape=(nf, len(V)))
NB = (FV[ids] @ FV[ids].T).tocsr(); NB.data[:] = 1
rep = {}
# 1. inner white -> skin
w = np.nonzero(L[ids] == 2)[0]
n, cc = connected_components(NB[w][:, w], directed=False)
ar = np.bincount(cc, weights=A[ids[w]], minlength=n); my = np.bincount(cc, weights=A[ids[w]] * C[ids[w], 1], minlength=n) / np.maximum(ar, 1e-12)
inner = w[np.isin(cc, np.nonzero(my > YIN)[0])]
L[ids[inner]] = 0
rep["inner_white_to_skin_mm2"] = round(float(A[ids[inner]].sum()), 2)
# 2. crowns by clay creases (edge adjacency without concave creases)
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
fr = np.bincount(cc, weights=A[ids] * (L[ids] == 2), minlength=n) / np.maximum(ar, 1e-12)
my = np.bincount(cc, weights=A[ids] * C[ids, 1], minlength=n) / np.maximum(ar, 1e-12)
good = np.nonzero((ar < AMAX) & (fr >= FMIN) & (fr < 0.999) & (my < YIN))[0]
pick = np.isin(cc, good) & (L[ids] == 0)
L[ids[pick]] = 2
rep["crowns_filled"] = int(len(good)); rep["crown_skin_to_white_mm2"] = round(float(A[ids[pick]].sum()), 2)
# 3. opening both ways
deg = np.asarray(NB.sum(1)).ravel()
for lab, to, nm in ((2, 0, "white_spikes_to_skin"), (0, 2, "skin_notches_to_white")):
    m = (L[ids] == lab).astype(float); e = ((NB @ m) >= deg - 0.5) * m; d = np.minimum((NB @ e) > 0, m > 0)
    drop = (m > 0) & ~d
    if lab == 0:
        drop &= (NB @ (L[ids] == 2).astype(float)) > 0
    L[ids[drop]] = to; rep[nm] = round(float(A[ids[drop]].sum()), 3)
z["l"] = L.astype(z["l"].dtype); np.savez_compressed(sys.argv[2], **z)
w = np.nonzero(L[ids] == 2)[0]; n, cc = connected_components(NB[w][:, w], directed=False)
rep["white_pieces_after_mm2"] = sorted(np.round(np.bincount(cc, weights=A[ids[w]]), 2).tolist(), reverse=True)[:6]
rep["changed_mm2"] = round(float(A[L != L0].sum()), 2); print(json.dumps(rep))
