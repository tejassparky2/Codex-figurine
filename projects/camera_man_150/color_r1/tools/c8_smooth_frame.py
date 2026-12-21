"""c8_smooth_frame.py ORIG IN OUT: (1) Taubin-smooth ONLY the geometry deepen_frame added (faces > 0.02 mm off the ORIG surface), its border
vertices fixed: the marching-cubes ribs showed from the side (owner r1e profile circles); (2) skin islands < 1.5 mm2 that the grey frame
surrounds (> 70 % of their border) in the glasses box -> grey."""
import sys, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
o = np.load(sys.argv[1]); z = dict(np.load(sys.argv[2])); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); pr = z["protect"].astype(bool)
Co = o["v"][o["f"]].mean(1); C = V[F].mean(1)
d = cKDTree(Co).query(C, workers=-1)[0]
new = d > 0.02
print("new faces", int(new.sum()))
nv = np.zeros(len(V), bool); nv[F[new].ravel()] = True
ov = np.zeros(len(V), bool); ov[F[~new].ravel()] = True
mov = nv & ~ov                                   # vertices only on new faces
e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(V),) * 2).tocsr(); A.data[:] = 1; deg = np.asarray(A.sum(1)).ravel()
for it in range(150):
    for lam in (0.5, -0.53):
        lap = A @ V / np.maximum(deg, 1)[:, None] - V
        V[mov] += lam * lap[mov]
print("smoothed", int(mov.sum()), "vertices")
# skin islands inside the frame
C = V[F].mean(1); Ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
box = (np.abs(C[:, 0]) < 17.5) & (C[:, 2] > 111) & (C[:, 2] < 126.5) & (C[:, 1] < -8)
fa = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); fa.sort(1); ix = np.tile(np.arange(len(F)), 3)
k = fa[:, 0] * len(V) + fa[:, 1]; od = np.argsort(k, kind="stable"); s = k[od]; ee = np.where(s[1:] == s[:-1])[0]; a, b = ix[od][ee], ix[od][ee + 1]
ln = np.linalg.norm(V[fa[od][ee][:, 0]] - V[fa[od][ee][:, 1]], axis=1)
m = L[a] == L[b]; n, cc = connected_components(coo_matrix((np.ones(m.sum()), (a[m], b[m])), shape=(len(F),) * 2), directed=False)
ar = np.bincount(cc, Ar); inb = np.bincount(cc, (~box).astype(float)) == 0; anyp = np.bincount(cc, pr.astype(float)) > 0; lc = np.zeros(n, int); lc[cc] = L
q = L[a] != L[b]; B = np.zeros((n, 8)); np.add.at(B, (cc[a[q]], L[b[q]]), ln[q]); np.add.at(B, (cc[b[q]], L[a[q]]), ln[q])
hole = (lc == 0) & (ar < 1.5) & inb & ~anyp & (B[:, 3] > 0.7 * B.sum(1))
L[hole[cc]] = 3; print("skin holes in the frame -> grey:", int(hole.sum()), "pieces", round(float(ar[hole].sum()), 2), "mm2")
z["v"] = V; z["l"] = L.astype(np.int16); np.savez(sys.argv[3], **z)
