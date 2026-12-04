"""continue a flood region across a part cut: seeds = faces of THIS part within D mm of the other part's region faces
with normals agreeing (dot > 0.9); crease-bounded flood (ANG deg) inside a sphere R around the seeds.
usage: flood_from.py this.npz other.npz other_reg.npy out ANG R [D=0.25]"""
import sys, numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, '.'); import geo
S = 130/150; DZ = -0.8667
def ld(p):
    z = np.load(p); v = (z['v'].astype(float) - [0, 0, DZ]) / S; f = z['f'].astype(np.int64); return z, v, f, v[f].mean(1), geo.normals(v, f)[0]
z, v, f, c, N = ld(sys.argv[1]); zo, vo, fo, co, No = ld(sys.argv[2]); ro = np.load(sys.argv[3])
ANG, R = float(sys.argv[5]), float(sys.argv[6]); D = float(sys.argv[7]) if len(sys.argv) > 7 else 0.25
d, j = cKDTree(co[ro]).query(c, distance_upper_bound=D); ok = np.isfinite(d)
seeds = np.flatnonzero(ok)[(N[ok] * No[ro[j[ok]]]).sum(1) > 0.9]
cen = c[seeds].mean(0); sel = np.flatnonzero(np.linalg.norm(c - cen, axis=1) < R)
fa, fb = geo.adjacency(f[sel]); okk = (N[sel][fa] * N[sel][fb]).sum(1) > np.cos(np.radians(ANG))
n, cc = connected_components(coo_matrix((np.ones(okk.sum()), (fa[okk], fb[okk])), shape=(len(sel), len(sel))), directed=False)
pos = np.full(len(f), -1); pos[sel] = np.arange(len(sel)); sp = pos[seeds]; sp = sp[sp >= 0]
reg = sel[np.isin(cc, np.unique(cc[sp]))]
l = z['l'].copy(); print('seeds', len(seeds), 'region', len(reg), 'labels', np.bincount(l[reg], minlength=5))
l[reg] = 3; np.savez(sys.argv[4] + '.part.npz', v=z['v'], f=z['f'], l=l); np.save(sys.argv[4] + '.reg.npy', reg)
