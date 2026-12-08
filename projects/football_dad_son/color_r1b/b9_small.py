"""r1b "still open" items (owner 2026-12-08 circled the open list: "And what said you still open for this file").
Close-ups of the 7 failing object fixtures (check/fixtures7.png) showed three small real faults; labels only, same
triangles (watertight):
  1. boy teeth: a ~0.3 mm white sliver past the last upper crown (white pieces < 1.0 mm2 in the mouth box -> skin);
  2. dad lashes: tiny white wedges / black bumps at the lash ends (vertex-ring MODE filter, 2 iterations, ball 3.5 mm
     round each eye; the designed eye is allowed to change only by these specks);
  3. boy fringe: black slivers at one curl tip lying on the forehead (morphological OPENING of black, 2 rings, ball
     1.3 mm: black narrower than ~4 rings -> skin).
usage: b9_small.py in.npz out.npz"""
import sys, json
import numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
z = dict(np.load(sys.argv[1]))
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); L0 = L.copy()
C = V[F].mean(1); nf = len(F)
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
FV = sp.csr_matrix((np.ones(3 * nf), (np.repeat(np.arange(nf), 3), F.ravel())), shape=(nf, len(V)))
SKIN, BLACK, WHITE = 0, 1, 2
rep = {}


def nbrs(idx):
    return (FV[idx] @ FV.T).tocsr()


# 1. teeth slivers
box = (C[:, 0] > 13) & (C[:, 0] < 26) & (C[:, 1] > -40) & (C[:, 1] < -26) & (C[:, 2] > 121.5) & (C[:, 2] < 129.5)
w = np.nonzero(box & (L == WHITE))[0]
G = nbrs(w)[:, w]; n, cc = connected_components(G, directed=False)
ar = np.bincount(cc, weights=A[w], minlength=n)
small = ar[cc] < 1.0
L[w[small]] = SKIN
rep["teeth_pieces_mm2"] = sorted(np.round(ar, 2).tolist(), reverse=True); rep["teeth_removed_mm2"] = round(float(A[w[small]].sum()), 3)

# 2. dad lash ends: mode filter round each eye
for nm, c0 in (("eye_a", (-18.9, -33.35, 152.7)), ("eye_b", (-32.0, -29.9, 154.2))):
    idx = np.nonzero(np.linalg.norm(C - np.array(c0), axis=1) < 3.5)[0]
    nb = nbrs(idx); before = L[idx].copy()
    for _ in range(2):
        new = L[idx].copy()
        for k in range(len(idx)):
            cols = nb.indices[nb.indptr[k]:nb.indptr[k + 1]]
            new[k] = int(np.argmax(np.bincount(L[cols], weights=A[cols], minlength=5)))
        L[idx] = new
    rep[nm] = dict(changed=int((before != L[idx]).sum()), mm2=round(float(A[idx][before != L[idx]].sum()), 3))

# 3. curl-tip slivers: opening of black
idx = np.nonzero(np.linalg.norm(C - np.array([16.9, -37.0, 147.4]), axis=1) < 1.3)[0]
ring = np.nonzero(np.linalg.norm(C - np.array([16.9, -37.0, 147.4]), axis=1) < 2.5)[0]   # context for erosion
nb = nbrs(ring); pos = {f: k for k, f in enumerate(ring)}
blk = L[ring] == BLACK
er = blk.copy()
for _ in range(2):
    er = np.array([er[k] and all(er[pos[c]] if c in pos else (L[c] == BLACK) for c in nb.indices[nb.indptr[k]:nb.indptr[k + 1]]) for k in range(len(ring))])
op = er.copy()
for _ in range(2):
    op = np.array([op[k] or (blk[k] and any(op[pos[c]] for c in nb.indices[nb.indptr[k]:nb.indptr[k + 1]] if c in pos)) for k in range(len(ring))])
inball = np.isin(ring, idx)
drop = ring[blk & ~op & inball]
L[drop] = SKIN
rep["curl_tip_black_to_skin_mm2"] = round(float(A[drop].sum()), 3)
z["l"] = L.astype(z["l"].dtype)
np.savez_compressed(sys.argv[2], **z)
rep["total_changed_faces"] = int((L != L0).sum()); rep["total_changed_mm2"] = round(float(A[L != L0].sum()), 3)
print(json.dumps(rep, indent=1))
