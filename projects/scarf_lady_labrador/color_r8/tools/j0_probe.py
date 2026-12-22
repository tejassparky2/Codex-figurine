"""j0_probe.py MESH.npz : r8j, world coordinates of the features in her face frame (brows, mouth white, eye outer corners)."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fgrid
from scipy import ndimage as ndi
z = np.load(sys.argv[1]); V = z["v"]; F = z["f"].astype(np.int64); L = z["l"]
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); q = C - o; u = q @ eu; v = q @ ev; h = q @ en
near = np.linalg.norm(q, axis=1) < 16
for nm, m in (("brow her right", near & (L == 1) & (u < -1) & (u > -11) & (v > 1.3) & (v < 4.8) & (h > -3)),
              ("brow her left", near & (L == 1) & (u > 1) & (u < 13) & (v > 1.3) & (v < 4.8) & (h > -3)),
              ("mouth white", near & (L == 2) & (v < -4))):
    if not m.any(): print(nm, "none"); continue
    i = np.flatnonzero(m); lo = i[np.argmin(u[i])]; hi = i[np.argmax(u[i])]
    print(nm, "n", m.sum(), "u %.2f..%.2f v %.2f..%.2f" % (u[i].min(), u[i].max(), v[i].min(), v[i].max()), "u-min end", np.round(C[lo], 2), "u-max end", np.round(C[hi], 2), "centre", np.round(C[i].mean(0), 2))
for side, s in (("her right", -1), ("her left", 1)):
    m = near & (L == 1) & (s * u > 2) & (v > -1.5) & (v < 1.6) & (h > -3)
    i = np.flatnonzero(m); k = i[np.argmax(s * u[i])]; print("lash", side, "outer end", np.round(C[k], 2), "u %.2f v %.2f" % (u[k], v[k]))
