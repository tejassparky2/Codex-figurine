"""A1 probe: colour classes from the texture rgb, front direction, staff axis, second body."""
import numpy as np, scipy.sparse as sp, scipy.sparse.csgraph as cg, json, sys
d = np.load(sys.argv[1]); v = d['v'].astype(np.float64); f = d['f'].astype(np.int64); rgb = d['rgb'].astype(np.float64)
nv = len(v)
A = sp.coo_matrix((np.ones(len(f)*3), (np.r_[f[:,0],f[:,1],f[:,2]], np.r_[f[:,1],f[:,2],f[:,0]])), shape=(nv,nv))
nc, lab = cg.connected_components(A, directed=False)
cnt = np.bincount(lab); print('bodies', nc, sorted(cnt)[::-1][:5])
small = np.argsort(cnt)[:-1]
for s in small:
    m = lab == s; print(' small body verts', m.sum(), 'bbox', v[m].min(0).round(2), v[m].max(0).round(2), 'rgb', rgb[m].mean(0).round(0))
r,g,b = rgb.T
red = (r > 140) & (g < 70) & (b < 70)
gold = (r > 170) & (g > 120) & (b < 90) & (r - b > 90)
print('red verts', red.sum(), 'bbox', v[red].min(0).round(1), v[red].max(0).round(1))
print('gold verts', gold.sum(), 'bbox', v[gold].min(0).round(1), v[gold].max(0).round(1))
# skin = orange-ish
skin = (r > 150) & (g > 90) & (g < 160) & (b < 120) & (r - b > 60) & ~gold & ~red
hb = (v[:,2] > 66) & (v[:,2] < 98)
hc = v[hb].mean(0); sc = v[hb & skin].mean(0)
print('head centroid', hc.round(2), 'face-skin centroid', sc.round(2), 'dir', (sc-hc).round(2))
np.save(sys.argv[2], np.c_[red, gold, skin])
