"""Containment check that should have run BEFORE the union.

For a clean join each cut cap must be buried inside the other solid, and the
two surfaces must cross exactly once. Skipping this is why there is a lump
behind the groom's head.
"""
import sys, numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
sys.path.insert(0, str(JOB))
from cutfield import r as rfield
a = np.load(JOB/'conformed.npz')
hv, hf, bv, bf = a['head_v'], a['head_f'], a['body_v'], a['body_f']
def surf(v, f):
    t = v[f]; n = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
    ln = np.linalg.norm(n, axis=1); k = ln > 1e-12
    return t[k].mean(1), n[k]/ln[k,None]
bc, bn = surf(bv, bf); bt = cKDTree(bc)
tc, tn = surf(hv, hf); tt = cKDTree(tc)
sg = lambda P, tr, c, n: (lambda di: ((P-c[di[1]])*n[di[1]]).sum(1))(tr.query(P))
rt, rb = rfield(hv), rfield(bv)
print('BUST signed distance to BODY by height above the cut:', flush=True)
for r0 in (-14,-11,-8,-6,-4,-3,-2,-1,0,1,2,3,5):
    m = np.abs(rt-r0) < 0.5
    if m.sum() < 200: continue
    s = sg(hv[m], bt, bc, bn)
    print('   r=%+5.1f  n=%6d  median %+.2f  outside %5.1f%%' % (r0, m.sum(), np.median(s), 100*(s>0).mean()), flush=True)
print('\nBODY cap at its cut (r=0) buried in the bust?  (want negative)', flush=True)
m = np.abs(rb) < 0.5
s = sg(bv[m], tt, tc, tn)
print('   n=%d  exposed %.1f%%  median %+.2f  p99 %+.2f  max %+.2f' % (m.sum(), 100*(s>0).mean(), np.median(s), np.quantile(s,.99), s.max()), flush=True)
print('\nBUST rim at its cut (r=-8) buried in the body?', flush=True)
m = np.abs(rt+8) < 0.5
s = sg(hv[m], bt, bc, bn)
print('   n=%d  exposed %.1f%%  median %+.2f  p99 %+.2f  max %+.2f' % (m.sum(), 100*(s>0).mean(), np.median(s), np.quantile(s,.99), s.max()), flush=True)
print('\nbust below the crossing (r<-2) poking out of the body:', flush=True)
m = rt < -2
s = sg(hv[m], bt, bc, bn)
print('   n=%d  outside>0.3mm %.2f%%  p99 %+.2f  max %+.2f' % (m.sum(), 100*(s>0.3).mean(), np.quantile(s,.99), s.max()), flush=True)
bad = hv[m][s > 2.0]
if len(bad):
    print('   worst region: x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f  (%d verts >2 mm proud)'
          % (bad[:,0].min(), bad[:,0].max(), bad[:,1].min(), bad[:,1].max(), bad[:,2].min(), bad[:,2].max(), len(bad)), flush=True)
