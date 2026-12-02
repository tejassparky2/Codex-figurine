from pathlib import Path
import sys, numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent; sys.path.insert(0, str(JOB))
from cutfield import r as rfield
a = np.load(JOB/'conformed.npz')
tv, tf, bv, bf = a['tripo_v'], a['tripo_f'], a['body_v'], a['body_f']
def surf(v,f):
    tri=v[f]; n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    ln=np.linalg.norm(n,axis=1); k=ln>1e-12
    return tri[k].mean(1), n[k]/ln[k,None]
bc,bn = surf(bv,bf); bt=cKDTree(bc)
tc,tn = surf(tv,tf); tt=cKDTree(tc)
sg = lambda P,tr,c,n: (lambda di: ((P-c[di[1]])*n[di[1]]).sum(1))(tr.query(P))
rt, rb = rfield(tv), rfield(bv)

print('BUST signed distance to BODY, by height above the neck cut:')
for r0 in (-14,-11,-8,-6,-4,-3,-2,-1,0,1,2,3,5):
    m = np.abs(rt-r0) < 0.5
    if m.sum() < 200: continue
    s = sg(tv[m], bt, bc, bn)
    print('   r=%+5.1f  n=%6d  median %+.2f  outside %5.1f%%' % (r0, m.sum(), np.median(s), 100*(s>0).mean()))

print('\nBODY cap at its cut (r=0) -- buried inside the bust?  (want negative)')
m = np.abs(rb) < 0.5
s = sg(bv[m], tt, tc, tn)
print('   n=%d  exposed(>0) %.2f%%  median %+.2f  p99 %+.2f  max %+.2f mm'
      % (m.sum(), 100*(s>0).mean(), np.median(s), np.quantile(s,.99), s.max()))

print('\nBUST base disc -- buried inside the body?')
m = tv[:,2] < tv[:,2].min()+0.5
s = sg(tv[m], bt, bc, bn)
print('   n=%d  exposed(>0) %.2f%%  median %+.2f  max %+.2f mm'
      % (m.sum(), 100*(s>0).mean(), np.median(s), s.max()))

print('\nwhole bust below the crossing (r < -2) -- how much pokes out of the body?')
m = rt < -2
s = sg(tv[m], bt, bc, bn)
print('   n=%d  outside>0.3mm %.2f%%  p99 %+.2f  max %+.2f mm'
      % (m.sum(), 100*(s>0.3).mean(), np.quantile(s,.99), s.max()))
