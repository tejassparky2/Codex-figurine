import sys, numpy as np
sys.path.insert(0, r"C:\Users\tejas\Documents\figurines\projects\couple_green_saree\color_r1h")
import h_common as hc
from h_common import r6
for who in ("groom","bride"):
    z = hc.load(who)
    print(who, {k:(v.shape, v.dtype) for k,v in z.items()})
    o,eu,ev,en,_ = hc.frame(who); print(" frame o",np.round(o,2),"eu",np.round(eu,3),"ev",np.round(ev,3),"en",np.round(en,3))
    V,F = z["V"], z["f"]
    C = V[F].mean(1); a,b,h = hc.abh(who,C)
    box = (np.abs(a)<8)&(b>0)&(b<5)&(h>-4)
    e = np.linalg.norm(V[F[box][:,0]]-V[F[box][:,1]],axis=1)
    print(" face-box faces", box.sum(), "edge median", np.median(e), "p90", np.percentile(e,90))
    print(" edges", r6.edge_stats(F))
