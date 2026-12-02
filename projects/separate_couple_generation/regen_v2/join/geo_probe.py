import sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
who, side_x, tipx = sys.argv[1], sys.argv[2], float(sys.argv[3])
d = np.load('%s_s.npz' % who); v, f = d['v'].astype(np.float64), d['f']
e = np.concatenate([f[:,[0,1]], f[:,[1,2]], f[:,[2,0]]]); w = np.linalg.norm(v[e[:,0]]-v[e[:,1]], axis=1)
G = coo_matrix((w, (e[:,0], e[:,1])), shape=(len(v), len(v))).tocsr()
band = (v[:,2] > 60) & (v[:,2] < 76)
tip = band & ((v[:,0] < tipx) if side_x == 'lt' else (v[:,0] > tipx))
for sgn in (-1, 1):
    seeds = np.nonzero(tip & (sgn*v[:,1] > 1.0))[0]
    g = dijkstra(G, indices=seeds, min_only=True, limit=60.0)
    other = tip & (sgn*v[:,1] < -1.0)
    print('%s hand y%+d: %d seeds  -> other hand min geodesic %.1f mm' % (who, sgn, len(seeds), g[other].min()))
    for lo, hi in ((0,5),(5,10),(10,15),(15,20),(20,30),(30,45)):
        s = (g >= lo) & (g < hi)
        if s.any(): P = v[s]; print('   g %2d-%2d: %6d v  x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f' % (lo, hi, s.sum(), P[:,0].min(), P[:,0].max(), P[:,1].min(), P[:,1].max(), P[:,2].min(), P[:,2].max()))
