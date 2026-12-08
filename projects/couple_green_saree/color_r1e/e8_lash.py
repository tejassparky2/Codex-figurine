"""r1e E8: bride lash top (BRIEF fault 8).  Measured first (work/p16.py, 50 px/mm face-frame grid on bride_e7):
both eyes PASS RULES 4.10 (opening ~1.45 mm high, iris r ~0.87 = 0.60 x opening, lash 0.4-0.55 mm, irises within
0.06 / 0.09 mm of the opening centres = same gaze); the only fault = a ~0.1 mm hump on the lash TOP at the inner end of
both lashes (|a| 2.6-3.4 mm, sharpest on her right = viewer's left).  Fix (trim only): the lash top profile b_top(a)
from the grid, Gaussian-smoothed along a (SIG mm, the hump replaced by its neighbours' trend: columns in the hump window
are interpolated from outside it); conforming cut along b = b_top_s(a) on black faces in the window; black above -> skin.
usage: e8_lash.py in.npz out.npz"""
import sys, os, json
import numpy as np
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r1e, hmap  # noqa
sys.path.insert(0, str(r1e.r1d.ROOT / "scripts"))
from face_trace import cut_split  # noqa
PPM = 50; SIG = float(os.environ.get("SIG", 0.15)); WIN = (2.55, 3.45); HUMP = (2.75, 3.2)
z = r1e.load(sys.argv[1], "bride"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
cap = z["cap"].astype(bool); src = z["src"]
o, eu, ev, en, _ = r1e.frame("bride")
g = hmap.grid(V, F, ~cap, o, eu, ev, en, ab=(0.0, 0.0), half=7.0, ppm=PPM)
fid = g["fid"]; Lg = np.where(fid >= 0, L[np.clip(fid, 0, None)], -1)
info = {}
prof = {}
for sgn in (-1, 1):
    aa, tops = [], []
    for j in range(Lg.shape[1]):
        am = np.nanmedian(g["a"][:, j]) if np.isfinite(g["a"][:, j]).any() else np.nan
        if not (2.3 < sgn * am < 5.6):
            continue
        bb = g["b"][:, j]; m = np.isfinite(bb) & (bb > -0.5) & (bb < 1.4) & (Lg[:, j] == 1)
        if m.any():
            aa.append(sgn * am); tops.append(bb[m].max())
    aa = np.array(aa); tops = np.array(tops); o_ = np.argsort(aa); aa, tops = aa[o_], tops[o_]
    hump = (aa > HUMP[0]) & (aa < HUMP[1])
    t2 = tops.copy(); t2[hump] = np.interp(aa[hump], aa[~hump], tops[~hump])
    ts = gaussian_filter1d(t2, SIG * PPM)
    prof[sgn] = (aa, ts)
    info["eye_%+d" % sgn] = {"hump_max_mm": round(float((tops - ts)[hump].max()), 3)}
C0 = V[F].mean(1) - o
fa_ = C0 @ eu; fb_ = C0 @ ev
sv = np.full(len(V), np.nan)
q = V - o; va, vb = q @ eu, q @ ev
win_f = np.zeros(len(F), bool)
for sgn, (aa, ts) in prof.items():
    wf = (sgn * fa_ > WIN[0]) & (sgn * fa_ < WIN[1]) & (fb_ > 0.3) & (fb_ < 1.2) & (C0 @ en > -3) & np.isin(L, [0, 1])
    win_f |= wf
vin = np.zeros(len(V), bool); vin[F[win_f].ravel()] = True
vout = np.zeros(len(V), bool); vout[F[~win_f].ravel()] = True
for sgn, (aa, ts) in prof.items():
    m = vin & ~vout & (sgn * va > WIN[0] - 0.1) & (sgn * va < WIN[1] + 0.1)
    sv[m] = vb[m] - np.interp(sgn * va[m], aa, ts)
V, F, arrs, nc = cut_split(V, F, sv, [L, cap, src, win_f], tmin=0.06)
L, cap, src, win_f = arrs; L = L.copy()
s2 = np.full(len(V), np.nan); s2[:len(sv)] = sv; s2[len(sv):] = 0.0
fv = s2[F]
with np.errstate(invalid="ignore"):
    fm = np.nanmean(fv, 1)
trim = win_f & (L == 1) & np.isfinite(fv).all(1) & (fm > 0)
A = r1e.areas(V, F)
L[trim] = 0
info["trim_black_to_skin_mm2"] = round(float(A[trim].sum()), 4); info["cut_faces"] = int(nc)
z.update({"V": V, "f": F.astype(np.int32), "l": L.astype(np.int16), "cap": cap, "src": src})
r1e.save(sys.argv[2], z, "bride")
json.dump(info, open(sys.argv[2] + ".json", "w"), indent=1); print(json.dumps(info))
