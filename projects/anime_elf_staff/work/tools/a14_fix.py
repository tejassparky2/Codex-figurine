"""A14: (1) free-standing lash spikes still skin: raised skin components (3D relief over the R 0.7 opening base > THR)
in the upper/outer eye window, not on the eyeball, max relief > 0.15 mm, 0.03-1.5 mm2 -> black (whole object, walls
included; one cut at the foot).  (2) eye_R inner-lower: skin between the white eyeball and the lower-lid crease
(black-hat of h > 0.01 or wall slope > 2.5 = barrier), connected to the eyeball white, rr < 6.5 -> white (one cut).
usage (cwd work/): IN=figure_a14.npz OUT=figure_a14.npz a14_fix.py"""
import sys, json, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
from pipeline import conforming_cut as CC
_s = open(str(Path(__file__).parent / "a8_objects.py")).read().split("REG = []")[0]; exec(_s.split("z = np.load")[0]); exec("def comps" + _s.split("def comps")[1])
SK, BK, WH = 0, 1, 2; PPM = 60; THR = 0.05; INFO = {}
z = np.load(os.environ.get("IN", "figure_a14.npz"))
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]
area = lambda V, F: np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2  # noqa: E731
for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"])
    ctr = (ic[0] + out * 0.8, ic[1] + 0.5); half = 8.0
    rl = V[F].mean(1) - o; keep = (np.abs(rl @ eu - ctr[0]) < half + 1.5) & (np.abs(rl @ ev - ctr[1]) < half + 1.5) & (rl @ en > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); hit = g["fid"] >= 0; Wg = g["W"]
    hf = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan)))
    s = 2; rs = int(0.7 * PPM / s); yy, xx = np.mgrid[-rs:rs + 1, -rs:rs + 1]
    base = ndi.zoom(ndi.grey_opening(hf[::s, ::s], footprint=xx ** 2 + yy ** 2 <= rs * rs), s, order=1)[:Wg, :Wg]; base = np.where(hit, base, 99.0)
    jj, ii = np.meshgrid(np.arange(Wg), np.arange(Wg)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
    rr = np.hypot(AA - ic[0], BB - ic[1]); LB = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1)
    hfi = np.where(hit, hf, -99.0)
    # ---- (1) spikes
    win = ((rr < 8.0) & (BB > ic[1] - 0.5)).astype(np.float32)
    def rel3(V):
        rv_ = (V - o) @ en; bv = hmap.sample(base, g, V, 99.0); hv = hmap.sample(hfi, g, V, -99.0)
        w = (hmap.sample(win, g, V, 0.0) > 0.5) & (bv < 50) & (rv_ > hv - 1.5); return np.where(w, rv_ - bv, -9.0), w
    r3, w = rel3(V); sv = np.where(w, r3 - THR, np.nan)
    V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    r3, w = rel3(V); fR = r3[F].mean(1); fin = w[F].all(1); ar = area(V, F)
    cand = fin & (fR > THR) & (lb == SK)
    cl = comps(F, cand, len(V)); ca = np.bincount(cl[cand], ar[cand], minlength=cl.max() + 1)
    mx = np.zeros(cl.max() + 1); np.maximum.at(mx, cl[cand], fR[cand])
    spike = cand & (ca[cl] > 0.03) & (ca[cl] < 1.5) & (mx[cl] > 0.15)
    INFO[nm] = dict(spikes_skin_to_black_mm2=round(float(ar[spike].sum()), 3), n_spikes=int(len(np.unique(cl[spike]))))
    lb[spike] = BK; PROT[spike] = True
    # ---- (2) inner-lower eyeball band (eye_R)
    if nm == "eye_R":
        rq = int(0.3 * PPM); y2, x2 = np.mgrid[-rq:rq + 1, -rq:rq + 1]
        bh = ndi.grey_closing(hf, footprint=x2 ** 2 + y2 ** 2 <= rq * rq) - hf
        gy, gx = np.gradient(hf, 1.0 / PPM); barrier = (bh > 0.01) | (np.hypot(gx, gy) > 2.5)
        side = (AA - ic[0]) * out
        reg = hit & (LB == SK) & ~barrier & (rr < 6.5) & (side < 1.0) & (BB < ic[1] + 1.0)
        lab, _ = ndi.label(reg); t = np.unique(lab[ndi.binary_dilation(LB == WH, iterations=2) & reg]); band = np.isin(lab, t[t > 0])
        band = ndi.binary_fill_holes(ndi.binary_closing(band, iterations=2)) & ~barrier & hit
        INFO[nm]["band_px_mm2"] = round(float(band.sum() / PPM ** 2), 3)
        S = ndi.gaussian_filter((ndi.distance_transform_edt(~band) - ndi.distance_transform_edt(band)) / PPM, 0.04 * PPM)
        nearf = ndi.binary_dilation(band, iterations=int(0.3 * PPM)).astype(np.float32)
        vis = lambda P: ((P - o) @ en > hmap.sample(hfi, g, P, -99.0) - 0.8) & (hmap.sample(nearf, g, P, 0.0) > 0.5)  # noqa: E731
        vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, g, V[vm], 9.0)
        V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
        vm = vis(V); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(S, g, V[vm], 9.0); fS = s_[F].mean(1); ar = area(V, F)
        tw = vm[F].all(1) & (fS < 0) & (lb == SK); lb[tw] = WH; PROT[tw] = True
        INFO[nm]["inner_lower_skin_to_white_mm2"] = round(float(ar[tw].sum()), 3)
    print(nm, INFO[nm], flush=True)
np.savez(os.environ.get("OUT", "figure_a14.npz"), v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB, parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
json.dump(INFO, open("a14_fix.json", "w"), indent=1)
