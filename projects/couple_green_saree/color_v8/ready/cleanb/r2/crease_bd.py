"""Boundary-vs-clay test.  For the boundary edges of label pair A|B inside a box (and facing a side), measure the
dihedral angle on the boundary and the distance from each boundary edge to the nearest clay crease edge (dihedral >
DEG).  Clusters the boundary into connected polylines and prints, per polyline: length, share of length within 0.15 /
0.30 mm of a crease, median dihedral on the boundary itself, bbox.  Writes out.npz with the crease-face mask for renders.
usage: crease_bd.py model.npz A B box(x0,x1,y0,y1,z0,z1) DEG out.npz [ny_min]"""
import sys
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
src, A, B = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
bx = [float(t) for t in sys.argv[4].split(",")]; DEG = float(sys.argv[5]); out = sys.argv[6]
nymin = float(sys.argv[7]) if len(sys.argv) > 7 else -9
z = np.load(src); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]
C = V[F].mean(1)
inb = (C[:, 0] > bx[0]) & (C[:, 0] < bx[1]) & (C[:, 1] > bx[2]) & (C[:, 1] < bx[3]) & (C[:, 2] > bx[4]) & (C[:, 2] < bx[5])
fi = np.flatnonzero(inb)
N = np.cross(V[F[fi, 1]] - V[F[fi, 0]], V[F[fi, 2]] - V[F[fi, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-15)[:, None]
e = np.r_[F[fi][:, [0, 1]], F[fi][:, [1, 2]], F[fi][:, [2, 0]]]; es = np.sort(e, 1); fl = np.tile(np.arange(len(fi)), 3)
key = es[:, 0] * len(V) + es[:, 1]; o = np.argsort(key, kind="stable"); ks = key[o]
same = ks[1:] == ks[:-1]; i0 = o[:-1][same]; i1 = o[1:][same]
fa, fb = fl[i0], fl[i1]; E = es[i0]
cosd = np.clip((N[fa] * N[fb]).sum(1), -1, 1); dih = np.degrees(np.arccos(cosd))
M = (V[E[:, 0]] + V[E[:, 1]]) / 2; Lg = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
crease = dih > DEG
la, lb = L[fi[fa]], L[fi[fb]]
bd = (((la == A) & (lb == B)) | ((la == B) & (lb == A)))
facing = np.maximum(N[fa, 1], N[fb, 1]) > nymin
bd &= facing
print("box %s: %d edges, crease edges (>%g deg) %d; boundary %s|%s edges %d, %.1f mm" % (bx, len(E), DEG, crease.sum(), A, B, bd.sum(), Lg[bd].sum()))
if crease.sum() == 0 or bd.sum() == 0: sys.exit()
d, _ = cKDTree(M[crease]).query(M[bd])
# polylines
bi = np.flatnonzero(bd); Eb = E[bi]
uv, inv = np.unique(Eb.ravel(), return_inverse=True); inv = inv.reshape(-1, 2)
G = coo_matrix((np.ones(len(bi)), (inv[:, 0], inv[:, 1])), shape=(len(uv), len(uv)))
n, cc = connected_components(G, directed=False); ce = cc[inv[:, 0]]
lens = np.bincount(ce, weights=Lg[bi], minlength=n)
print("polyline  length   on<=0.15  on<=0.30  med_dist  boundary_dihedral(med)  bbox")
for k in np.argsort(-lens)[:12]:
    m = ce == k
    if lens[k] < 1.0: break
    w = Lg[bi][m]
    p = M[bi][m]
    print("%3d  %7.1f mm  %5.0f %%   %5.0f %%   %.2f mm   %5.1f deg   x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f" % (
        k, lens[k], 100 * w[d[m] <= 0.15].sum() / w.sum(), 100 * w[d[m] <= 0.30].sum() / w.sum(), np.median(d[m]),
        np.median(dih[bi][m]), p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max(), p[:, 2].min(), p[:, 2].max()))
cf = np.zeros(len(F), bool); cf[fi[fa[crease]]] = True; cf[fi[fb[crease]]] = True
np.savez(out, crease_faces=np.flatnonzero(cf), bd_mid=M[bd], bd_dist=d, bd_len=Lg[bd])
