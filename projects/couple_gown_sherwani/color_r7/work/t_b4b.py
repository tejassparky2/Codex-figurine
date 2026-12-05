"""b4 variant: no snap; one designed smooth line along the whole armhole seam (csmooth), then specks.
usage: t_b4b.py IN_DIR OUT_NPZ SIGMA R"""
import sys, time
sys.path.insert(0, '.')
import numpy as np
import r6, crop, csmooth
GOLD, SKIN = r6.GOLD, r6.SKIN
ind, outp, sig, R = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
C = (3.0, 4.0, 66.0)
d = r6.load(f'{ind}/bride.npz')
def f(sub):
    cen = sub["v"][sub["f"]].mean(1)
    reg = r6.ball(sub["v"], sub["f"], C, R, cen)
    fixed = r6.design_fixed(sub["v"], sub["f"], sub["protect"], grow=0.15, cen=cen)
    s2, info = csmooth.smooth_line(sub, reg, GOLD, SKIN, sigma=sig, select=csmooth.near_anchors([(4.2, 2.6, 65.0)], 1.0, 3.0),
                                   name="b4b", fixed=fixed, speck=0.1)
    cen = s2["v"][s2["f"]].mean(1)
    reg = r6.ball(s2["v"], s2["f"], C, R, cen)
    s2 = dict(s2); s2["l"] = r6.clean_specks(s2["v"], s2["f"], s2["l"], reg, [GOLD, SKIN], 0.1, keep=fixed[:0].any() or s2["cap"])
    return s2
t = time.time()
d, _ = crop.on_crop(d, C, R + 1.5, f)
print('seconds', round(time.time() - t, 1), r6.edge_stats(d["f"]))
r6.save(outp, d)
