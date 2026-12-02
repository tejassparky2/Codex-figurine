"""How well do body and bust agree in the band where they will be cut and welded?"""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
JOB = Path(__file__).resolve().parent
a = np.load(JOB/'aligned.npz')
tv, bv = a['tripo_v'], a['body_v']
tp = tv[:,2] + .35*tv[:,0]
bp = bv[:,2] + .35*bv[:,0]
print("bust plane-coord p = z+0.35x : %.2f .. %.2f" % (tp.min(), tp.max()))
print("body plane-coord p          : %.2f .. %.2f" % (bp.min(), bp.max()))
for lo, hi in [(104,108),(106,110),(108,112),(110,114)]:
    B = bv[(bp>lo)&(bp<hi)]; T = tv[(tp>lo)&(tp<hi)]
    if len(B) < 50 or len(T) < 50:
        print("band %3d-%3d: body %6d  bust %6d   (too sparse)" % (lo,hi,len(B),len(T))); continue
    d1,_ = cKDTree(T).query(B); d2,_ = cKDTree(B).query(T)
    print("band %3d-%3d: body %6d  bust %6d   body->bust med %.3f p90 %.3f | bust->body med %.3f p90 %.3f mm"
          % (lo,hi,len(B),len(T), np.median(d1), np.quantile(d1,.9),
             np.median(d2), np.quantile(d2,.9)))
