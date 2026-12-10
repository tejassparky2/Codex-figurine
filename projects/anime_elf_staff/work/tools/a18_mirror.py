"""A18 (owner circle on the viewer's-LEFT eye = eye_L: white sliver through the outer-corner lash, ragged lower lash with skin
bites, uneven white under the iris). Mirror the GOOD eye_R's outer corner + lower lash + lower white onto eye_L in 2D (face
frame, a -> -a, similarity fitted by iris centre + apex, scale clipped +-10 %), from a16d_mirror.py (which went L -> R).
Sector on eye_L: th = phi - phi_apex in [TH0, TH1] (outer corner round to under the iris), r < 7.5 mm; iris disc untouched.
Clay rules: inside the eyeball-sphere opening -> white (black only where the mirrored eye_R is black, i.e. its liner);
outside the opening -> black where the mirrored eye_R is black, else skin. Two conforming cuts (black outline, opening edge),
no hairlines. IN OUT"""
import sys, json, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools")); sys.path.insert(0, "tools")
import hmap
from pipeline import conforming_cut as CC
SK, BK, WH = 0, 1, 2; PPM = 60; TH0, TH1 = float(os.environ.get("TH0", "-150")), float(os.environ.get("TH1", "60"))
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
EXTRA = [k for k in z.files if k not in ("v", "f", "l")]; ARR = [z[k] for k in EXTRA]
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]; SPH = json.load(open("a9_spheres.json")); INFO = {}
def win(nm, V, F, lb):
    e = EJ[nm]; out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"])
    cs, rs_ = np.array(SPH[nm]["c"]), float(SPH[nm]["r"]); RES0 = 0.08 if nm == "eye_L" else 0.3
    ctr = (ic[0] + out * 1.5, ic[1] - 0.5); half = 7.0
    rl = V[F].mean(1) - o; keep = (np.abs(rl @ eu - ctr[0]) < half + 1.5) & (np.abs(rl @ ev - ctr[1]) < half + 1.5) & (rl @ en > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); hit = g["fid"] >= 0; Wg = g["W"]
    hf = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan))); hfi = np.where(hit, hf, -99.0)
    jj, ii = np.meshgrid(np.arange(Wg), np.arange(Wg)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
    LB = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1); res = np.where(hit, np.linalg.norm(np.nan_to_num(g["P"]) - cs, axis=2) - rs_, 9.0)
    rr = np.hypot(AA - ic[0], BB - ic[1]); phi = np.degrees(np.arctan2(BB - ic[1], (AA - ic[0]) * out))
    msk = (res < RES0) & hit; lab, _ = ndi.label(msk); ci = np.unique(lab[(rr < 1.0) & msk]); Em = ndi.binary_fill_holes(np.isin(lab, ci[ci > 0]))
    Sd = ndi.gaussian_filter((ndi.distance_transform_edt(~Em) - ndi.distance_transform_edt(Em)) / PPM, 0.08 * PPM)
    edge = (np.abs(Sd) < 1.0 / PPM) & (np.abs(phi) < 80); k = np.argmax(np.where(edge, rr, -1))
    apex = np.array([AA.ravel()[k], BB.ravel()[k]]); th = ((phi - phi.ravel()[k]) + 180) % 360 - 180
    sector = (phi >= TH0) & (phi <= TH1) & (rr < 7.5) & hit     # A18-2: outward angle (0 = outer horizontal, -90 = under the iris)
    return dict(g=g, hfi=hfi, LB=LB, AA=AA, BB=BB, Sd=Sd, Em=Em, sector=sector, ic=ic, Ri=Ri, apex=apex, ctr=ctr, half=half, cs=cs, rs=rs_, hit=hit, rr=rr)
L, R = win("eye_R", V, F, lb), win("eye_L", V, F, lb)     # L = SOURCE (good eye_R), R = TARGET (eye_L): names kept from a16d
# A18-2: TRUE mirror across the perpendicular bisector of the two iris centres (scale 1; the eye_L apex sat on the white
# sliver and pushed the a16d similarity to its 1.1 clip, leaving a black ring round the iris)
nn = L["ic"] - R["ic"]; nn = nn / np.linalg.norm(nn); mm = (L["ic"] + R["ic"]) / 2
PQ = np.stack([R["AA"], R["BB"]], -1); dpq = (PQ - mm) @ nn; Q = PQ - 2 * dpq[..., None] * nn
aL, bL = Q[..., 0], Q[..., 1]
jL = ((aL - (L["ctr"][0] - L["half"])) * PPM - .5); iL = (((L["ctr"][1] + L["half"]) - bL) * PPM - .5)
srcB = (L["LB"] == BK) & (L["rr"] > L["Ri"] + 0.08); srcW = (L["LB"] == WH) & (L["rr"] > L["Ri"] + 0.08)
MB = ndi.map_coordinates(ndi.gaussian_filter(srcB.astype(float), 0.05 * PPM), [iL, jL], order=1, cval=0.0) > 0.5
MW = ndi.map_coordinates(ndi.gaussian_filter(srcW.astype(float), 0.05 * PPM), [iL, jL], order=1, cval=0.0) > 0.5
INFO.update(source="eye_R", target="eye_L", mirror="bisector of the iris centres, scale 1")
iris = R["rr"] < R["Ri"] + 0.05; sec = R["sector"] & ~iris; Em = R["Em"]
TB = sec & MB; TB = ndi.binary_opening(ndi.binary_closing(TB, iterations=3), iterations=2) & sec      # one solid shape, no specks
TB = ndi.binary_fill_holes(TB | ~sec) & sec                                                           # no skin bites inside the black
TW = sec & MW & ~TB; TW = ndi.binary_opening(ndi.binary_closing(TW, iterations=3), iterations=2) & sec & ~TB
SW = ndi.gaussian_filter((ndi.distance_transform_edt(~TW) - ndi.distance_transform_edt(TW)) / PPM, 0.04 * PPM)
INFO["target_black_mm2"] = round(float(TB.sum() / PPM ** 2), 3)
g, hfi = R["g"], R["hfi"]; near = ndi.binary_dilation(sec, iterations=int(0.3 * PPM)).astype(np.float32); secf = sec.astype(np.float32)
vis = lambda P: ((P - o) @ en > hmap.sample(hfi, g, P, -99.0) - 0.8) & (hmap.sample(near, g, P, 0.0) > 0.5)  # noqa: E731
for S2 in (ndi.gaussian_filter((ndi.distance_transform_edt(~TB) - ndi.distance_transform_edt(TB)) / PPM, 0.04 * PPM), SW):
    vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S2, g, V[vm], 9.0)
    V, F, arrs, _ = CC.split(V, F, sv, [lb] + ARR); lb, ARR = arrs[0], arrs[1:]
vm = vis(V); Cf = V[F].mean(1); vf = vm[F].all(1)
sB = hmap.sample(ndi.gaussian_filter((ndi.distance_transform_edt(~TB) - ndi.distance_transform_edt(TB)) / PPM, 0.04 * PPM), g, Cf, 9.0)
sE = hmap.sample(SW, g, Cf, 9.0); insec = (hmap.sample(secf, g, Cf, 0.0) > 0.5) & (np.abs(np.linalg.norm(Cf - R["cs"], axis=1) - R["rs"]) < 1.5)
irF = np.hypot((Cf - o) @ eu - R["ic"][0], (Cf - o) @ ev - R["ic"][1]) < R["Ri"] + 0.05
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
phF = np.degrees(np.arctan2((Cf - o) @ ev - R['ic'][1], -((Cf - o) @ eu - R['ic'][0])))     # outward angle for eye_L (outer = -a)
sel = vf & insec & ~irF; new = np.where(sB < 0, BK, np.where(sE < 0, WH, SK)); new[(lb == BK) & (phF > 20)] = BK   # accepted upper lashes stay black
ch = sel & (new != lb)
for a_, b_ in ((SK, BK), (WH, BK), (BK, WH), (SK, WH), (BK, SK), (WH, SK)):
    INFO[f"{a_}->{b_}_mm2"] = round(float(ar[ch & (lb == a_) & (new == b_)].sum()), 3)
lb[sel] = new[sel]
print(INFO, flush=True)
d = dict(v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16)); d.update({k: a for k, a in zip(EXTRA, ARR)})
np.savez(sys.argv[2], **d); json.dump(INFO, open("a18_mirror.json", "w"), indent=1)
