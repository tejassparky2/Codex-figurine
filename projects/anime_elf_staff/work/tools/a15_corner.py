"""A15: eye_L outer corner: the black|white line = the A9 sphere silhouette. In a 0.15 mm band around the current
white/black boundary in the outer corner, white = smoothed(res < RES0) (gaussian 0.06 mm), black otherwise; WH<->BK only.
IN OUT"""
import sys, json, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
from pipeline import conforming_cut as CC
SK, BK, WH = 0, 1, 2; PPM = 60
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
e = json.load(open("a3b_eyes.json"))["eyes"]["eye_L"]; S = json.load(open("a9_spheres.json"))["eye_L"]; cs, rs_ = np.array(S["c"]), float(S["r"])
ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"]); out = -1.0; ctr = (ic[0] - 0.8, ic[1] + 0.5); half = 8.0
rl = V[F].mean(1) - o; keep = (np.abs(rl @ eu - ctr[0]) < half + 1.5) & (np.abs(rl @ ev - ctr[1]) < half + 1.5) & (rl @ en > -8)
g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); hit = g["fid"] >= 0; Wg = g["W"]
hf = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan))); hfi = np.where(hit, hf, -99.0)
jj, ii = np.meshgrid(np.arange(Wg), np.arange(Wg)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
rr = np.hypot(AA - ic[0], BB - ic[1]); side = (AA - ic[0]) * out; LB = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1)
res = np.where(hit, np.linalg.norm(np.nan_to_num(g["P"]) - cs, axis=2) - rs_, 9.0)
RES0 = float(os.environ.get("RES0", "0.08"))
zone = hit & (side > Ri + 0.3) & (BB < ic[1] + 0.5) & (BB > ic[1] - 3.5) & (rr < 7.5)
band = zone & ndi.binary_dilation(LB == WH, iterations=9) & ndi.binary_dilation(LB == BK, iterations=9) & ((LB == WH) | (LB == BK))
on = ndi.gaussian_filter((res < RES0).astype(float), 0.06 * PPM) > 0.5
want = np.where(band, on, LB == WH)   # white wanted
Tw = ndi.binary_opening(want & (zone), iterations=2) | (want & ~zone)
# signed distance of the wanted-white set, smoothed
Sd = ndi.gaussian_filter((ndi.distance_transform_edt(~Tw) - ndi.distance_transform_edt(Tw)) / PPM, 0.05 * PPM)
nearf = ndi.binary_dilation(band, iterations=6).astype(np.float32)
vis = lambda P: ((P - o) @ en > hmap.sample(hfi, g, P, -99.0) - 0.8) & (hmap.sample(nearf, g, P, 0.0) > 0.5)  # noqa: E731
vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(Sd, g, V[vm], 9.0)
V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
vm = vis(V); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(Sd, g, V[vm], 9.0); fS = s_[F].mean(1); inz = vm[F].all(1)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
tb = inz & (fS > 0) & (lb == WH); tw = inz & (fS < 0) & (lb == BK)
lb[tb] = BK; lb[tw] = WH; PROT[tb | tw] = True
print({"white_to_black_mm2": round(float(ar[tb].sum()), 3), "black_to_white_mm2": round(float(ar[tw].sum()), 3), "band_px_mm2": round(float(band.sum() / PPM ** 2), 3)})
np.savez(sys.argv[2], v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB, parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
