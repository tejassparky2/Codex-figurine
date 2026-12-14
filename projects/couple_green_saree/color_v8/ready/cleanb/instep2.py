"""Shoe instep v2.  ridge = vertex height above its SM-ring smoothed surface > T (mm); only ridge components
>= RMIN mm2 stop the flood (the rim piping; Tripo surface noise makes small ridge specks).  Flood the gold from the
faces touching the red hem (front of each shoe, y < -4) up to DMAX mm from the hem, never into big-ridge faces.
Then every gold component left inside the zone that is < HOLE mm2 and touches the flood is filled (enclosed specks).
usage: instep2.py in.npz out.npz T RMIN DMAX SM HOLE [debug_labels.npz]"""
import sys
import numpy as np
from scipy import sparse
from scipy.sparse import csr_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
src, dst = sys.argv[1], sys.argv[2]
T, RMIN, DMAX, SM, HOLE = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6]), float(sys.argv[7])
dbg = sys.argv[8] if len(sys.argv) > 8 else None
z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].copy()
C = V[F].mean(1)
import os; ZMIN = float(os.environ.get("ZMIN", "1.0"))
fz = np.flatnonzero((C[:, 2] > ZMIN) & (C[:, 2] < 12) & (C[:, 1] < 4.0) & (C[:, 0] > 0) & (C[:, 0] < 34))
vz = np.unique(F[fz]); loc = -np.ones(len(V), np.int64); loc[vz] = np.arange(len(vz))
Fl = loc[F[fz]]; nv = len(vz); P = V[vz]
e = np.r_[Fl[:, [0, 1]], Fl[:, [1, 2]], Fl[:, [2, 0]]]
A = csr_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nv, nv)); A.data[:] = 1
A = diags(1.0 / np.asarray(A.sum(1)).ravel()) @ A
S = P.copy()
for _ in range(SM): S = A @ S
fn = np.cross(P[Fl[:, 1]] - P[Fl[:, 0]], P[Fl[:, 2]] - P[Fl[:, 0]])
vn = np.zeros_like(P); np.add.at(vn, Fl.ravel(), np.repeat(fn, 3, 0)); vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
h = ((P - S) * vn).sum(1)
ar = 0.5 * np.linalg.norm(fn, axis=1)
E = np.sort(e, 1); fid = np.tile(np.arange(len(fz)), 3)
key = E[:, 0] * nv + E[:, 1]; o = np.argsort(key, kind="stable"); ks = key[o]; same = ks[1:] == ks[:-1]
fa = fid[o][:-1][same]; fb = fid[o][1:][same]
G = sparse.coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(fz), len(fz))).tocsr(); G = G + G.T
Lz = L[fz]; gold = Lz == 3
rid = (h[Fl] > T).any(1) & gold
# big ridge components only
Gr = G[rid][:, rid]; n, cc = connected_components(Gr, directed=False)
car = np.bincount(cc, weights=ar[rid], minlength=n)
bigr = np.zeros(len(fz), bool); ri = np.flatnonzero(rid); bigr[ri[car[cc] >= RMIN]] = True
hemadj = np.zeros(len(fz), bool)
m = gold[fa] & (Lz[fb] == 5); hemadj[fa[m]] = True
m = gold[fb] & (Lz[fa] == 5); hemadj[fb[m]] = True
hemadj &= (C[fz, 1] < -4)
ok = gold & ~bigr
hem_pts = C[fz][(Lz == 5)]
dh, _ = cKDTree(hem_pts).query(C[fz]); ok &= dh <= DMAX
seed = hemadj & ok
reached = seed.copy(); frontier = seed.copy()
while True:
    nw = ((G @ frontier.astype(float)) > 0) & ok & ~reached
    if not nw.any(): break
    reached |= nw; frontier = nw
# fill small gold components touching the flood (enclosed specks)
rest = gold & ~reached
Gg = G[rest][:, rest]; n2, c2 = connected_components(Gg, directed=False)
gi = np.flatnonzero(rest); a2 = np.bincount(c2, weights=ar[rest], minlength=n2)
touch = np.zeros(n2, bool)
nbR = (G @ reached.astype(float)) > 0
touch[np.unique(c2[nbR[gi]])] = True
fill = np.zeros(len(fz), bool); fill[gi[(a2[c2] < HOLE) & touch[c2]]] = True
sel = reached | fill
print("ridge %d faces, big ridge %d faces (%d comps >= %.2f), seeds %d, flood %.2f mm2, filled %.2f mm2" % (
    rid.sum(), bigr.sum(), (car >= RMIN).sum(), RMIN, seed.sum(), ar[reached].sum(), ar[fill].sum()))
for cx in (11, 25):
    mm = sel & (np.abs(C[fz, 0] - cx) < 7)
    if mm.any(): print("  shoe x~%d: %.2f mm2, z %.1f-%.1f, y %.1f..%.1f" % (cx, ar[mm].sum(), C[fz][mm, 2].min(), C[fz][mm, 2].max(), C[fz][mm, 1].min(), C[fz][mm, 1].max()))
L[fz[sel]] = 0
z["l"] = L; np.savez(dst, **z); np.save(dst + ".sel.npy", fz[sel])
if dbg:
    D = L.copy(); D[fz[bigr]] = 1; z2 = dict(z); z2["l"] = D; np.savez(dbg, **z2)
