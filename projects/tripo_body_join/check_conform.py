"""Both caps must now be buried.  Verify before unioning."""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
a = np.load(JOB/'conformed.npz')
tv, tf, bv, bf = a['tripo_v'], a['tripo_f'], a['body_v'], a['body_f']

def surf(v, f):
    tri = v[f]; n = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
    ln = np.linalg.norm(n, axis=1); k = ln > 1e-12
    return tri[k].mean(1), n[k]/ln[k,None]
bc, bn = surf(bv, bf); bt = cKDTree(bc)
tc, tn = surf(tv, tf); tt = cKDTree(tc)
sg = lambda P, tr, c, n: (lambda di: ((P-c[di[1]])*n[di[1]]).sum(1))(tr.query(P))

tp = tv[:,2]+.35*tv[:,0]; bp = bv[:,2]+.35*bv[:,0]
print('BUST rim at its cut p=103.5 -- inside the body?  (want negative)')
m = np.abs(tp-103.5) < 0.6
s = sg(tv[m], bt, bc, bn)
print('   n=%d  exposed(>0) %.2f%%  median %+.2f  p99 %+.2f  max %+.2f mm'
      % (m.sum(), 100*(s>0).mean(), np.median(s), np.quantile(s,.99), s.max()))
print('BODY cap at its cut p=110.5 -- inside the bust?  (want negative)')
m = np.abs(bp-110.5) < 0.6
s = sg(bv[m], tt, tc, tn)
print('   n=%d  exposed(>0) %.2f%%  median %+.2f  p99 %+.2f  max %+.2f mm'
      % (m.sum(), 100*(s>0).mean(), np.median(s), np.quantile(s,.99), s.max()))
print('\ncrossing profile -- bust signed distance to body by height:')
for p0 in np.arange(103.5, 114.0, 1.0):
    m = np.abs(tp-p0) < 0.4
    if m.sum() < 200: continue
    s = sg(tv[m], bt, bc, bn)
    print('   p=%5.1f  n=%6d  median %+.2f  mean %+.2f  outside %5.1f%%'
          % (p0, m.sum(), np.median(s), s.mean(), 100*(s>0).mean()))
