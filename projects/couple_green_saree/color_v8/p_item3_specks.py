"""PORT round item 3: after k7 on the necklace top, whole tiny islands in the neck windows take their neighbours'
label (gold islands < GMAX mm2 left on the flat neck by the spill removal -> skin; skin islands < SMAX mm2 inside gold
-> gold).  Only gold<->skin, only the bride, only u -9.5..10.5 / v -20.5..-10 of the bride frame.  Whole islands
change, so no new edge is made.
usage: p_item3_specks.py IN.npz OUT.npz [GMAX 0.15] [SMAX 0.05]"""
import sys, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, '.'); import v8
IN, OUT = sys.argv[1:3]
GMAX = float(sys.argv[3]) if len(sys.argv) > 3 else 0.15
SMAX = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
z = dict(np.load(IN)); V = z['v'].astype(float); F = z['f'].astype(np.int64); L = z['l'].astype(np.int64).copy()
c = V[F].mean(1); A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
o, R, U, N, D = v8.frame('bride'); q = c - o; u, v = q @ R, q @ U
win = (z['person'] == 1) & (u > -9.5) & (u < 10.5) & (v > -20.5) & (v < -10.0)
E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); fid = np.tile(np.arange(len(F)), 3)
key = E[:, 0] * len(V) + E[:, 1]; oo = np.argsort(key); k = key[oo]; s = np.flatnonzero(k[1:] == k[:-1])
a, b = fid[oo][s], fid[oo][s + 1]
rep = []
for lab, other, amax in ((3, 0, GMAX), (0, 3, SMAX)):
    m = L == lab
    e = m[a] & m[b]
    g = coo_matrix((np.ones(e.sum()), (a[e], b[e])), shape=(len(F), len(F)))
    nc, cl = connected_components(g, directed=False)
    ar = np.bincount(cl[m], A[m], minlength=nc)
    inwin = np.bincount(cl[m], (~win[m]).astype(float), minlength=nc) == 0     # the whole island inside the window
    small = np.flatnonzero((ar < amax) & inwin & (np.bincount(cl[m], minlength=nc) > 0))
    sel = m & np.isin(cl, small)
    # neighbours of each island must all be `other`
    bd = (sel[a] != sel[b]); nb = np.where(sel[a[bd]], L[b[bd]], L[a[bd]]); isl = np.where(sel[a[bd]], cl[a[bd]], cl[b[bd]])
    bad = np.unique(isl[nb != other]); ok_isl = np.setdiff1d(small, bad)
    ch = m & np.isin(cl, ok_isl)
    L[ch] = other
    rep.append(dict(frm=lab, to=other, islands=int(len(ok_isl)), mm2=round(float(A[ch].sum()), 4)))
z['l'] = L.astype(np.uint8); np.savez(OUT, **z)
print(json.dumps(rep))
