"""Where, and by how much, does the bust stand proud of the body near the seam?"""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
a = np.load(JOB/'aligned.npz')
tv = a['tripo_v']; bv = a['body_v']; bf = a['body_f']

tri = bv[bf]
n = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
ln = np.linalg.norm(n, axis=1); keep = ln > 1e-12
n = n[keep]/ln[keep,None]; cen = tri[keep].mean(1)
tree = cKDTree(cen)

tp = tv[:,2] + .35*tv[:,0]
band = (tp > 108) & (tp < 120)
P = tv[band]
d, i = tree.query(P)
signed = ((P - cen[i])*n[i]).sum(1)

# the couple split in X: groom and bride occupy opposite sides
xs = tv[:,0]
split = np.median(xs)
print('x split at %.2f  (bust x %.2f .. %.2f)' % (split, xs.min(), xs.max()))
for name, m in (('bride side', P[:,0] < split), ('groom side', P[:,0] >= split)):
    s = signed[m]
    print('%-11s n=%6d  outside>0.5mm: %5.1f%%   median %+.2f  p90 %+.2f  max %+.2f mm'
          % (name, m.sum(), 100*(s>0.5).mean(), np.median(s), np.quantile(s,.9), s.max()))

print('\nby height band (p = z+0.35x), bride side only:')
mb = P[:,0] < split
for lo in range(108, 120, 2):
    m = mb & (P[:,2]+.35*P[:,0] >= lo) & (P[:,2]+.35*P[:,0] < lo+2)
    if m.sum() < 50: continue
    s = signed[m]
    print('  %3d-%3d  n=%6d  outside>0.5mm %5.1f%%  median %+.2f  p95 %+.2f  max %+.2f'
          % (lo, lo+2, m.sum(), 100*(s>0.5).mean(), np.median(s), np.quantile(s,.95), s.max()))
