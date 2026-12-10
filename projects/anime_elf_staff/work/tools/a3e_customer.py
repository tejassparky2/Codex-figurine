"""Customer hero: a3e figure + staff, FRONT, filament colours, soft lit (no AO), plain light sweep, no labels."""
import sys, numpy as np
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0]); import rv
fz, sz = np.load("figure_a3e.npz"), np.load("staff_a3b_col.npz")
FL = fz["l"].astype(np.int16).copy(); FL[FL == 5] = 3
SL = sz["l"].astype(np.int16).copy(); SL[np.isin(sz["kind"], [2, 3])] = 3
AV = np.vstack([fz["v"], sz["v"]]); AF = np.vstack([fz["f"], sz["f"] + len(fz["v"])]); AL = np.r_[FL, SL]
lk = rv.Look(AV, AF, AL)
lo, hi = AV.min(0), AV.max(0); c = (lo + hi) / 2; half = float(hi[2] - lo[2]) / 2 * 1.04
for yw, nm in ((0, "front"), (-20, "3q")):
    im, _ = lk.shot(c, half, yaw=yw, elev=0, W=1400, mode="lit", Hh=2400)
    im.save(f"renders/customer_hero_{nm}.png")
print("ok")
