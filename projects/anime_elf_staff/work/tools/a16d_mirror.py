"""A16d: mirror eye_L's lower-outer black corner shape onto eye_R (front view, face frame, i9_mirror2d style):
a -> -a, then similarity (rotation + scale clipped to +-10 %) mapping mirrored (iris centre, apex) onto eye_R's.
Paint black on eye_R below thetaW=30 deg from its apex, outside its sphere-opening edge (clip = one smoothed cut),
fill enclosed skin pockets.  IN OUT"""
import sys, json, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools")); sys.path.insert(0, "tools")
import hmap, rv
from pipeline import conforming_cut as CC
SK, BK, WH = 0, 1, 2; PPM = 60
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]; SPH = json.load(open("a9_spheres.json")); INFO = {}
# eye_L dark-grey patch check (face front px 170-200 x 415-440)
ids, _ = rv.Look(V.astype(np.float32), F.astype(np.int32), np.zeros(len(F), np.int16)).ids(o - 3.0 * ev, 17, 0, 0, 1100, 900)
f_ = ids[415:440, 170:200].ravel(); f_ = f_[f_ >= 0]; INFO["eyeL_patch_labels"] = {int(k): int(v) for k, v in zip(*np.unique(lb[f_], return_counts=True))}
D = {}
for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"])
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
    apex = np.array([AA.ravel()[k], BB.ravel()[k]]); th = phi - phi.ravel()[k]
    sector = (th >= -110) & (th <= 30) & (rr < 7.5) & hit
    D[nm] = dict(g=g, hfi=hfi, LB=LB, AA=AA, BB=BB, Sd=Sd, Em=Em, sector=sector, ic=ic, apex=apex, ctr=ctr, half=half, cs=cs, rs=rs_, hit=hit)
L, R = D["eye_L"], D["eye_R"]
ML = (L["LB"] == BK) & L["sector"] & (L["Sd"] > 0)
# similarity: mirrored L (a -> -a) -> R
mi = lambda p: np.array([-p[0], p[1]])  # noqa: E731
vL = mi(L["apex"]) - mi(L["ic"]); vR = R["apex"] - R["ic"]
sc = float(np.clip(np.linalg.norm(vR) / np.linalg.norm(vL), 0.9, 1.1)); ang = np.arctan2(vR[1], vR[0]) - np.arctan2(vL[1], vL[0])
INFO.update(scale=round(sc, 3), rot_deg=round(float(np.degrees(ang)), 2))
ca, sa = np.cos(-ang), np.sin(-ang)
# inverse map R pixels -> L window
q = np.stack([R["AA"] - R["ic"][0], R["BB"] - R["ic"][1]], -1) / sc
q = np.stack([ca * q[..., 0] - sa * q[..., 1], sa * q[..., 0] + ca * q[..., 1]], -1) + mi(L["ic"])
aL, bL = -q[..., 0], q[..., 1]
jL = ((aL - (L["ctr"][0] - L["half"])) * PPM - .5); iL = (((L["ctr"][1] + L["half"]) - bL) * PPM - .5)
MR = ndi.map_coordinates(ML.astype(float), [iL, jL], order=1, cval=0.0) > 0.5
LBR = R["LB"]; secR = R["sector"]; SdR = R["Sd"]
MR &= secR & (SdR > 0)
solid = (MR | (LBR == BK) | R["Em"] | (LBR == WH)) & secR
fill = ndi.binary_fill_holes(solid) & secR & (LBR == SK) & (SdR > 0)
alW = ((LBR == WH) & (SdR > 0) & (SdR < 0.15)).astype(np.float32)
T = (MR | fill) & ((LBR == SK) | (alW > 0)); T = ndi.gaussian_filter(T.astype(float), 0.08 * PPM) > 0.5; T &= secR & (SdR > 0) & ((LBR == SK) | (alW > 0))
INFO["eye_R_target_px_mm2"] = round(float(T.sum() / PPM ** 2), 3); INFO["eye_R_pocket_fill_px_mm2"] = round(float(fill.sum() / PPM ** 2), 3)
g, hfi = R["g"], R["hfi"]
S = ndi.gaussian_filter((ndi.distance_transform_edt(~T) - ndi.distance_transform_edt(T)) / PPM, 0.03 * PPM)
near = ndi.binary_dilation(T, iterations=int(0.25 * PPM)).astype(np.float32); secf = secR.astype(np.float32)
vis = lambda P: ((P - o) @ en > hmap.sample(hfi, g, P, -99.0) - 0.8) & (hmap.sample(near, g, P, 0.0) > 0.5)  # noqa: E731
vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, g, V[vm], 9.0)
V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
vm = vis(V); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(S, g, V[vm], 9.0); fS = s_[F].mean(1); Cf = V[F].mean(1)
insec = (hmap.sample(secf, g, Cf, 0.0) > 0.5) & (np.abs(np.linalg.norm(Cf - R["cs"], axis=1) - R["rs"]) < 1.2)
okW = hmap.sample(alW, g, Cf, 0.0) > 0.5
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
tt = vm[F].all(1) & (fS < 0) & insec & ((lb == SK) | ((lb == WH) & okW))
lb[tt] = BK; PROT[tt] = True; INFO["eye_R_to_black_mm2"] = round(float(ar[tt].sum()), 3)
# mismatch: mirrored L outline vs final R black outline (in R sector, outside Em)
fin = (np.where(R["hit"], lb[np.clip(hmap.grid(V, F, np.ones(len(F), bool) & (np.abs((V[F].mean(1) - o) @ eu - R["ctr"][0]) < 8.5) & (np.abs((V[F].mean(1) - o) @ ev - R["ctr"][1]) < 8.5) & ((V[F].mean(1) - o) @ en > -8), o, eu, ev, en, ab=R["ctr"], half=R["half"], ppm=PPM)["fid"], 0, None)], -1) == BK) & secR & (SdR > 0)
MRo = MR ^ ndi.binary_erosion(MR); FO = fin ^ ndi.binary_erosion(fin)
if MRo.any() and FO.any():
    dt = ndi.distance_transform_edt(~FO) / PPM; dd = dt[MRo]; INFO["mismatch_p50_mm"] = round(float(np.percentile(dd, 50)), 3); INFO["mismatch_p95_mm"] = round(float(np.percentile(dd, 95)), 3)
print(INFO, flush=True)
np.savez(sys.argv[2], v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB, parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
json.dump(INFO, open("a16d_mirror.json", "w"), indent=1)
