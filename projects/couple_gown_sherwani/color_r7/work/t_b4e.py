"""b4 variant e: one designed smooth line along the VISIBLE part of the armhole seam only: the region is a tube (TUBE mm)
round the seam chain between two arc points (the front of the arm, from the armpit front down to just above the fold
under the arm); no snap; the fold (normals turn ~120 deg in 0.4 mm) is left as it was.
usage: t_b4e.py IN_DIR OUT_NPZ SIGMA TUBE"""
import sys, time
sys.path.insert(0, '.')
import numpy as np
from scipy.spatial import cKDTree
import r6, crop, csmooth, audit
GOLD, SKIN = r6.GOLD, r6.SKIN
ind, outp, sig, TUBE = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
C = np.array((3.0, 4.0, 66.0)); R = 7.0
A0, A1 = np.array((1.74, 2.22, 68.08)), np.array((4.40, 3.19, 64.64))     # arc ~4 mm and ~9 mm of the r6 seam
d = r6.load(f'{ind}/bride.npz')
def f(sub):
    V, F, L = sub["v"], sub["f"], sub["l"]; cen = V[F].mean(1)
    chs = [c for c in audit.chains(V, F, L, GOLD, SKIN, np.r_[C - R, C + R][[0, 3, 1, 4, 2, 5]]) if c["length"] > 10]
    P = max(chs, key=lambda c: c["length"])["P"]
    i0 = int(np.argmin(np.linalg.norm(P - A0, axis=1))); i1 = int(np.argmin(np.linalg.norm(P - A1, axis=1)))
    seg = P[min(i0, i1):max(i0, i1) + 1]
    dd, _ = cKDTree(seg).query(cen, distance_upper_bound=TUBE)
    reg = np.isfinite(dd)
    fixed = r6.design_fixed(V, F, sub["protect"], grow=0.15, cen=cen)
    s2, info = csmooth.smooth_line(sub, reg, GOLD, SKIN, sigma=sig, select=lambda c: c["length"] > 2.0,
                                   name="b4e", fixed=fixed, speck=0.1)
    V, F = s2["v"], s2["f"]; cen = V[F].mean(1)
    dd, _ = cKDTree(seg).query(cen, distance_upper_bound=TUBE + 0.3)
    s2 = dict(s2); s2["l"] = r6.clean_specks(V, F, s2["l"], np.isfinite(dd), [GOLD, SKIN], 0.1, keep=s2["cap"])
    return s2
t = time.time()
d, _ = crop.on_crop(d, C, R + 1.5, f)
print('seconds', round(time.time() - t, 1), r6.edge_stats(d["f"]))
r6.save(outp, d)
