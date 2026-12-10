"""A18e: a16c_liner.py on eye_L ONLY (owner circle A17z), from figure_a18_eye.npz; plus the white tongue ABOVE the liner top
(theta > thetaW, within TONGUE deg) -> black. Generic npz arrays (+ original face index for the diff). Was A16c: designed outer-corner liner in a frame turned to the corner (yaw 35 deg outward), 80 px/mm.
Inner edge = A9 sphere opening edge (res < RES0, SDF smoothed). Width w(theta) around the iris centre, theta from the
apex (farthest eyeball-edge point, + = up): 1.0 at apex -> 0.3 at -70 (cosine) -> 0 at -110; up: 1.0 -> 0 at the wing's
lower edge thetaW (first 10 deg run of black just outside the edge). Black = band + enclosed skin pockets (existing black
kept); nothing changes above thetaW. Skin inside the eyeball edge (within 1.2 mm) -> white. IN OUT"""
import sys, json, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap
from pipeline import conforming_cut as CC
SK, BK, WH = 0, 1, 2; PPM = 80; E_ = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
YAW, WA, WL, SM = E_("YAW", "35"), E_("WA", "1.0"), E_("WL", "0.3"), E_("SM", "0.10")
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
EXTRA = [k for k in z.files if k not in ("v", "f", "l")]; ARR = [z[k] for k in EXTRA] + [np.arange(len(F))]; lb0 = lb.copy(); V0, F0 = V.copy(), F.copy()
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]; SPH = json.load(open("a9_spheres.json")); INFO = {}
def wprof(th, thW):
    w = np.zeros_like(th)
    m = (th >= -70) & (th <= 0); w[m] = WL + (WA - WL) * 0.5 * (1 + np.cos(np.pi * th[m] / 70))
    m = (th >= -110) & (th < -70); w[m] = WL * 0.5 * (1 + np.cos(np.pi * (th[m] + 70) / 40))
    m = (th > 0) & (th <= thW); w[m] = WA * 0.5 * (1 + np.cos(np.pi * th[m] / thW)); return w
for nm, e in [("eye_L", EJ["eye_L"])]:
    out = -1.0 if nm == "eye_L" else 1.0; ic = np.array(e["iris_c_ab"], float); Ri = float(e["iris_r"])
    cs, rs_ = np.array(SPH[nm]["c"]), float(SPH[nm]["r"]); RES0 = E_("RES0_" + nm, "0.08" if nm == "eye_L" else "0.2")
    y = np.radians(YAW); dout = out * eu; n2 = np.cos(y) * en + np.sin(y) * dout; n2 /= np.linalg.norm(n2); e1 = np.cross(ev, n2); e1 /= np.linalg.norm(e1); e2 = np.cross(n2, e1)
    s = np.sign(dout @ e1)
    C = V[F].mean(1); m_ = np.hypot((C - o) @ eu - ic[0], (C - o) @ ev - ic[1]) < 0.15; Pic = C[m_][np.argmax((C[m_] - o) @ en)]
    icn = np.array([(Pic - o) @ e1, (Pic - o) @ e2]); ctr = (icn[0] + s * 3.0, icn[1] - 0.5); half = 6.5
    rl = C - o; keep = (np.abs(rl @ e1 - ctr[0]) < half + 1.5) & (np.abs(rl @ e2 - ctr[1]) < half + 1.5) & (np.linalg.norm(C - Pic, axis=1) < 12)
    g = hmap.grid(V, F, keep, o, e1, e2, n2, ab=ctr, half=half, ppm=PPM); hit = g["fid"] >= 0; Wg = g["W"]
    hf = np.where(hit, g["h"], np.nanmin(np.where(hit, g["h"], np.nan))); hfi = np.where(hit, hf, -99.0)
    jj, ii = np.meshgrid(np.arange(Wg), np.arange(Wg)); AA = ctr[0] - half + (jj + .5) / PPM; BB = ctr[1] + half - (ii + .5) / PPM
    LB = np.where(hit, lb[np.clip(g["fid"], 0, None)], -1); res = np.where(hit, np.linalg.norm(np.nan_to_num(g["P"]) - cs, axis=2) - rs_, 9.0)
    r2 = np.hypot(AA - icn[0], BB - icn[1]); phi = np.degrees(np.arctan2(BB - icn[1], (AA - icn[0]) * s))
    msk = (res < RES0) & hit; lab, _ = ndi.label(msk); ci = np.unique(lab[(r2 < 1.0) & msk]); Em = ndi.binary_fill_holes(np.isin(lab, ci[ci > 0]))
    Sd = ndi.gaussian_filter((ndi.distance_transform_edt(~Em) - ndi.distance_transform_edt(Em)) / PPM, SM * PPM)   # >0 outside
    edge = (np.abs(Sd) < 1.0 / PPM) & (np.abs(phi) < 80); k = np.argmax(np.where(edge, r2, -1)); phA = phi.ravel()[k]
    th = phi - phA
    # wing lower edge: first 10-deg run (going up from the apex) where the ring just outside the edge is black
    ring = (Sd > 0.03) & (Sd < 0.15); thW = 60.0
    for t0 in range(5, 120, 2):
        sel = ring & (th >= t0) & (th < t0 + 10)
        if sel.sum() > 20 and (LB[sel] == BK).mean() > 0.9: thW = float(t0); break
    w = wprof(th, thW); sector = (th >= -110) & (th <= thW)
    band = sector & (Sd > 0) & (Sd < w) & hit
    blk = (band | (LB == BK)) & hit
    solid = blk | (Em & hit) | (LB == WH)
    fill = ndi.binary_fill_holes(solid & sector) & sector & (LB == SK) & ~Em
    alW = ((LB == WH) & ndi.binary_dilation(Em, iterations=int(0.15 * PPM))).astype(np.float32)
    T = (band | fill) & ((LB == SK) | (alW > 0)); Tw = Em & sector & (Sd > -1.2) & (LB == SK) & (r2 > 0.9 * Ri)
    TG = E_('TONGUE', '70'); WW = (LB == WH) & hit & (r2 > Ri + 0.05); WWo = ndi.binary_opening(WW, structure=ndi.generate_binary_structure(2, 1), iterations=int(E_('TOPEN', '0.35') * PPM))
    Tt = WW & ~WWo & (th > thW) & (th < thW + TG)   # the THIN white tongue above the liner top (bulk white survives the opening)
    T = T | Tt; INFO.setdefault(nm, {})
    INFO[nm].update(tongue_px_mm2=round(float(Tt.sum() / PPM ** 2), 3), apex_phi=round(float(phA), 1), thetaW=thW, band_px_mm2=round(float(band.sum() / PPM ** 2), 3), pocket_fill_px_mm2=round(float(fill.sum() / PPM ** 2), 3), skin_to_white_px_mm2=round(float(Tw.sum() / PPM ** 2), 3))
    # apex width in 3D: outer band edge near the apex vs the inner-edge polyline
    iA = np.unravel_index(k, Sd.shape); dirn = np.array([np.cos(np.radians(phA)) * s, np.sin(np.radians(phA))])
    pin = g["P"][iA]; aa = AA[iA] + dirn[0] * WA; bb = BB[iA] + dirn[1] * WA
    jo, io = int((aa - (ctr[0] - half)) * PPM), int(((ctr[1] + half) - bb) * PPM); pout = g["P"][io, jo]
    EP = g["P"][edge & hit]; INFO[nm]["apex_width_3d_mm"] = round(float(np.min(np.linalg.norm(EP - pout, axis=1))), 3) if np.isfinite(pout).all() else -1
    INFO[nm]["apex_width_2d_mm"] = WA
    ok = []
    for TT, newl, src in ((T, BK, (SK, WH)), (Tw, WH, (SK,))):
        if not TT.any(): continue
        S = ndi.gaussian_filter((ndi.distance_transform_edt(~TT) - ndi.distance_transform_edt(TT)) / PPM, 0.03 * PPM)
        near = ndi.binary_dilation(TT, iterations=int(0.25 * PPM)).astype(np.float32); secf = ((sector | Tt) & hit).astype(np.float32)
        vis = lambda P: ((P - o) @ n2 > hmap.sample(hfi, g, P, -99.0) - 0.8) & (hmap.sample(near, g, P, 0.0) > 0.5)  # noqa: E731
        vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, g, V[vm], 9.0)
        V, F, arrs, _ = CC.split(V, F, sv, [lb] + ARR); lb, ARR = arrs[0], list(arrs[1:])
        vm = vis(V); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(S, g, V[vm], 9.0); fS = s_[F].mean(1)
        Cf = V[F].mean(1); insec = hmap.sample(secf, g, Cf, 0.0) > 0.5
        ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
        okW = hmap.sample(alW, g, Cf, 0.0) > 0.5; insec &= np.abs(np.linalg.norm(Cf - cs, axis=1) - rs_) < E_('RESMAX', '1.2')
        tt = vm[F].all(1) & (fS < 0) & ((lb == SK) | ((lb == WH) & (okW | (hmap.sample(Tt.astype(np.float32), g, Cf, 0.0) > 0.5)) & (WH in src))) & np.isin(lb, src) & insec
        lb[tt] = newl; INFO[nm][f"to{newl}_mm2"] = round(float(ar[tt].sum()), 3)
    # post: skin pockets enclosed by the black shape (in this frame) and changes above thetaW
    print(nm, INFO[nm], flush=True)
ORIG = ARR[-1]; ARR = ARR[:-1]; Cf = V[F].mean(1); aF, bF = (Cf - o) @ eu, (Cf - o) @ ev
icL = np.array(EJ["eye_L"]["iris_c_ab"]); RiL = float(EJ["eye_L"]["iris_r"]); rF = np.hypot(aF - icL[0], bF - icL[1])
ch = lb != lb0[ORIG]; D_ = INFO["eye_L"]
D_["DIFF_upper_lash_black_changed"] = int((ch & (lb0[ORIG] == BK)).sum()); D_["DIFF_iris_catchlight_changed"] = int((ch & (rF < RiL + 0.05)).sum())
D_["DIFF_eye_R_changed"] = int((ch & (aF > 0)).sum()); D_["DIFF_brow_changed"] = int((ch & (bF > icL[1] + RiL + 1.5)).sum())
D_["changed_mm2"] = round(float((np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2)[ch].sum()), 3)
print(D_, flush=True)
d = dict(v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16)); d.update({k: a_ for k, a_ in zip(EXTRA, ARR)}); np.savez(sys.argv[2], **d)
json.dump(INFO, open("a18e_liner.json", "w"), indent=1)
