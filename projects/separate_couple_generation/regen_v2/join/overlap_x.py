"""Intersection pieces with their thickness ALONG X (the line between the two
figures in this setup), i.e. how far the groom would have to move away from the
bride to clear each one. Optional shift of the groom along +X to test."""
import sys
import numpy as np
import manifold3d as mf
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
dx = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
def man(who, shift=0.0):
    d = np.load('%s_r.npz' % who); v = d['v'].astype(np.float32).copy(); v[:,0] += shift
    return mf.Manifold(mf.Mesh(vert_properties=v, tri_verts=d['f'].astype(np.uint32)))
x = man('groom', dx) ^ man('bride')
m = x.to_mesh(); v = np.asarray(m.vert_properties)[:, :3]; f = np.asarray(m.tri_verts).astype(np.int64)
print('groom shifted %+.2f mm along X: total intersection %.1f mm3' % (dx, x.volume()))
if len(f):
    e = np.concatenate([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]])
    nc, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:,0], e[:,1])), shape=(len(v), len(v))), directed=False)
    rows = []
    for k in range(nc):
        idx = np.nonzero(lab == k)[0]
        if len(idx) < 4: continue
        P = v[idx]; sub = f[(lab[f[:,0]] == k)]
        try: vol = abs(mf.Manifold(mf.Mesh(vert_properties=v.astype(np.float32), tri_verts=sub.astype(np.uint32))).volume())
        except Exception: vol = float('nan')
        # thickness along X, taken per z-slice so a long sloped sliver is not overstated
        zs = np.round(P[:,2]); th = max(np.ptp(P[zs == z, 0]) for z in np.unique(zs))
        rows.append((vol, P[:,2].min(), P[:,2].max(), th))
    for vol, z0, z1, th in sorted(rows, key=lambda r: -r[0])[:8]:
        nm = 'hands' if 60 < (z0+z1)/2 < 78 and z1 - z0 < 15 else ('kiss' if z0 > 110 else ('hem/feet' if z1 < 10 else 'torso/legs'))
        print('   %-10s %8.2f mm3   z %6.1f..%-6.1f   max thickness along X %.2f mm' % (nm, vol, z0, z1, th))
