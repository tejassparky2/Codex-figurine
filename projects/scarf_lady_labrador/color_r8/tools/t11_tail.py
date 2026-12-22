"""t11_tail.py IN.npz OUT.npz [BACK=0.15 RAD=1.7 DZ=0.6] : r8d, repaint both OUTER eye corners after t8_membrane.py.
The membrane collapses the clay fins, but the old paint still follows the fin triangles (ragged black at the corner).  Here, past each
designed outer corner (sg*(a - a_out) > -BACK, within RAD mm of it, outside the designed almond, every non-eyeball face within DZ mm of
the front surface): ONE designed lash tail (f3_eyes.py lash + tapered tail, TAIL 0.6 mm at 22 deg, the r8 design) = black, the rest
= skin, with a conforming cut along the design outline (face_trace.cut_split, as f3).  The lash band before the corner, the eyeball,
the iris and the lower lid inside the almond are never touched."""
import sys, os, json
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
os.environ.setdefault("IRIS_DA", "0.46")
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
BACK = float(sys.argv[3]) if len(sys.argv) > 3 else 0.15; RAD = float(sys.argv[4]) if len(sys.argv) > 4 else 1.7; DZ = float(sys.argv[5]) if len(sys.argv) > 5 else 0.6
ONLY = os.environ.get("ONLY", "lr")
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
extra = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
o, eu, ev, en = fgrid.frame(); info = {}
C0 = V[F].mean(1); keep = np.linalg.norm(C0 - o, axis=1) < 16
g = fgrid.grid(V, F, keep, o, eu, ev, en, *f3.WIN, f3.PPM); D, R = f3.design_all(g["a"], g["b"], info)
hfill = np.where(np.isfinite(g["h"]), g["h"], -99.0)
names = list(extra.keys()); arrs = [L] + [extra[k] for k in names]
reg = {}
for s, d_ in D.items():
    if s not in ONLY: continue
    (ai, bi), (ao, bo) = f3.EYES[s]["inner"], f3.EYES[s]["outer"]; sg = np.sign(ao - ai); aout = d_["a_out"]; cb = bi + (bo - bi) * ((aout - ai) / (ao - ai))
    reg[s] = (sg, aout, cb)
    d_["S_T"] = ndi.gaussian_filter(f3.sdf(d_["lash"]), f3.BLUR * f3.PPM); d_["S_A"] = ndi.gaussian_filter(f3.sdf(d_["alm"]), f3.BLUR * f3.PPM)
    q = V - o; aV, bV, hV = q @ eu, q @ ev, q @ en; hm = fgrid.sample(hfill, g, V, -99)
    vm = np.flatnonzero((np.hypot(aV - aout, bV - cb) < RAD + 0.1) & (sg * (aV - aout) > -BACK - 0.1) & (hV > hm - DZ - 0.1))
    sv = np.full(len(V), np.nan); sv[vm] = fgrid.sample(d_["S_T"], g, V[vm], 9.0)
    V, F, arrs, ncut = f3.cut_split(V, F, sv, arrs, tmin=0.06); info.setdefault("cuts", {})[s] = int(ncut)
L = arrs[0]; extra = dict(zip(names, arrs[1:])); was = L.copy()
c = V[F].mean(1); q = c - o; ac, bc, hc = q @ eu, q @ ev, q @ en; hm = fgrid.sample(hfill, g, c, -99); A1 = f3.areas(V, F)
for s, (sg, aout, cb) in reg.items():
    d_ = D[s]; sA = fgrid.sample(d_["S_A"], g, c, 9.0); sT = fgrid.sample(d_["S_T"], g, c, 9.0)
    m = (np.hypot(ac - aout, bc - cb) < RAD) & (sg * (ac - aout) > -BACK) & (hc > hm - DZ) & (sA >= 0) & np.isin(L, [f3.SK, f3.BK])
    L[m] = np.where(sT[m] < 0, f3.BK, f3.SK)
    CLR = float(os.environ.get("CLEARIN", 0))   # r8d: leftover black specks of the old wing in the lower-lid crease INSIDE the almond near the corner
    if CLR > 0:                                 # (not the designed lash / tail, not the iris on the sculpted disc) -> skin
        dj = json.load(open(os.environ["DISC"]))[s]["disc_fit"]; IR = float(os.environ.get("IRIS_R", 0.92))
        m2 = (np.hypot(ac - aout, bc - cb) < 1.3) & (sg * (ac - aout) > -CLR) & (L == f3.BK) & (sT >= 0.02) & (np.hypot(ac - dj["a"], bc - dj["b"]) > IR + 0.03) & (hc > hm - 1.5)
        L[m2] = f3.SK; info.setdefault("crease_black_to_skin_mm2", {})[s] = round(float(A1[m2].sum()), 3)
    info.setdefault("changed_mm2", {})[s] = {"black->skin": round(float(A1[m & (was == f3.BK) & (L == f3.SK)].sum()), 3),
                                              "skin->black": round(float(A1[m & (was == f3.SK) & (L == f3.BK)].sum()), 3), "tail_black_mm2": round(float(A1[m & (L == f3.BK)].sum()), 3)}
info["faces"] = int(len(F))
out = {"v": V, "f": F.astype(np.int32), "l": L.astype(np.int16)}
for k in names: out[k] = extra[k]
np.savez(sys.argv[2], **out); print(json.dumps({k: info.get(k) for k in ("cuts", "changed_mm2", "crease_black_to_skin_mm2", "faces")}))
