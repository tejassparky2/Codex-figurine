"""Where do the two solids interpenetrate, and by how much?

Boolean intersection of the two closed figures, split into connected pieces.
Every place they touch shows up here: the kiss, the clasped hands, the hem
against his shoes -- and anything that should not be there.
"""
from pathlib import Path
import sys, json
import numpy as np
import manifold3d as mf
ROOT = Path(__file__).resolve().parents[3]; J = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts'))
import meshutil
SUF = sys.argv[1] if len(sys.argv) > 1 else '_r'

def man(who):
    d = np.load(J/('%s%s.npz' % (who, SUF)))
    m = mf.Manifold(mf.Mesh(vert_properties=d['v'].astype(np.float32), tri_verts=d['f'].astype(np.uint32)))
    st = m.status()
    print('%s: status %s  volume %.1f mm3' % (who, st, m.volume()), flush=True)
    return m
g = man('groom'); b = man('bride')
x = g ^ b                     # intersection
mx = x.to_mesh(); v = np.asarray(mx.vert_properties)[:, :3].astype(float); f = np.asarray(mx.tri_verts).astype(np.int64)
print('intersection: %.2f mm3, %d tris' % (x.volume(), len(f)), flush=True)
pieces = []
if len(f):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]])
    A = coo_matrix((np.ones(len(e)), (e[:,0], e[:,1])), shape=(len(v), len(v)))
    nc, lab = connected_components(A, directed=False)
    flab = lab[f[:,0]]
    for k in range(nc):
        fm = flab == k
        if not fm.any(): continue
        sub = mf.Manifold(mf.Mesh(vert_properties=v.astype(np.float32), tri_verts=f[fm].astype(np.uint32)))
        P = v[np.unique(f[fm])]
        vol = abs(sub.volume()) if sub.status() == mf.Error.NoError else float('nan')
        lo, hi = P.min(0), P.max(0)
        pieces.append(dict(volume=vol, lo=lo.tolist(), hi=hi.tolist(), centre=((lo+hi)/2).tolist(), depth=float(np.ptp(P @ np.array([-0.237,-0.971,0])))))
    pieces.sort(key=lambda p: -(p['volume'] if p['volume'] == p['volume'] else 0))
    for p in pieces[:12]:
        print('  %8.3f mm3  centre %s  z %.1f..%.1f  extent along facing %.2f mm'
              % (p['volume'], np.round(p['centre'],1), p['lo'][2], p['hi'][2], p['depth']))
json.dump({'volume': x.volume(), 'pieces': pieces}, open(J/('overlap%s.json' % SUF),'w'), indent=2)
