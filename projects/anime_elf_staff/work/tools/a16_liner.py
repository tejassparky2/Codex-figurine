"""A16: designed outer-corner liner per eye. Eyeball E = component (with the iris) of the A9-sphere mask res < RES0,
SDF smoothed (gaussian SM mm). Band = 0 < d_out(E) < W mm in the mirrored sector phi in [P0, P1] (deg, 0 = outward,
+ = up). Band: skin/white -> black. Inside E in the sector (rr > Ri+0.1, phi in [P0, PW]): skin/black -> white.
Two smoothed cuts (E edge, band outer edge). Same parameters mirrored on both eyes.  IN OUT"""
import sys, json, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
from pipeline import conforming_cut as CC
SK, BK, WH = 0, 1, 2; PPM = 60; E_ = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
W, SM, P0, P1, PW = E_("W", "0.45"), E_("SM", "0.12"), E_("P0", "-80"), E_("P1", "50"), E_("PW", "25")
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]; SPH = json.load(open("a9_spheres.json")); INFO = {}
for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"])
    ctr = (ic[0] + out * 0.8, ic[1] + 0.5); half = 8.0; cs, rs_ = np.array(SPH[nm]["c"]), float(SPH[nm]["r"])
    rl = V[F].mean(1) - o; keep = (np.abs(rl @ eu - ctr[0]) < half + 1.5) & (np.abs(rl @ ev - ctr[1]) < half + 1.5) & (rl @ en > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); hit = g["fid"] >= 0; Wg = g["W"]
    hf = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan))); hfi = np.where(hit, hf, -99.0)
    jj, ii = np.meshgrid(np.arange(Wg), np.arange(Wg)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
    rr = np.hypot(AA - ic[0], BB - ic[1]); LB = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1)
    res = np.where(hit, np.linalg.norm(np.nan_to_num(g["P"]) - cs, axis=2) - rs_, 9.0)
    RES0 = E_("RES0_" + nm, "0.08" if nm == "eye_L" else "0.2")
    m = (res < RES0) & (rr < 7.0); lab, _ = ndi.label(m); c0 = lab[ii == ii, ][0] if False else 0
    ci = np.unique(lab[(rr < Ri * 0.5) & m]); Em = np.isin(lab, ci[ci > 0]); Em = ndi.binary_fill_holes(Em)
    Sd = ndi.gaussian_filter((ndi.distance_transform_edt(Em) - ndi.distance_transform_edt(~Em)) / PPM * -1, SM * PPM)   # <0 inside E
    phi = np.degrees(np.arctan2(BB - ic[1], (AA - ic[0]) * out))
    sec = (phi > P0) & (phi < P1) & (rr > Ri + 0.1)
    band = sec & (Sd > 0) & (Sd < W); inE = sec & (Sd < 0) & (phi < PW) & (Sd > -1.2)
    INFO[nm] = dict(band_px_mm2=round(float(band.sum() / PPM ** 2), 3), inE_px_mm2=round(float(inE.sum() / PPM ** 2), 3))
    near = ndi.binary_dilation(sec & (Sd < W + 0.3) & (Sd > -1.5), iterations=3).astype(np.float32); secf = sec.astype(np.float32)
    vis = lambda P: ((P - o) @ en > hmap.sample(hfi, g, P, -99.0) - 0.8) & (hmap.sample(near, g, P, 0.0) > 0.5)  # noqa: E731
    TP = E_("TAPER", "20")
    tw_ = lambda ph: W * np.clip((ph - P0) / TP, 0, 1)  # noqa: E731
    def vphi(P):
        q = P - o; return np.degrees(np.arctan2(q @ ev - ic[1], (q @ eu - ic[0]) * out))
    for off in (0, 1):
        vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(Sd, g, V[vm], 9.0) - (tw_(vphi(V[vm])) if off else 0.0)
        V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    vm = vis(V); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(Sd, g, V[vm], 9.0); fS = s_[F].mean(1); inz = vm[F].all(1)
    C = V[F].mean(1) - o; fa, fb = C @ eu, C @ ev; fphi = np.degrees(np.arctan2(fb - ic[1], (fa - ic[0]) * out)); frr = np.hypot(fa - ic[0], fb - ic[1])
    fsec = inz & (fphi > P0) & (fphi < P1) & (frr > Ri + 0.1)
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    tb = fsec & (fS > 0) & (fS < tw_(fphi)) & np.isin(lb, [SK, WH]); tw = fsec & (fS < 0) & (fS > -1.2) & (fphi < PW) & np.isin(lb, [SK, BK])
    lb[tb] = BK; lb[tw] = WH; PROT[tb | tw] = True
    INFO[nm].update(to_black_mm2=round(float(ar[tb].sum()), 3), to_white_mm2=round(float(ar[tw].sum()), 3))
    print(nm, INFO[nm], flush=True)
np.savez(sys.argv[2], v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB, parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
json.dump(INFO, open("a16_liner.json", "w"), indent=1)
