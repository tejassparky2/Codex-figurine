"""Find each neck by 2-means on the head tops, then profile that figure alone.

Histogram minima keep failing: at head height the two silhouettes overlap, and
in the upper half the narrowest section is the turban tip, not the neck. So the
two heads are separated by clustering, then each figure's neck is the narrowest
section BETWEEN its chin and its shoulders -- found as the minimum that has a
rise above it, which a turban tip never has.
"""
import sys, numpy as np
from pathlib import Path
from scipy.spatial import ConvexHull
JOB = Path(__file__).resolve().parent
a = np.load(JOB/'aligned.npz'); hv = a['head_v']; bv = a['body_v']

hi = hv[hv[:,2] > hv[:,2].max() - 22]
P = hi[:, :2]
rng = np.random.default_rng(3)
C = P[rng.choice(len(P), 2, replace=False)]
for _ in range(60):
    g = ((P[:,None,:]-C[None])**2).sum(2).argmin(1)
    for k in (0,1):
        if (g==k).any(): C[k] = P[g==k].mean(0)
order = np.argsort(-C[:,0])
C = C[order]
print('head centres (x,y): %s and %s' % (np.round(C[0],2), np.round(C[1],2)), flush=True)

gall = ((hv[:,:2][:,None,:]-C[None])**2).sum(2).argmin(1)
out = {}
for k, nm in ((0,'figure0'), (1,'figure1')):
    w = hv[gall == k]
    rows = []
    for z in np.arange(w[:,2].min()+3, w[:,2].max()-2, 1.0):
        m = np.abs(w[:,2]-z) < 0.5
        Q = w[m][:,:2]
        if len(Q) < 40: continue
        try: A = ConvexHull(Q).volume
        except Exception: continue
        rows.append((z, A))
    zs = np.array([r[0] for r in rows]); As = np.array([r[1] for r in rows])
    # a neck is a local minimum with a clear RISE above it (the head widens)
    best = None
    for i in range(3, len(zs)-4):
        if As[i] == As[max(0,i-3):i+4].min() and As[i+1:i+6].max() > As[i]*1.12:
            if best is None or As[i] < best[1]: best = (zs[i], As[i])
    print('   %s: n=%d  z %.1f..%.1f  neck -> %s'
          % (nm, len(w), w[:,2].min(), w[:,2].max(),
             ('z %.1f (%.0f mm2)' % best) if best else 'none found'), flush=True)
    if best: out[nm] = (float(best[0]), float(C[k][0]))
for nm, (z, x) in out.items():
    print('%s: neck z=%.1f at x=%.1f' % (nm, z, x), flush=True)
