"""f1c_prof.py : per column of each eye (face frame), the lid margins on the grey sculpt = where the surface steps forward
(dh/db extreme) above / below the recessed eyeball.  Prints b_up, b_lo per 0.25 mm column."""
import sys, os
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(__file__)); import fgrid
z = np.load("C:/Users/tejas/Documents/figurines/projects/scarf_lady_labrador/color_r7/work/final_r7b.npz"); V = z["v"].astype(float); F = z["f"].astype(np.int64)
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); keep = np.linalg.norm(C - o, axis=1) < 16
for nm, a0, a1, bc in (("her right", -8.5, -1.5, -0.2), ("her left", 2.5, 9.5, 0.1)):
    g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, -2.0, 1.6, 100); h = ndi.gaussian_filter(np.nan_to_num(g["h"], nan=-9), 2)
    dh = np.gradient(h, axis=0) * 100      # rows go DOWN in b: dh/drow = -dh/db
    B = g["b"][:, 0]; print(nm)
    for a in np.arange(np.ceil(a0 * 4) / 4, a1, 0.25):
        j = int((a - a0) * 100); col = h[:, j]; d = dh[:, j]
        # eyeball bottom = min h within b in [bc-0.9, bc+0.6]
        w = (B > bc - 0.9) & (B < bc + 0.7); i0 = np.flatnonzero(w)[np.argmin(col[w])]
        up = (B > B[i0]) & (B < B[i0] + 1.2); lo = (B < B[i0]) & (B > B[i0] - 1.2)
        iu = np.flatnonzero(up)[np.argmax(-d[up])]; il = np.flatnonzero(lo)[np.argmax(d[lo])]
        print(f"  a {a:6.2f}  eyeball b {B[i0]:6.2f} h {col[i0]:6.2f} | upper margin b {B[iu]:5.2f} (slope {-d[iu]:5.2f}) | lower b {B[il]:5.2f} (slope {d[il]:5.2f}) | open {B[iu]-B[il]:.2f}")
