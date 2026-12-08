"""Owner 2026-12-08 19:07 (Orca close-ups of the boy's mouth): "theeth dont look perfectly colored there are patches".
Renders (check/teeth_owner.png): the last upper crown on the right is half skin, the left end of the lower row has a skin
crown, skin dips between some crowns.  Fix = white follows the TOOTH CLAY: grow white from the current teeth across
smooth or convex edges only (stop at the concave crease where crown meets lip / gum, > CREASE deg), within GROW mm of the
current white, inside the mouth box; then white pieces < 0.3 mm2 -> skin and skin pieces < 0.3 mm2 enclosed by white ->
white.  Labels only (same triangles, watertight).  usage: b10_teeth_fill.py in.npz out.npz [CREASE=18] [GROW=0.9]"""
import sys, json
import numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
CREASE = float(sys.argv[3]) if len(sys.argv) > 3 else 18.0
GROW = float(sys.argv[4]) if len(sys.argv) > 4 else 0.9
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
conc = ((C[fb] - C[fa]) * N[fa]).sum(1) > 0
crease = conc & (ang > CREASE)
ok = ~crease
G = sp.coo_matrix((np.ones(ok.sum() * 2), (np.r_[loc[fa[ok]], loc[fb[ok]]], np.r_[loc[fb[ok]], loc[fa[ok]]])), shape=(len(ids),) * 2).tocsr()
white0 = L[ids] == 2
d, _ = cKDTree(C[ids][white0]).query(C[ids])
cand = (L[ids] == 0) & (d < GROW)
cur = white0.copy()
for _ in range(60):                      # ring growth across non-crease edges, skin candidates only
    nxt = cand & ~cur & (G @ cur.astype(float) > 0)
    if not nxt.any():
        break
    cur |= nxt
grown = cur & ~white0
L[ids[grown]] = 2
# specks both ways
Ga = sp.coo_matrix((np.ones(len(fa) * 2), (np.r_[loc[fa], loc[fb]], np.r_[loc[fb], loc[fa]])), shape=(len(ids),) * 2).tocsr()
rep = {"grown_white_mm2": round(float(A[ids[grown]].sum()), 3)}
for lab, other, nm in ((2, 0, "white_specks_to_skin"), (0, 2, "skin_holes_to_white")):
    m = L[ids] == lab; sub = np.nonzero(m)[0]
    n, cc = connected_components(Ga[sub][:, sub], directed=False)
    ar = np.bincount(cc, weights=A[ids[sub]], minlength=n)
    small = sub[ar[cc] < 0.3]
    if lab == 0:   # only skin holes whose every neighbour is white or skin of the same hole
        keep = []
        for k in np.unique(cc[ar[cc] < 0.3]):
            mem = sub[cc == k]; nb = np.unique(Ga[mem].indices); nb = nb[~np.isin(nb, mem)]
            if len(nb) and (L[ids[nb]] == 2).all():
                keep.extend(mem.tolist())
        small = np.array(keep, np.int64)
    L[ids[small]] = other
    rep[nm] = round(float(A[ids[small]].sum()), 3) if len(small) else 0.0
z["l"] = L.astype(z["l"].dtype)
np.savez_compressed(sys.argv[2], **z)
rep["changed_mm2"] = round(float(A[L != L0].sum()), 3); rep["crease_deg"] = CREASE; rep["grow_mm"] = GROW
print(json.dumps(rep))
