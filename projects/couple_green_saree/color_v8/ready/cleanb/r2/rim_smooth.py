"""Taubin-smooth ONLY the serrated sleeve/pallu rim at the left shoulder (geometry; labels, faces and topology kept).
Rim = crease edges (> 40 deg) within 0.8 mm of the gold piping in BOX; band = vertices within BAND mm of the rim
vertices.  Taubin lambda 0.5 / mu -0.53, K iterations, neighbours outside the band fixed, every vertex clamped to
<= CLAMP mm from where it was.  Prints the rim wave (deviation of the binned rim line from a 1.2 mm-sigma smooth) before
and after.  usage: rim_smooth.py in.npz out.npz K BAND CLAMP"""
import sys
import numpy as np
from scipy.sparse import csr_matrix, diags
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
src, dst, K, BAND, CLAMP = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
BOX = [-9, 1, -12, 4, 141, 159]
z = dict(np.load(src)); V0 = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; C = V0[F].mean(1)
inb = lambda P: (P[:, 0] > BOX[0]) & (P[:, 0] < BOX[1]) & (P[:, 1] > BOX[2]) & (P[:, 1] < BOX[3]) & (P[:, 2] > BOX[4]) & (P[:, 2] < BOX[5])
fi = np.flatnonzero(inb(C))
gold = C[fi[L[fi] == 3]]
N = np.cross(V0[F[fi, 1]] - V0[F[fi, 0]], V0[F[fi, 2]] - V0[F[fi, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-15)[:, None]
e = np.r_[F[fi][:, [0, 1]], F[fi][:, [1, 2]], F[fi][:, [2, 0]]]; es = np.sort(e, 1); fl = np.tile(np.arange(len(fi)), 3)
key = es[:, 0] * len(V0) + es[:, 1]; o = np.argsort(key, kind="stable"); ks = key[o]; s = ks[1:] == ks[:-1]
fa, fb = fl[o[:-1][s]], fl[o[1:][s]]; E = es[o[:-1][s]]
dih = np.degrees(np.arccos(np.clip((N[fa] * N[fb]).sum(1), -1, 1)))
M = (V0[E[:, 0]] + V0[E[:, 1]]) / 2
d, _ = cKDTree(gold).query(M); rimE = E[(dih > 40) & (d < 0.8)]
rimv = np.unique(rimE.ravel())
vin = np.flatnonzero(inb(V0))
db, _ = cKDTree(V0[rimv]).query(V0[vin]); band = vin[db <= BAND]
print("rim edges %d, rim vertices %d, band vertices %d" % (len(rimE), len(rimv), len(band)))
def wave(V):
    Q = V[rimv]; c0 = Q.mean(0); _, _, Vt = np.linalg.svd(Q - c0, full_matrices=False); ax = Vt[0]
    t = (Q - c0) @ ax; o = np.argsort(t); t = t[o]; Q = Q[o]
    bins = np.arange(t.min(), t.max(), 0.1); idx = np.digitize(t, bins)
    cl = np.array([Q[idx == k].mean(0) for k in np.unique(idx)])
    sm = np.stack([gaussian_filter1d(cl[:, k], 12, mode="nearest") for k in range(3)], 1)
    dv = np.linalg.norm(cl - sm, axis=1); return np.median(dv), np.percentile(dv, 95), dv.max()
print("rim wave before: median %.3f p95 %.3f max %.3f mm" % wave(V0))
# Laplacian over the band (uniform weights, full-mesh neighbours)
nv = len(V0); ee = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
inband = np.zeros(nv, bool); inband[band] = True
keep = inband[ee[:, 0]] | inband[ee[:, 1]]; ee = ee[keep]
A = csr_matrix((np.ones(2 * len(ee)), (np.r_[ee[:, 0], ee[:, 1]], np.r_[ee[:, 1], ee[:, 0]])), shape=(nv, nv)); A.data[:] = 1
deg = np.asarray(A.sum(1)).ravel(); W = diags(1.0 / np.maximum(deg, 1)) @ A
V = V0.copy()
for _ in range(K):
    for lam in (0.5, -0.53):
        dV = W @ V - V
        V[band] += lam * dV[band]
        disp = V[band] - V0[band]; n = np.linalg.norm(disp, axis=1); over = n > CLAMP
        V[band[over]] = V0[band[over]] + disp[over] * (CLAMP / n[over])[:, None]
mv = np.linalg.norm(V - V0, axis=1)
print("moved vertices %d, max move %.3f mm, mean %.3f mm" % ((mv > 1e-9).sum(), mv.max(), mv[band].mean()))
print("rim wave after:  median %.3f p95 %.3f max %.3f mm" % wave(V))
z["v"] = V.astype(z["v"].dtype); np.savez(dst, **z)
