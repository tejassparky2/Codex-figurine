"""Locate each figure's neck: the narrowest horizontal section between head and shoulders."""
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
JOB = Path(__file__).resolve().parent
a = np.load(JOB/'aligned.npz')
tv = a['tripo_v']; bv = a['body_v']

def profile(v, lo, hi, label, split, side):
    print('\n%s -- %s' % (label, side))
    rows = []
    for z in np.arange(lo, hi, 1.0):
        m = (np.abs(v[:,2]-z) < 0.5)
        m &= (v[:,0] < split) if side == 'bride' else (v[:,0] >= split)
        P = v[m][:,:2]
        if len(P) < 30: continue
        try: A = ConvexHull(P).volume
        except Exception: continue
        rows.append((z, len(P), A))
    for z, n, A in rows:
        bar = '#' * int(A/18)
        print('   z %6.1f  n%6d  hull %7.1f mm2  %s' % (z, n, A, bar))
    return rows

split = 2.53
for side in ('bride', 'groom'):
    r = profile(bv, 100, 150, 'BODY', split, side)
    # neck = minimum hull area in the plausible window
    if r:
        zs = np.array([x[0] for x in r]); As = np.array([x[2] for x in r])
        w = (zs > 105) & (zs < 140)
        if w.any():
            print('   -> min hull in 105-140: z=%.1f  A=%.1f mm2'
                  % (zs[w][As[w].argmin()], As[w].min()))
