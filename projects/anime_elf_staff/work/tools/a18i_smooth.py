"""A18i: smooth the FRONT outer edge of eye_L's white crescent inside the A18g corner zone. Zone = faces A18g (inset 0.5)
turned white -> black, plus eye_L white within 0.6 mm of them (shell +-0.3 mm, any depth). Front view = face-frame (a, b)
grid. Edge = outermost sclera-white radius per angle round the iris centre; ONE LSQ cubic spline r(phi) (4 interior knots)
over the zone angles plus anchor bins on the untouched edge above and below (weight 8, so it joins them tangentially).
Zone faces inside the curve -> WHITE, outside -> BLACK. No new cuts. Only faces that were white in BASE may change.
python tools/a18i_smooth.py BASE A18G OUT"""
import sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import LSQUnivariateSpline
from scipy.spatial import cKDTree
from skimage.morphology import skeletonize
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools")); sys.path.insert(0, "tools")
import hmap
SK, BK, WH = 0, 1, 2; PPM = 60; NB, ANCH = 2.0, 14.0           # phi bin deg, anchor span deg each side
z0 = np.load(sys.argv[1]); zg = np.load(sys.argv[2]); V = zg["v"].astype(np.float64); F = zg["f"].astype(np.int64)
l0 = z0["l"].astype(np.int64); lb = zg["l"].astype(np.int64).copy(); lg = lb.copy(); assert len(l0) == len(lb)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
e = json.load(open("a3b_eyes.json"))["eyes"]["eye_L"]; S = json.load(open("a9_spheres.json"))["eye_L"]
ic = np.array(e["iris_c_ab"]); Ri = float(e["iris_r"]); cs, rs = np.array(S["c"]), float(S["r"])
Cf = V[F].mean(1); rl = Cf - o; aF, bF = rl @ eu, rl @ ev; rF = np.hypot(aF - ic[0], bF - ic[1])
phF = np.degrees(np.arctan2(bF - ic[1], -(aF - ic[0])))                       # 0 = outer corner (-a), + = up
res_ = np.abs(np.linalg.norm(Cf - cs, axis=1) - rs); shell = res_ < 0.6   # 0.6: the 0.3 shell left white slivers visible in the front view
chg = (l0 == WH) & (lg == BK)
eyeW0 = (l0 == WH) & (aF < 0) & (rF > Ri + 0.05) & (rF < 7.5) & shell
near = np.zeros(len(F), bool); idx = np.where(eyeW0)[0]
dd, _ = cKDTree(Cf[chg]).query(Cf[idx], distance_upper_bound=0.6); near[idx[np.isfinite(dd)]] = True
zone = (chg | near) & eyeW0
p0, p1 = np.percentile(phF[chg], [0.5, 99.5]); INFO = dict(zone_faces=int(zone.sum()), zone_phi=[round(p0, 1), round(p1, 1)])
def grid(lb_, half=7.5):
    ctr = (ic[0] - 1.5, ic[1]); keep = (np.abs(aF - ctr[0]) < half + 1.5) & (np.abs(bF - ctr[1]) < half + 1.5) & (rl @ en > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); hit = g["fid"] >= 0; Wg = g["W"]
    jj, ii = np.meshgrid(np.arange(Wg), np.arange(Wg)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
    LB = np.where(hit, lb_[np.clip(g["fid"], 0, None)], -1); rr = np.hypot(AA - ic[0], BB - ic[1])
    return LB, rr, np.degrees(np.arctan2(BB - ic[1], -(AA - ic[0])))
def edge(LB, rr, ph):
    w = (LB == WH) & (rr < 7.5); labs, n = ndi.label(w); seed = np.unique(labs[w & (rr < Ri + 0.4)]); scl = np.isin(labs, seed[seed > 0])
    bins = np.arange(p0 - ANCH, p1 + ANCH + NB, NB); out = []
    for b0 in bins:
        m = scl & (ph >= b0) & (ph < b0 + NB); out.append(rr[m].max() if m.any() else np.nan)
    return bins + NB / 2, np.array(out)
LBg, rr, ph = grid(lg); LB0, _, _ = grid(l0)
ph_c, rg = edge(LBg, rr, ph); _, r0 = edge(LB0, rr, ph)
anch = (ph_c < p0) | (ph_c > p1)
y = np.where(anch, r0, rg); w = np.where(anch, 8.0, 1.0); ok = np.isfinite(y)
x, y, w = ph_c[ok], y[ok], w[ok]
kn = np.linspace(p0, p1, 6)[1:-1]
sp = LSQUnivariateSpline(x, y, kn, w=w, k=3)
zb = (x >= p0) & (x <= p1); yt = y.copy()
for it in range(40):                       # lower-envelope fit: in the zone the curve may not pass outside the A18g edge (+35 stays closed)
    over = zb & (sp(x) > y - 0.01)
    if not over.any(): break
    yt = np.where(over, yt - (sp(x) - y + 0.02), yt); sp = LSQUnivariateSpline(x, yt, kn, w=w, k=3)
INFO["envelope_iters"] = it
INFO["spline_resid_zone_mm"] = round(float(np.abs(sp(x) - y)[(x >= p0) & (x <= p1)].max()), 3)
INFO["spline_resid_anchor_mm"] = round(float(np.abs(sp(x) - y)[(x < p0) | (x > p1)].max()), 3)
ins = zone & (rF < sp(np.clip(phF, x.min(), x.max()))) & (lg == WH)   # hard guard: never black -> white
new = lb.copy(); new[zone] = np.where(ins[zone], WH, BK)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
INFO.update(black_to_white_mm2=round(float(ar[zone & (lg == BK) & (new == WH)].sum()), 3), white_to_black_mm2=round(float(ar[zone & (lg == WH) & (new == BK)].sum()), 3))
ch0 = new != l0
INFO.update(DIFF_vs_base_non_white=int((ch0 & (l0 != WH)).sum()), DIFF_vs_base_eye_R=int((ch0 & (aF > 0)).sum()), DIFF_vs_base_iris=int((ch0 & (rF < Ri + 0.05)).sum()))
LBn, _, _ = grid(new); INFO["front_white_lost_vs_base_mm2"] = round(float(((LB0 == WH) & (LBn != WH)).sum()) / PPM ** 2, 3)
# notch measure: edge radius per 1-deg bin in the zone, max |second difference| (mm)
def rough(LB):
    global NB
    nb0 = NB; NB = 1.0; c, r = edge(LB, rr, ph); NB = nb0; m = (c >= p0) & (c <= p1) & np.isfinite(r); r = r[m]
    return round(float(np.abs(np.diff(r, 2)).max()), 3) if len(r) > 3 else None
INFO.update(edge_rough_base=rough(LB0), edge_rough_a18g=rough(LBg), edge_rough_new=rough(LBn))
za = np.load("figure_a10.npz"); Va, Fa = za["v"].astype(float), za["f"].astype(np.int64)
def gridA():
    ra = Va[Fa].mean(1) - o; ctr = (ic[0] - 1.5, ic[1]); half = 7.5
    keep = (np.abs(ra @ eu - ctr[0]) < half + 1.5) & (np.abs(ra @ ev - ctr[1]) < half + 1.5) & (ra @ en > -8)
    g = hmap.grid(Va, Fa, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); hit = g["fid"] >= 0
    return np.where(hit, za["l"].astype(np.int64)[np.clip(g["fid"], 0, None)], -1)
LBA = gridA(); sk = skeletonize((LBA == BK) & (rr > Ri + 0.3) & (rr < 8.0))
tips = sk & (ndi.convolve(sk.astype(int), np.ones((3, 3), int), mode="constant") - 1 == 1); ty, tx = np.nonzero(tips); INFO["spike_tips"] = int(len(ty))
for tag, L_ in (("base", LB0), ("after", LBn)): INFO[f"spike_tips_not_black_{tag}"] = int((~ndi.binary_dilation(L_ == BK, iterations=2)[ty, tx]).sum())
print(INFO, flush=True)
dd_ = {k: zg[k] for k in zg.files}; dd_["l"] = new.astype(zg["l"].dtype); np.savez(sys.argv[3], **dd_); json.dump(INFO, open("a18i_smooth.json", "w"), indent=1)
np.save("a18i_front_grids.npy", np.stack([LB0, LBg, LBn]).astype(np.int8))
