"""A18b (owner circle on the viewer's-LEFT eye = eye_L; no mirror: the eyes' clay is not symmetric). eye_L OWN geometry, minimal:
STEP 1  outer-corner zone (outward angle phi -70..20 deg): white faces OFF the eyeball sphere (|d| > 0.2 mm) -> black lash.
STEP 2  lower white = sphere opening (|d| < 0.2 mm, connected to the iris), closed then opened 0.1 mm -> even crescent.
STEP 3  lower lash = one solid black band just outside the opening: 1.0 mm at the outer corner (phi >= 0), cosine taper to
        0.5 mm under the iris (phi <= -90), up to phi 20 where the accepted upper wing starts. Skin bites inside the band -> black.
        Off-sphere black outside the band -> skin ONLY if it is not lash clay (relief > 0.05 mm = clay, stays black).
Zone = phi in [-150, 20], r < 7.5 mm from the iris centre, iris disc (r < Ri + 0.05) excluded. Upper lashes, iris, catchlight,
eye_R untouched (diffed). Two conforming cuts (opening edge, band edge), no hairlines.
python tools/a18b_band.py IN OUT [STEP]   STEP = 1 (sliver only) or 3 (all)"""
import sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools")); sys.path.insert(0, "tools")
import hmap
from pipeline import conforming_cut as CC
SK, BK, WH = 0, 1, 2; PPM = 60; STEP = int(sys.argv[3]) if len(sys.argv) > 3 else 3
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
EXTRA = [k for k in z.files if k not in ("v", "f", "l")]; ARR = [z[k] for k in EXTRA] + [np.arange(len(F))]
lb0 = lb.copy()
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
e = json.load(open("a3b_eyes.json"))["eyes"]["eye_L"]; S = json.load(open("a9_spheres.json"))["eye_L"]
ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"]); cs, rs = np.array(S["c"]), float(S["r"]); INFO = dict(eye="eye_L (viewer's left)")
ctr = (ic[0] - 1.5, ic[1] - 0.5); half = 7.5
rl = V[F].mean(1) - o; keep = (np.abs(rl @ eu - ctr[0]) < half + 1.5) & (np.abs(rl @ ev - ctr[1]) < half + 1.5) & (rl @ en > -8)
g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); hit = g["fid"] >= 0; W = g["W"]
hf = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan))); hfi = np.where(hit, hf, -99.0)
jj, ii = np.meshgrid(np.arange(W), np.arange(W)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
rr = np.hypot(AA - ic[0], BB - ic[1]); phi = np.degrees(np.arctan2(BB - ic[1], -(AA - ic[0])))      # 0 = outer horizontal (-a), -90 = under the iris
res = np.where(hit, np.linalg.norm(np.nan_to_num(g["P"]) - cs, axis=2) - rs, 9.0)
iris = rr < Ri + 0.05
zone = (phi >= -150) & (phi <= 20) & (rr < 7.5) & hit & ~iris
corner = zone & (phi >= -70)
relief = hf - ndi.grey_opening(hf, size=int(0.7 * PPM)); clay = (relief > 0.05) & hit
# opening = (sphere within 0.2 mm, connected to the iris) OR the painted white (the eye_L sphere fit is off by > 0.2 mm on the
# outer white: A18b step-1 v1 drew black streaks there), closed 0.1 mm, then opened 0.25 mm (white thinner than 0.5 mm = the
# sliver / streaks -> not white), holes filled
LBp = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1)
lab, _ = ndi.label((np.abs(res) < 0.2) & hit); ci = np.unique(lab[(rr < Ri + 0.3) & (np.abs(res) < 0.2)]); SPHm = np.isin(lab, ci[ci > 0])
WH2 = (SPHm | (LBp == WH)) & (rr < 7.5); lab, _ = ndi.label(WH2 | iris); ci = np.unique(lab[iris]); WH2 = np.isin(lab, ci[ci > 0])
k6 = int(0.1 * PPM); Op = ndi.binary_closing(WH2, iterations=k6)
Op = ndi.binary_fill_holes(ndi.binary_opening(Op, structure=ndi.generate_binary_structure(2, 1), iterations=int(0.25 * PPM))) | iris
lab, _ = ndi.label(Op); ci = np.unique(lab[iris]); Op = np.isin(lab, ci[ci > 0]) & ~iris
upper_wh = (phi > 20) & (phi <= 80) & (rr < 7.5) & hit & ~iris        # white-only zone above the 20 deg line (the sliver tongue)
wB = np.where(phi >= 0, 1.0, np.where(phi <= -90, 0.5, 0.5 + 0.5 * np.cos(np.radians(phi))))
dOut = ndi.distance_transform_edt(~Op) / PPM
BAND = zone & ~Op & (dOut < wB); BAND = ndi.binary_closing(BAND, iterations=3) & zone & ~Op
sdf = lambda m: ndi.gaussian_filter((ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM, 0.04 * PPM)  # noqa: E731
S_op, S_band = sdf(Op), sdf(BAND | Op)
near = ndi.binary_dilation(zone | upper_wh, iterations=int(0.3 * PPM)).astype(np.float32)
vis = lambda P: ((P - o) @ en > hmap.sample(hfi, g, P, -99.0) - 0.8) & (hmap.sample(near, g, P, 0.0) > 0.5)  # noqa: E731
if STEP >= 2:
    for S2 in (S_op, S_band):
        vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S2, g, V[vm], 9.0)
        V, F, arrs, _ = CC.split(V, F, sv, [lb] + ARR); lb, ARR = arrs[0], arrs[1:]
ORIG = ARR[-1]; ARR = ARR[:-1]
Cf = V[F].mean(1); vm = vis(V); vf = vm[F].all(1)
aF, bF = (Cf - o) @ eu, (Cf - o) @ ev; rF = np.hypot(aF - ic[0], bF - ic[1]); pF = np.degrees(np.arctan2(bF - ic[1], -(aF - ic[0])))
dsph = np.linalg.norm(Cf - cs, axis=1) - rs
zF = vf & (hmap.sample(zone.astype(np.float32), g, Cf, 0.0) > 0.5) & (rF >= Ri + 0.05) & (pF <= 20) & (np.abs(dsph) < 1.5)
cF = zF & (pF >= -70)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
new = lb.copy()
uF = vf & (hmap.sample(upper_wh.astype(np.float32), g, Cf, 0.0) > 0.5) & (rF >= Ri + 0.05) & (np.abs(dsph) < 1.5)
sOp1 = hmap.sample(sdf(Op), g, Cf, 9.0)
s1 = (cF | uF) & (lb == WH) & (sOp1 > 0); new[s1] = BK; INFO["step1_thin_white_sliver_to_black_mm2"] = round(float(ar[s1].sum()), 3)
if STEP >= 3:
    sOp = hmap.sample(S_op, g, Cf, 9.0); sBd = hmap.sample(S_band, g, Cf, 9.0); clayF = hmap.sample(clay.astype(np.float32), g, Cf, 0.0) > 0.5
    w_ = zF & (sOp < 0) & (np.abs(dsph) < 0.25)                      # lower white: on the sphere, inside the opening
    b_ = zF & (sOp >= 0) & (sBd < 0)                                  # band (skin bites inside -> black)
    s_ = zF & (sBd >= 0) & (lb == BK) & ~clayF & (np.abs(dsph) > 0.2) # off-sphere black outside the band, not clay -> skin
    for nm, m_, lab_ in (("step2_to_white", w_ & (new != WH), WH), ("step3_band_to_black", b_ & (new != BK), BK), ("step3_smear_to_skin_DISABLED_A10_lash", s_ & ~b_ & False, SK)):
        INFO[nm + "_mm2"] = round(float(ar[m_].sum()), 3); new[m_] = lab_
ch = new != lb0[ORIG]
INFO["changed_faces"] = int(ch.sum()); INFO["changed_mm2"] = round(float(ar[ch].sum()), 3)
INFO["DIFF_changed_upper_lash_black_phi_gt_20"] = int((ch & (pF > 20) & (lb0[ORIG] == BK)).sum()); INFO["changed_white_to_black_above_20_mm2"] = round(float(ar[ch & (pF > 20)].sum()), 3)
INFO["DIFF_changed_iris_disc"] = int((ch & (rF < Ri + 0.05)).sum())
INFO["DIFF_changed_eye_R_side_a_gt_0"] = int((ch & (aF > 0)).sum())
INFO["DIFF_changed_outside_zone"] = int((ch & ~zF & ~uF).sum())
lb = new
print(INFO, flush=True)
d = dict(v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16)); d.update({k: a for k, a in zip(EXTRA, ARR)})
np.savez(sys.argv[2], **d); json.dump(INFO, open(f"a18b_band_step{STEP}.json", "w"), indent=1)
