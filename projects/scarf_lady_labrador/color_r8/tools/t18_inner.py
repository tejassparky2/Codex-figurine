"""t18_inner.py IN.npz OUT.npz [RAD=0.6] : r8e, owner circle (c) 2026-12-21: her LEFT eye INNER corner (env EYE=r) = a clean pointed white,
the lash starting cleanly.  Black inside the designed almond (f3 S_A < 0) within RAD mm of the inner corner, outside the disc iris, is lash
paint spilled into the corner -> white, with a conforming cut along the almond outline there (face_trace.cut_split via f3)."""
import sys, os, json
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
os.environ.setdefault("IRIS_DA", "0.46")
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
RAD = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6; s = os.environ.get("EYE", "r")
dj = json.load(open(os.environ["DISC"]))[s]["disc_fit"]; IR = float(os.environ.get("IRIS_R", 0.92))
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); extra = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
o, eu, ev, en = fgrid.frame(); C = V[F].mean(1); q = C - o; keep = (np.abs(q @ eu) < 14) & (np.abs(q @ ev) < 4) & (np.linalg.norm(q, axis=1) < 16)
info = {}; g = fgrid.grid(V, F, keep, o, eu, ev, en, *f3.WIN, f3.PPM); D, _ = f3.design_all(g["a"], g["b"], info); d_ = D[s]
SA = ndi.gaussian_filter(f3.sdf(d_["alm"]), f3.BLUR * f3.PPM); hfill = np.where(np.isfinite(g["h"]), g["h"], -99.0)
ai, bi = f3.EYES[s]["inner"]
fk = [k for k in extra if len(extra[k]) == len(F)]; arrs = [L] + [extra[k] for k in fk]
qv = V - o; aV, bV, hV = qv @ eu, qv @ ev, qv @ en; hm = fgrid.sample(hfill, g, V, -99)
vm = np.flatnonzero((np.hypot(aV - ai, bV - bi) < RAD + 0.1) & (hV > hm - 0.4)); sv = np.full(len(V), np.nan); sv[vm] = fgrid.sample(SA, g, V[vm], 9.0)
V, F, arrs, ncut = f3.cut_split(V, F, sv, arrs, tmin=0.06); L = arrs[0]
C = V[F].mean(1); q = C - o; ac, bc, hc = q @ eu, q @ ev, q @ en; hm = fgrid.sample(hfill, g, C, -99); sA = fgrid.sample(SA, g, C, 9.0); A1 = f3.areas(V, F)
m = (np.hypot(ac - ai, bc - bi) < RAD) & (hc > hm - 0.3) & (L == 1) & (sA < 0) & (np.hypot(ac - dj["a"], bc - dj["b"]) > IR + 0.03)
TIP = float(os.environ.get("TIP", 0.3)); m2 = (np.hypot(ac - ai, bc - bi) < TIP) & (hc > hm - 0.3) & (L == 1) & (sA >= 0)   # lash start moved off the corner tip
NUB = float(os.environ.get("NUB", 0)); m3 = (np.hypot(ac - ai, bc - bi) < NUB) & (hc > hm - 0.3) & (L == 0) & (sA < float(os.environ.get("NUB_OUT", 0.05)))   # r8f: skin nub at the white tip -> white
L[m] = 2; L[m2] = 0; L[m3] = 2; print("lash tip black->skin mm2", round(float(A1[m2].sum()), 4), "corner skin nub->white mm2", round(float(A1[m3].sum()), 4)); print(json.dumps({"eye": s, "cuts": int(ncut), "black->white_mm2": round(float(A1[m].sum()), 4)}))
out = {"v": V, "f": F.astype(np.int32), "l": L.astype(np.int16)}
for k, arr in zip(fk, arrs[1:]): out[k] = arr
for k in extra:
    if k not in out: out[k] = extra[k]
np.savez(sys.argv[2], **out)
