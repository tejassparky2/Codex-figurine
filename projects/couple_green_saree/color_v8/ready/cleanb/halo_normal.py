"""Gold halo on cloth by surface continuity: gold faces within D mm of a host-label face whose normal is within ANG deg
of that nearest host face's normal and that sit within H mm of its plane (the flat skirt continues the cloth; the
bangle's own wall turns away), grown 3 times from the host side.  usage: halo_normal.py in.npz out.npz --zone ...
[--host 4] [--d 0.8] [--ang 20] [--h 0.08]"""
import sys, argparse
import numpy as np
from scipy.spatial import cKDTree
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--zone", required=True)
ap.add_argument("--host", default="4"); ap.add_argument("--d", type=float, default=0.8); ap.add_argument("--ang", type=float, default=20)
ap.add_argument("--h", type=float, default=0.08); ap.add_argument("--rounds", type=int, default=4); ap.add_argument("--host-min", type=float, default=1000.0)
a = ap.parse_args()
z = dict(np.load(a.inp)); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].copy()
C = V[F].mean(1); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = 0.5 * np.linalg.norm(N, axis=1)
N /= np.maximum(2 * A, 1e-12)[:, None]
x0, x1, y0, y1, z0, z1 = map(float, a.zone.split(","))
zone = (C[:, 0] > x0) & (C[:, 0] < x1) & (C[:, 1] > y0) & (C[:, 1] < y1) & (C[:, 2] > z0) & (C[:, 2] < z1)
hosts = [int(t) for t in a.host.split(",")]
from scipy import sparse
from scipy.sparse.csgraph import connected_components
E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); fid = np.tile(np.arange(len(F)), 3)
key = E[:, 0] * len(V) + E[:, 1]; o = np.argsort(key, kind="stable"); ks = key[o]
same = ks[1:] == ks[:-1]; fa = fid[o][:-1][same]; fb = fid[o][1:][same]
sl = L[fa] == L[fb]
nc, comp = connected_components(sparse.coo_matrix((np.ones(sl.sum()), (fa[sl], fb[sl])), shape=(len(F), len(F))), directed=False)
big = np.bincount(comp, weights=A, minlength=nc) >= a.host_min
hostok = big[comp] & np.isin(L, hosts)
print("host faces (components >= %.0f mm2): %d" % (a.host_min, hostok.sum()))
tot = 0.0; ct = np.cos(np.radians(a.ang))
for r in range(a.rounds):
    hi = np.flatnonzero(zone & hostok); gi = np.flatnonzero(zone & (L == 3))
    if not len(hi) or not len(gi): break
    d, j = cKDTree(C[hi]).query(C[gi], distance_upper_bound=a.d)
    ok = np.isfinite(d); g = gi[ok]; h = hi[j[ok]]
    co = (N[g] * N[h]).sum(1); off = np.abs(((C[g] - C[h]) * N[h]).sum(1))
    m = (co >= ct) & (off <= a.h)
    L[g[m]] = L[h[m]]; hostok[g[m]] = True; tot += A[g[m]].sum()
    print("round %d: %d faces %.3f mm2" % (r, m.sum(), A[g[m]].sum()))
print("halo -> host: %.2f mm2" % tot)
z["l"] = L; np.savez(a.out, **z)
