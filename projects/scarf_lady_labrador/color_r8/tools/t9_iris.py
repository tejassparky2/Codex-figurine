"""t9_iris.py IN.npz OUT.npz IRIS_R : r8d, BIGGER irises (owner 2026-12-20: "What is that iris why that small please compare with art
and other semi realistic model").  r8 used R = IRIS_K x opening (0.58 x 0.99 = 0.577 mm): d/W 0.25 on her narrow smiling almond (W 4.62).
Measured d/W: art 0.35 (her right) / 0.39 (her left); approved r3n groom 0.47 / 0.49; eye_rules semi_real wants 0.40-0.50.
Only the iris / white split INSIDE the designed almond changes: the same f3_eyes.py design with the new radius (same centre and gaze,
IRIS_DA 0.46), a conforming cut along the new circle (face_trace.cut_split, as f3), then faces inside the almond that are black or
white now (visible, or hidden under a lid within DEEP) get white / black from the new circle.  Skin, lash, tail, lids: untouched."""
import sys, os, json
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import fgrid
RNEW = float(sys.argv[3])
os.environ.setdefault("IRIS_DA", "0.46"); os.environ["IRIS_K"] = str(RNEW / 0.994)      # OH = Hu + Hl = 0.752 + 0.242 (mean almond)
import importlib.util
sp_ = importlib.util.spec_from_file_location("f3", os.path.join(HERE, "f3_eyes.py")); f3 = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(f3)
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
extra = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
o, eu, ev, en = fgrid.frame(); info = {}
C0 = V[F].mean(1); keep = np.linalg.norm(C0 - o, axis=1) < 16
g = fgrid.grid(V, F, keep, o, eu, ev, en, *f3.WIN, f3.PPM); D, R = f3.design_all(g["a"], g["b"], info)
print("design iris r", round(R, 3), "shape", info["shape"])
DISC = os.environ.get("DISC")          # r8d (owner circled the clay: "It had right"): centres of the SCULPTED discs from t10_disc.py disc.json
if DISC:
    dj = json.load(open(DISC))
    for s, d_ in D.items():
        ca, cb = dj[s]["disc_fit"]["a"], dj[s]["disc_fit"]["b"]; d_["ic"] = (ca, cb)
        d_["iris"] = (np.hypot(g["a"] - ca, g["b"] - cb) < RNEW) & d_["alm"]; d_["white"] = d_["alm"] & ~d_["iris"]
        print(f"eye {s}: iris centre from the sculpted disc ({ca}, {cb}), r {RNEW}")
hfill = np.where(np.isfinite(g["h"]), g["h"], -99.0)
names = list(extra.keys()); arrs = [L] + [extra[k] for k in names]
for s, d_ in D.items():
    d_["S_I"] = ndi.gaussian_filter(f3.sdf(d_["iris"]), f3.BLUR * f3.PPM); d_["S_A"] = ndi.gaussian_filter(f3.sdf(d_["alm"]), f3.BLUR * f3.PPM)
    q = V - o; hV = q @ en; hm = fgrid.sample(hfill, g, V, -99)
    vz = fgrid.sample(d_["alm"].astype(float), g, V, 0.0) > 0.0
    vz = ndi.binary_dilation(d_["alm"], iterations=4); vz = fgrid.sample(vz.astype(float), g, V, 0.0) > 0.5
    vm = np.flatnonzero(vz & (hV > hm - f3.DEEP) & (np.linalg.norm(V - o, axis=1) < 16))
    sv = np.full(len(V), np.nan); sv[vm] = fgrid.sample(d_["S_I"], g, V[vm], 9.0)
    V, F, arrs, ncut = f3.cut_split(V, F, sv, arrs, tmin=0.06); info.setdefault("cuts", {})[s] = int(ncut)
L = arrs[0]; extra = dict(zip(names, arrs[1:])); was = L.copy()
c = V[F].mean(1); q = c - o; hc = q @ en; hm = fgrid.sample(hfill, g, c, -99); A1 = f3.areas(V, F)
for s, d_ in D.items():
    sA = fgrid.sample(d_["S_A"], g, c, 9.0); sI = fgrid.sample(d_["S_I"], g, c, 9.0)
    m = (sA < 0) & np.isin(L, [f3.BK, f3.WH]) & (hc > hm - f3.DEEP) & (np.linalg.norm(c - o, axis=1) < 16)
    L[m] = np.where(sI[m] < 0, f3.BK, f3.WH)
    info.setdefault("changed_mm2", {})[s] = {"white->black": round(float(A1[m & (was == f3.WH) & (L == f3.BK)].sum()), 3),
                                              "black->white": round(float(A1[m & (was == f3.BK) & (L == f3.WH)].sum()), 3)}
info["faces"] = int(len(F))
out = {"v": V, "f": F.astype(np.int32), "l": L.astype(np.int16)}
for k in names: out[k] = extra[k]
np.savez(sys.argv[2], **out); json.dump(info, open(sys.argv[2] + ".json", "w"), indent=1); print(json.dumps({k: info[k] for k in ("cuts", "changed_mm2", "faces")}))
