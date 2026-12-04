"""crease-bounded flood fill from seeds (front-most face at x,z), inside a sphere; writes a test npz with the region = gold.
usage: flood_test.py part.npz out_whole.npz ANG R x z [x z ...]"""
import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, 'r5'); import geo
S = 130/150; DZ = -0.8667
z = np.load(sys.argv[1]); v = (z['v'].astype(float) - [0, 0, DZ]) / S; f = z['f'].astype(np.int64); l = z['l'].copy(); c = v[f].mean(1)
N, A = geo.normals(v, f); ANG = float(sys.argv[3]); R = float(sys.argv[4]); xs = list(map(float, sys.argv[5:]))
seeds = []
for x, zz in zip(xs[::2], xs[1::2]):
    col = np.flatnonzero((np.abs(c[:, 0] - x) < 0.15) & (np.abs(c[:, 2] - zz) < 0.15)); seeds.append(col[np.argmin(c[col, 1])])
cen = c[seeds].mean(0); sel = np.flatnonzero((np.linalg.norm(c - cen, axis=1) < R) & ~z["cap"].astype(bool))
fa, fb = geo.adjacency(f[sel]); cosang = (N[sel][fa] * N[sel][fb]).sum(1); ok = cosang > np.cos(np.radians(ANG))
n, cc = connected_components(coo_matrix((np.ones(ok.sum()), (fa[ok], fb[ok])), shape=(len(sel), len(sel))), directed=False)
pos = {s: i for i, s in enumerate(sel)}; comps = {cc[pos[s]] for s in seeds}
reg = sel[np.isin(cc, list(comps))]
print('seeds', len(seeds), 'region faces', len(reg), 'area %.2f mm2 (whole frame)' % A[reg].sum(), 'labels', np.bincount(l[reg], minlength=5))
l[reg] = 3; np.savez(sys.argv[2] + '.part.npz', v=z['v'], f=z['f'], l=l)
np.save(sys.argv[2] + '.reg.npy', reg)
