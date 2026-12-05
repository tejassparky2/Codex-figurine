"""b4 variant d: one designed smooth line along the VISIBLE part of the armhole seam (faces turned like the seam's front,
n . n0 > NMIN), no snap; the fold under the arm (normals turn ~120 deg in 0.4 mm) is left as it was.
usage: t_b4d.py IN_DIR OUT_NPZ SIGMA R NMIN"""
import sys, time
sys.path.insert(0, '.')
import numpy as np
import r6, crop, csmooth
GOLD, SKIN = r6.GOLD, r6.SKIN
ind, outp, sig, R, NMIN = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
C = np.array((3.5, 2.6, 65.6)); N0 = np.array((0.76, -0.62, 0.18)); N0 /= np.linalg.norm(N0)
d = r6.load(f'{ind}/bride.npz')
def f(sub):
    V, F = sub["v"], sub["f"]; cen = V[F].mean(1); nr, _ = r6.normals(V, F)
    reg = r6.ball(V, F, C, R, cen) & (nr @ N0 > NMIN)
    fixed = r6.design_fixed(V, F, sub["protect"], grow=0.15, cen=cen)
    s2, info = csmooth.smooth_line(sub, reg, GOLD, SKIN, sigma=sig, select=lambda c: c["length"] > 2.0,
                                   name="b4d", fixed=fixed, speck=0.1)
    V, F = s2["v"], s2["f"]; cen = V[F].mean(1)
    reg = r6.ball(V, F, C, R, cen)
    s2 = dict(s2); s2["l"] = r6.clean_specks(V, F, s2["l"], reg, [GOLD, SKIN], 0.1, keep=s2["cap"])
    return s2
t = time.time()
d, _ = crop.on_crop(d, C, R + 1.5, f)
print('seconds', round(time.time() - t, 1), r6.edge_stats(d["f"]))
r6.save(outp, d)
