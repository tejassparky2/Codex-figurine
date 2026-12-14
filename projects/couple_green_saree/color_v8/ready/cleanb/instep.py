"""Shoe instep (the groom kind the owner repainted gold -> skin at 17:45): in each mojari the clay has a raised rim
round the opening; the gold faces between that rim and the saree hem are the instep (skin in the art).  Flood from the
gold faces touching the hem (front half of each shoe), never across the rim ridge (vertex height above the surface
smoothed SM rings > T mm) and never farther than DMAX mm from the hem.  usage: instep.py in.npz out.npz [T 0.02]
[DMAX 2.5] [SM 12] [--show out.npy]"""
import sys
import numpy as np
from scipy import sparse
from scipy.sparse import csr_matrix, diags
from scipy.spatial import cKDTree
src, dst = sys.argv[1], sys.argv[2]
T = float(sys.argv[3]) if len(sys.argv) > 3 else 0.02
DMAX = float(sys.argv[4]) if len(sys.argv) > 4 else 2.5
SM = int(sys.argv[5]) if len(sys.argv) > 5 else 12
z = dict(np.load(src)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].copy()
C = V[F].mean(1)
zone = (C[:, 2] > 2.0) & (C[:, 2] < 12) & (C[:, 1] < 2.0) & (C[:, 0] > 2) & (C[:, 0] < 32)
fz = np.flatnonzero(zone)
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
ridge_f = (h[Fl] > T).any(1)
# face adjacency within zone
E = np.sort(np.r_[Fl[:, [0, 1]], Fl[:, [1, 2]], Fl[:, [2, 0]]], 1); fid = np.tile(np.arange(len(fz)), 3)
key = E[:, 0] * nv + E[:, 1]; o = np.argsort(key, kind="stable"); ks = key[o]; same = ks[1:] == ks[:-1]
fa = fid[o][:-1][same]; fb = fid[o][1:][same]
Lz = L[fz]
gold = Lz == 3
hemadj = np.zeros(len(fz), bool)
m = gold[fa] & (Lz[fb] == 5); hemadj[fa[m]] = True
m = gold[fb] & (Lz[fa] == 5); hemadj[fb[m]] = True
hemadj &= (C[fz, 1] < -4)                       # front half of the shoes only
ok = gold & ~ridge_f
seed = hemadj & ok
G = sparse.coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(fz), len(fz))).tocsr(); G = G + G.T
reached = seed.copy(); frontier = seed.copy()
hem_pts = C[fz][hemadj]
for it in range(200):
    nb = (G @ frontier.astype(float)) > 0
    new = nb & ok & ~reached
    if not new.any(): break
    d, _ = cKDTree(hem_pts).query(C[fz][new]); nn = np.flatnonzero(new)[d <= DMAX]
    nw = np.zeros(len(fz), bool); nw[nn] = True
    if not nw.any(): break
    reached |= nw; frontier = nw
ar = 0.5 * np.linalg.norm(np.cross(V[F[fz, 1]] - V[F[fz, 0]], V[F[fz, 2]] - V[F[fz, 0]]), axis=1)
sel = fz[reached]
print("ridge faces %d, seeds %d, instep faces %d, %.2f mm2" % (ridge_f.sum(), seed.sum(), len(sel), ar[reached].sum()))
for cx in (11, 25):
    mm = reached & (np.abs(C[fz, 0] - cx) < 7)
    if mm.any(): print("  shoe x~%d: %.2f mm2, z %.1f-%.1f, y %.1f..%.1f" % (cx, ar[mm].sum(), C[fz][mm, 2].min(), C[fz][mm, 2].max(), C[fz][mm, 1].min(), C[fz][mm, 1].max()))
L[sel] = 0
z["l"] = L; np.savez(dst, **z)
np.save(dst + ".sel.npy", sel)
