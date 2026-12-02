"""How much of the body's cap would be exposed at each candidate cut height?

A cut only works where the bust COVERS the body's whole cross-section. At the
neck that fails: the body's section there still contains the dupatta and the
bride's braid, which the bust does not reach.
"""
import sys, numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
a = np.load(JOB/'conformed.npz')
hv, hf, bv, bf = a['head_v'], a['head_f'], a['body_v'], a['body_f']
t = hv[hf]; n = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
ln = np.linalg.norm(n, axis=1); k = ln > 1e-12
tc, tn = t[k].mean(1), n[k]/ln[k,None]
tree = cKDTree(tc)
print('bust spans z %.1f .. %.1f' % (hv[:,2].min(), hv[:,2].max()), flush=True)
print('\n z      body cap verts   exposed%%   p99      max', flush=True)
for z0 in (88, 92, 96, 100, 104, 108, 112, 116, 120):
    m = np.abs(bv[:,2]-z0) < 0.5
    if m.sum() < 200: continue
    P = bv[m]
    d, j = tree.query(P)
    s = ((P-tc[j])*tn[j]).sum(1)
    print('%4d      %7d        %5.1f    %+6.2f  %+6.2f'
          % (z0, m.sum(), 100*(s>0).mean(), np.quantile(s,.99), s.max()), flush=True)
