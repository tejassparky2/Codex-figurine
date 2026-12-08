"""After b11_crowns: white spikes / skin notches one triangle ring wide along the teeth outline (lower row right end).
Morphological OPENING of white (erode K rings, dilate K rings within the old white) then opening of skin, inside the
teeth box only; vertex-ring neighbourhoods.  Labels only.  usage: b12_teeth_open.py in.npz out.npz [K=1]"""
import sys, json
import numpy as np, scipy.sparse as sp
K = int(sys.argv[3]) if len(sys.argv) > 3 else 1
z = dict(np.load(sys.argv[1]))
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy(); L0 = L.copy()
C = V[F].mean(1); A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
box = (C[:, 0] > 12.5) & (C[:, 0] < 26.5) & (C[:, 1] > -40) & (C[:, 1] < -25) & (C[:, 2] > 121.5) & (C[:, 2] < 129.5)
ids = np.nonzero(box)[0]; nf = len(F)
FV = sp.csr_matrix((np.ones(3 * nf), (np.repeat(np.arange(nf), 3), F.ravel())), shape=(nf, len(V)))
NB = (FV[ids] @ FV[ids].T).tocsr(); NB.data[:] = 1
deg = np.asarray(NB.sum(1)).ravel()
def opening(lab):
    m = (L[ids] == lab).astype(float); e = m.copy()
    for _ in range(K):
        e = ((NB @ e) >= deg - 0.5).astype(float) * e
    d = e.copy()
    for _ in range(K):
        d = np.minimum(((NB @ d) > 0).astype(float), m)
    return (m > 0) & (d == 0)
rep = {}
for lab, to, nm in ((2, 0, "white_spikes_to_skin"), (0, 2, "skin_notches_to_white")):
    drop = opening(lab)
    if lab == 0:            # only skin notches touching white (never the lips' own edge into the cavity)
        drop &= (NB @ (L[ids] == 2).astype(float)) > 0
    L[ids[drop]] = to; rep[nm] = round(float(A[ids[drop]].sum()), 3)
z["l"] = L.astype(z["l"].dtype); np.savez_compressed(sys.argv[2], **z)
rep["changed_mm2"] = round(float(A[L != L0].sum()), 3); print(json.dumps(rep))
