"""A14 v2. (1) seeded spike: skin faces of the raised clay object at a face-front pixel seed (local frame from the
surface normal, base = grey opening R 0.45 mm, relief > 0.04 mm, component of the seed) -> black, one cut at the foot.
(2) eye_R inner-lower: per column, from the lowest eyeball-white pixel down to the lower-lid crease (max d2h/db2
within 1.2 mm, or the first black), crease smoothed by a deg-3 fit -> skin there = white (one cut).
(3) eye_L outer corner: white faces OFF the A9 sphere (res > RES mm) in the outer-lower corner, touching the lash
black -> black (lash clay), skin enclosed there -> black.  IN, OUT, SEEDS="x,y;x,y" (face-front px), RES."""
import sys, json, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools")); sys.path.insert(0, str(Path(__file__).parent))
import hmap, rv
from pipeline import conforming_cut as CC
_s = open(str(Path(__file__).parent / "a8_objects.py")).read().split("REG = []")[0]; exec("def comps" + _s.split("def comps")[1])
SK, BK, WH = 0, 1, 2; PPM = 60; INFO = {}
z = np.load(os.environ.get("IN")); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]; SPH = json.load(open("a9_spheres.json"))
area = lambda V, F: np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2  # noqa: E731
def fn(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return n
def cut(V, F, sv):
    global lb, RGB, PAR, KIND, PROT
    V, F, arrs, _ = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs; return V, F
# ---------------- (1) seeded spikes
ids, _ = rv.Look(V.astype(np.float32), F.astype(np.int32), np.zeros(len(F), np.int16)).ids(o - 3.0 * ev, 17, 0, 0, 1100, 900)
INFO["spikes"] = []
for sd in [s for s in os.environ.get("SEEDS", "").split(";") if s]:
    px, py = map(int, sd.split(",")); fid = ids[py - 1:py + 2, px - 1:px + 2].ravel(); fid = fid[fid >= 0]
    S0 = V[F[fid]].mean((0, 1)); THS = float(os.environ.get("SPT", "0.12"))
    def disp(V, F):
        C = V[F].mean(1); fs = np.where(np.linalg.norm(C - S0, axis=1) < 2.5)[0]; Fs = F[fs]; vs, inv = np.unique(Fs, return_inverse=True); Fl = inv.reshape(-1, 3)
        e = np.concatenate([Fl[:, [0, 1]], Fl[:, [1, 2]], Fl[:, [2, 0]]]); ek = np.sort(e, 1); u, cnt = np.unique(ek[:, 0] * len(vs) + ek[:, 1], return_counts=True)
        bd = np.zeros(len(vs), bool); bu = u[cnt == 1]; bd[bu // len(vs)] = True; bd[bu % len(vs)] = True
        A = coo_matrix((np.ones(len(e) * 2), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(len(vs),) * 2).tocsr(); A.data[:] = 1; deg = np.asarray(A.sum(1)).ravel()
        X = V[vs].copy(); X0 = X.copy()
        for _ in range(int(os.environ.get("SPI", "300"))): X = np.where(bd[:, None], X0, 0.5 * X + 0.5 * (A @ X) / deg[:, None])
        d = np.full(len(V), -9.0); d[vs] = np.linalg.norm(X0 - X, axis=1); return d
    d = disp(V, F); V, F = cut(V, F, np.where(d > -1, d - THS, np.nan))
    d = disp(V, F); fR = d[F].mean(1); ar = area(V, F); C = V[F].mean(1)
    cand = (d[F] > -1).all(1) & (fR > THS) & (lb == SK); cl = comps(F, cand, len(V))
    k = np.where(cand)[0]; s_f = k[np.argmin(np.linalg.norm(C[k] - S0, axis=1))]; sp = cand & (cl == cl[s_f])
    INFO["spikes"].append(dict(seed=sd, mm2=round(float(ar[sp].sum()), 3), max_relief=round(float(fR[sp].max()), 3), seed_dist=round(float(np.linalg.norm(C[s_f] - S0)), 3)))
    if ar[sp].sum() < float(os.environ.get('SPMAX', '2.0')): lb[sp] = BK; PROT[sp] = True
    print("spike", INFO["spikes"][-1], flush=True)
    if os.environ.get("FOOT", "1") == "1":
        C = V[F].mean(1); kp = (np.linalg.norm(C - S0, axis=1) < 2.5) & ((C - S0) @ en > -1.5)
        g = hmap.grid(V, F, kp, S0, eu, ev, en, ab=(0.0, 0.0), half=1.5, ppm=160); hit = g["fid"] >= 0
        hf = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan))); hfi = np.where(hit, hf, -99.0)
        lap = ndi.laplace(ndi.gaussian_filter(hf, 0.04 * 160)) * 160 ** 2; bar = lap > float(os.environ.get("FLT", "4"))
        LBp = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1); core = hit & sp[np.clip(g["fid"], 0, None)]
        jj, ii = np.meshgrid(np.arange(g["W"]), np.arange(g["W"])); dd = np.hypot(jj - g["W"] / 2, ii - g["W"] / 2) / 160
        reg = hit & (LBp == SK) & ~bar & (dd < 1.2); lab, _ = ndi.label(reg); t = np.unique(lab[ndi.binary_dilation(core, iterations=2) & reg])
        T = np.isin(lab, t[t > 0]); T |= ndi.binary_dilation(T, iterations=3) & bar & (LBp == SK)
        np.savez("a6/a14_dbgS.npz", T=T, bar=bar, LB=LBp, core=core)
        INFO["spikes"][-1]["foot_px_mm2"] = round(float(T.sum() / 160 ** 2), 3)
        if 0 < T.sum() / 160 ** 2 < float(os.environ.get("FOOTMAX", "0.6")):
            Sd = ndi.gaussian_filter((ndi.distance_transform_edt(~T) - ndi.distance_transform_edt(T)) / 160, 0.03 * 160)
            nearf = ndi.binary_dilation(T, iterations=40).astype(np.float32)
            vis = lambda P: ((P - S0) @ en > hmap.sample(hfi, g, P, -99.0) - 0.5) & (hmap.sample(nearf, g, P, 0.0) > 0.5)  # noqa: E731
            vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(Sd, g, V[vm], 9.0); V, F = cut(V, F, sv)
            vm = vis(V); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(Sd, g, V[vm], 9.0); fS = s_[F].mean(1); ar = area(V, F)
            tw = vm[F].all(1) & (fS < 0) & (lb == SK); lb[tw] = BK; PROT[tw] = True; INFO["spikes"][-1]["foot_mm2"] = round(float(ar[tw].sum()), 3)
        print("foot", INFO["spikes"][-1], flush=True)
# ---------------- eye windows
for nm, e in EJ.items():
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"])
    ctr = (ic[0] + out * 0.8, ic[1] + 0.5); half = 8.0
    rl = V[F].mean(1) - o; keep = (np.abs(rl @ eu - ctr[0]) < half + 1.5) & (np.abs(rl @ ev - ctr[1]) < half + 1.5) & (rl @ en > -8)
    g = hmap.grid(V, F, keep, o, eu, ev, en, ab=ctr, half=half, ppm=PPM); hit = g["fid"] >= 0; Wg = g["W"]
    hf = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan))); hfi = np.where(hit, hf, -99.0)
    jj, ii = np.meshgrid(np.arange(Wg), np.arange(Wg)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
    rr = np.hypot(AA - ic[0], BB - ic[1]); LB = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1); side = (AA - ic[0]) * out
    T = np.zeros((Wg, Wg), bool)
    if nm == "eye_R":   # (2)
        cs, rs_ = np.array(SPH[nm]["c"]), float(SPH[nm]["r"]); res = np.where(hit, np.linalg.norm(np.nan_to_num(g["P"]) - cs, axis=2) - rs_, 9.0)
        hs = ndi.gaussian_filter(hf, 0.06 * PPM); lap = ndi.laplace(hs) * PPM ** 2; LT = float(os.environ.get("LAPT", "3"))
        barrier = ndi.binary_dilation(lap > LT, iterations=1)
        eyeW = (LB == WH) & (rr < 6.5) & (rr > Ri + 0.05); labw, _ = ndi.label(eyeW); big = np.bincount(labw.ravel()) / PPM ** 2; big[0] = 0; eyeW = big[labw] > 0.3
        reg = hit & (LB == SK) & ~barrier & (rr < 6.5) & (res < 0.8) & (BB < ic[1] + 0.5) & (side < 1.0)
        lab, _ = ndi.label(reg); t = np.unique(lab[ndi.binary_dilation(eyeW, iterations=2) & reg]); T = np.isin(lab, t[t > 0])
        T = ndi.binary_fill_holes(T | eyeW) & ~eyeW & (LB == SK)
        T |= ndi.binary_dilation(T, iterations=3) & (LB == SK) & barrier
        T |= ndi.binary_closing(T | eyeW, iterations=int(0.15 * PPM)) & (LB == SK) & ~eyeW
        np.savez("a6/a14_dbgT.npz", T=T, reg=reg, barrier=barrier, eyeW=eyeW, LB=LB, res=res)
        INFO[nm + "_region_res_median"] = round(float(np.median(res[T])) if T.any() else -1, 3)
    else:   # (3) eye_L outer corner: off-sphere white touching black
        g9 = g; cs, rs_ = np.array(SPH[nm]["c"]), float(SPH[nm]["r"])
        res = np.where(hit, np.linalg.norm(np.nan_to_num(g9["P"]) - cs, axis=2) - rs_, 9.0)
        RES = float(os.environ.get("RES", "0.12"))
        zone = (side > Ri - 0.3) & (BB < ic[1] + 0.5) & (BB > ic[1] - 4.0) & (rr < 7.5)
        offw = zone & (LB == WH) & (res > RES)
        lab, _ = ndi.label(offw); t = np.unique(lab[ndi.binary_dilation(LB == BK, iterations=2) & offw]); T = np.isin(lab, t[t > 0])
        T = T | (ndi.binary_dilation(T, iterations=4) & zone & (LB == WH) & (res > 0.03))
        INFO[nm + "_res_zone_white_median"] = round(float(np.median(res[zone & (LB == WH)])), 3)
    INFO[nm + "_target_px_mm2"] = round(float(T.sum() / PPM ** 2), 3)
    # (4) enclosed skin pockets at the outer corner (between the lash wing and the lower lashes) -> black
    lapE = ndi.laplace(ndi.gaussian_filter(hf, 0.06 * PPM)) * PPM ** 2; barE = ndi.binary_dilation(lapE > 3, iterations=1)
    zoneO = hit & (side > Ri - 0.3) & (np.abs(BB - ic[1]) < 3.5) & (rr < 7.5)
    regO = zoneO & (LB == SK) & ~barE; lab, nl = ndi.label(regO); TB = np.zeros_like(T)
    edge = ndi.binary_dilation(~zoneO, iterations=2); nearB = ndi.binary_dilation(LB == BK, iterations=3)
    for k in range(1, nl + 1):
        m = lab == k; a_ = m.sum() / PPM ** 2
        if a_ < float(os.environ.get("PKMAX", "2.5")) and a_ > 0.01 and not (m & edge).any() and (m & nearB).any(): TB |= m
    TB |= ndi.binary_dilation(TB, iterations=3) & (LB == SK) & barE
    TB = ndi.binary_closing(TB, iterations=3) & (LB == SK)
    INFO[nm + "_pocket_px_mm2"] = round(float(TB.sum() / PPM ** 2), 3)
    np.savez(f"a6/a14_TB_{nm}.npz", TB=TB, lab=lab, edge=edge, barE=barE, LB=LB, zoneO=zoneO)
    for TT, newl, src in ([(T, WH if nm == "eye_R" else BK, (SK,) if nm == "eye_R" else (WH, SK))] if T.any() else []) + ([(TB, BK, (SK,))] if TB.any() else []):
        S = ndi.gaussian_filter((ndi.distance_transform_edt(~TT) - ndi.distance_transform_edt(TT)) / PPM, 0.04 * PPM)
        nearf = ndi.binary_dilation(TT, iterations=int(0.3 * PPM)).astype(np.float32)
        vis = lambda P: ((P - o) @ en > hmap.sample(hfi, g, P, -99.0) - 0.8) & (hmap.sample(nearf, g, P, 0.0) > 0.5)  # noqa: E731
        vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, g, V[vm], 9.0); V, F = cut(V, F, sv)
        vm = vis(V); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(S, g, V[vm], 9.0); fS = s_[F].mean(1); ar = area(V, F)
        tw = vm[F].all(1) & (fS < 0) & np.isin(lb, src); INFO[f"{nm}_to{newl}_mm2"] = round(float(ar[tw].sum()), 3)
        lb[tw] = newl; PROT[tw] = True
    print(nm, {k: v for k, v in INFO.items() if k.startswith(nm)}, flush=True)
np.savez(os.environ.get("OUT"), v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB, parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
json.dump(INFO, open("a14_fix.json", "w"), indent=1)
