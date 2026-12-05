import sys, numpy as np, r6, crop, revaxis
import speed
part, at = sys.argv[1], np.array([float(x) for x in sys.argv[2].split(',')])
d = r6.load(sys.argv[3])
V, F, fid, vid = speed.crop(d['v'], d['f'], at, 12.0)
cap = d['cap'][fid]; cen = V[F].mean(1); N, A = r6.normals(V, F)
a, dd, rr, info = revaxis.fit_limb(cen, N, A, at, ~cap, log=print)
print('RESULT', a.round(2), dd.round(3), round(rr, 2), info)
np.save(sys.argv[4], np.r_[a, dd, rr])
