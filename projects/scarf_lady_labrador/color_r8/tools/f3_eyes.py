"""f3_eyes.py IN.npz OUT.npz [--design-only] : her two eyes with the PROVEN semi-real method (RULES 4.10, PROVEN C3), a port of
couple_green_saree/color_r1e/e2_eyes.py (owner approved the groom r1e eyes) into her MEASURED face frame (work/frame_r8.json, f0_frame.py).
Measured on the grey sculpt in that frame (f1_look.py / f1b_depth.py / f1c_prof.py pictures, work/look_eR.jpg, look_eL.jpg, depth2.jpg):
  her right eye (a<0): outer corner (-6.77,-0.45), inner (-2.18,-0.35), upper lid margin apex b +0.50, lower lid b -0.63
  her left  eye (a>0): inner corner (4.40,-0.03), outer (9.05,0.38), upper apex b +0.78, lower b -0.08
 (r7 measured in the rt6 view, ~30 deg off her face: her left almond came out 0.25 mm tall at the inner end.)
Design = ONE almond shape (mean width, upper/lower lid heights of the two eyes), mirrored, each placed on its own sculpted corners;
iris r = 0.58 x opening height (opening < 1.8 mm), the same in both eyes, centred in each almond (same gaze, white both sides), clipped
by the lids; upper lash = band of constant width LASH mm outside the upper lid curve, ends cut square; nothing black on the lower lid;
no catchlight.  Reset first: black / white faces in each eye zone (not brows) -> skin; then face_trace.cut_split along the design and
label (white / black) every face-on visible face inside it; faces hidden under the lid bevel (deeper than DEPTH, up to DEEP) that were
already black / white take the design colour too (no skin under the lids)."""
import sys, os, json, time
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
import cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fgrid  # noqa
sys.path.insert(0, str(fgrid.ROOT / "scripts")); from face_trace import cut_split  # noqa
SK, BK, WH = 0, 1, 2
PPM = 80; WIN = (-9.6, 10.6, -2.4, 2.6)
LASH = float(os.environ.get("LASH", 0.42)); LASH_T0 = float(os.environ.get("LASH_T0", 0.0))   # r8b: 0 = lash from the inner corner (r3n groom); r8 had 0.12 = 0.14 mm of white with no lash
LASH_TAPER = float(os.environ.get("LASH_TAPER", 0.15))   # r8b: lash width grows from 40 % at the inner corner to full at t = LASH_TAPER
IRIS_DA = float(os.environ.get("IRIS_DA", 0.0))           # r8b: gaze = BOTH irises shifted the same way in +a (her left, toward the dog), mm (PROVEN_METHODS C3; art: +0.10 x W)
DEEPFIX = int(os.environ.get("DEEPFIX", 0))               # r8b: black faces in the zone that the face-on view cannot see (under the lids) and that the design does not make black -> white inside the almond, skin outside (the black slits between her right lower-lid teeth at L35 / L60)
DEPTH = float(os.environ.get("DEPTH", 0.35)); DEEP = float(os.environ.get("DEEP", 1.0))
IRIS_K = float(os.environ.get("IRIS_K", 0.58)); BLUR = 0.03; OUT_KEEP = float(os.environ.get("OUT_KEEP", 0.9)); TAIL = float(os.environ.get("TAIL", 0.6)); TAIL_ANG = float(os.environ.get("TAIL_ANG", 22.0)); BROW_GAP = float(os.environ.get("BROW_GAP", 0.55))
EYES = {"l": dict(inner=(-2.18, -0.35), outer=(-6.77, -0.45), up=0.50, lo=-0.63),
        "r": dict(inner=(4.40, -0.03), outer=(9.05, 0.38), up=0.78, lo=-0.08)}
PAL = [(230, 186, 168), (28, 28, 32), (244, 244, 242), (1, 56, 123), (255, 204, 51), (140, 151, 157), (215, 202, 171), (241, 179, 192)]


def sdf(m):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM


def prof(t):
    return np.clip(4 * t * (1 - t), 0, 1) ** 0.85


def areas(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


def design_all(A2, B2, info):
    par = {}
    for s, e in EYES.items():
        (ai, bi), (ao, bo) = e["inner"], e["outer"]; cm = 0.5 * (bi + bo)
        par[s] = dict(W=abs(ao - ai), Hu=e["up"] - cm, Hl=cm - e["lo"])
    Wm = float(np.mean([p["W"] for p in par.values()])); Hu = float(np.mean([p["Hu"] for p in par.values()])); Hl = float(np.mean([p["Hl"] for p in par.values()]))
    OH = Hu + Hl; R = IRIS_K * OH if OH < 1.8 else 0.8 * OH
    info["shape"] = {"width_mm": round(Wm, 3), "upper_mm": round(Hu, 3), "lower_mm": round(Hl, 3), "open_h_mm": round(OH, 3), "iris_r_mm": round(R, 3),
                     "lash_mm": LASH, "per_eye_measured": {k: {kk: round(v, 3) for kk, v in p.items()} for k, p in par.items()}}
    pts = np.c_[A2.ravel(), B2.ravel()]; D = {}
    for s, e in EYES.items():
        (ai, bi), (ao, bo) = e["inner"], e["outer"]; amid = 0.5 * (ai + ao); sg = np.sign(ao - ai)
        a_in, a_out = amid - sg * Wm / 2, amid + sg * Wm / 2
        chordf = lambda a_, ai=ai, bi=bi, ao=ao, bo=bo: bi + (bo - bi) * ((a_ - ai) / (ao - ai))  # noqa
        t = (A2 - a_in) / (a_out - a_in); up = chordf(A2) + Hu * prof(t); lo = chordf(A2) - Hl * prof(t)
        alm = (t > 0) & (t < 1) & (B2 < up) & (B2 > lo)
        aI = amid + IRIS_DA; tI = (aI - a_in) / (a_out - a_in)
        ic = (float(aI), float(chordf(aI) + 0.5 * (Hu - Hl) * prof(tI)))
        iris = (np.hypot(A2 - ic[0], B2 - ic[1]) < R) & alm; white = alm & ~iris
        tt = np.linspace(LASH_T0, 1.0, 600); ac_ = a_in + tt * (a_out - a_in); curve = np.c_[ac_, chordf(ac_) + Hu * prof(tt)]
        d, k = cKDTree(curve).query(pts); d = d.reshape(A2.shape); k = k.reshape(A2.shape)
        tan = np.gradient(curve, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
        along = (A2 - curve[k, 0]) * tan[k, 0] + (B2 - curve[k, 1]) * tan[k, 1]
        endcut = ((k == 0) & (along < 0)) | ((k == len(tt) - 1) & (along > 0))
        wl = LASH * np.clip(0.4 + 0.6 * tt[k] / max(LASH_TAPER, 1e-6), 0, 1) if LASH_TAPER > 0 else LASH
        lash = (d <= wl) & (B2 >= up - 0.01) & ~alm & ~endcut
        if TAIL > 0:      # r8: her sculpted lash comb runs on past both outer corners (up and out, ~22 deg, mirrored): ONE designed tapered tail
            x0, y0 = a_out, float(chordf(a_out)); ang = np.radians(TAIL_ANG); dr = np.array([sg * np.cos(ang), np.sin(ang)]); nr = np.array([-dr[1], dr[0]]); nr *= np.sign(nr[1])
            qa, qb = A2 - x0, B2 - y0; sa = qa * dr[0] + qb * dr[1]; w = qa * nr[0] + qb * nr[1]
            lash |= (sa >= -0.02) & (sa <= TAIL) & (w >= -0.02) & (w <= LASH * (1 - sa / TAIL)) & ~alm
        zone = (t > -0.9 / Wm) & (t < 1.0 + OUT_KEEP / Wm) & (B2 > ic[1] - Hl - 0.9) & (B2 < ic[1] + Hu + 1.0)   # e2: 0.9 mm past both corners (r8 TRIED OUT_KEEP 0 = keep the r7b black on the comb tail: ragged black blobs at e0 / L35 / R35)
        tl = np.linspace(0, 1, 400); al = a_in + tl * (a_out - a_in)
        D[s] = dict(alm=alm, iris=iris, white=white, lash=lash, ic=ic, zone=zone, a_in=a_in, a_out=a_out,
                    up_curve=np.c_[al, chordf(al) + Hu * prof(tl)], lo_curve=np.c_[al, chordf(al) - Hl * prof(tl)], lash_curve=curve)
    return D, R


if __name__ == "__main__":
    t0 = time.time(); info = {}
    z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    extra = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
    o, eu, ev, en = fgrid.frame()
    C0 = V[F].mean(1); keep = np.linalg.norm(C0 - o, axis=1) < 16
    g = fgrid.grid(V, F, keep, o, eu, ev, en, *WIN, PPM); A2, B2 = g["a"], g["b"]
    design, R = design_all(A2, B2, info)
    im = fgrid.shade(V, F, g).astype(float)
    for s, d_ in design.items():
        im[d_["white"]] = 0.45 * im[d_["white"]] + 0.55 * 255; im[d_["iris"]] = 0.4 * im[d_["iris"]]; im[d_["lash"]] = 0.35 * im[d_["lash"]] + 0.65 * np.array([200, 30, 30])
    im = fgrid.gridlines(np.clip(im, 0, 255).astype(np.uint8), g, 0.5)
    cv2.imwrite(sys.argv[2].replace(".npz", "_design.jpg"), im[..., ::-1], [1, 92])
    if "--design-only" in sys.argv:
        print(json.dumps(info, indent=1)); sys.exit(0)

    def abh(P):
        q = P - o; return q @ eu, q @ ev, q @ en
    hfill = np.where(np.isfinite(g["h"]), g["h"], -99.0)
    # ---- reset: non-brow black / white faces in each eye zone, within DEEP of the face-on surface -> skin ----
    c = V[F].mean(1); ac, bc, hc = abh(c); A0 = areas(V, F)
    hmc = fgrid.sample(hfill, g, c, -99)
    zz = np.zeros(len(F), bool)
    for s, d_ in design.items(): zz |= fgrid.sample(d_["zone"].astype(float), g, c, 0.0) > 0.5
    win = keep & zz & (hc > hmc - DEEP)
    idx = np.flatnonzero(win & np.isin(L, [BK, WH])); sub = F[idx]
    M = coo_matrix((np.ones(3 * len(idx)), (np.tile(np.arange(len(idx)), 3), np.r_[sub[:, 0], sub[:, 1], sub[:, 2]])), shape=(len(idx), len(V))).tocsr()
    nc_, comp = connected_components(M @ M.T, directed=False)
    bmin = np.full(nc_, 99.); np.minimum.at(bmin, comp, bc[idx]); carea = np.bincount(comp, A0[idx], nc_)
    apex = {s: float(d_["up_curve"][:, 1].max()) for s, d_ in design.items()}
    amin = np.full(nc_, 99.); np.minimum.at(amin, comp, ac[idx])
    side = np.where(amin < 0, apex["l"], apex["r"]); brow_c = bmin > side + BROW_GAP     # r8: 0.85 (e2) reached her left brow's lower edge (her left lid apex is 0.93)
    reset = np.zeros(len(F), bool); reset[idx[~brow_c[comp]]] = True
    info["reset_to_skin_mm2"] = round(float(A0[reset].sum()), 3)
    info["components"] = [{"bmin": round(float(bmin[i]), 2), "mm2": round(float(carea[i]), 2), "brow": bool(brow_c[i])} for i in np.argsort(-carea)[:8]]
    L0 = L.copy(); L[reset] = SK
    # ---- conforming cuts along the design (vertex SDF, face-on visible, within each eye zone) ----
    for s, d_ in design.items():
        d_["S_E"] = ndi.gaussian_filter(sdf(d_["alm"] | d_["lash"]), BLUR * PPM); d_["S_W"] = ndi.gaussian_filter(sdf(d_["white"]), BLUR * PPM)
    prot = np.zeros(len(F), bool); was = L0.copy()
    names = list(extra.keys()); arrs = [L, was, prot] + [extra[k] for k in names]
    for s, d_ in design.items():
        for nm in ("S_E", "S_W"):
            aV, bV, hV = abh(V)
            vz = fgrid.sample(d_["zone"].astype(float), g, V, 0.0) > 0.5
            hm = fgrid.sample(hfill, g, V, -99)
            vm = np.flatnonzero(vz & (hV > hm - DEPTH) & (np.linalg.norm(V - o, axis=1) < 16))
            sv = np.full(len(V), np.nan); sv[vm] = fgrid.sample(d_[nm], g, V[vm], 9.0)
            V, F, arrs, ncut = cut_split(V, F, sv, arrs, tmin=0.06)
            info.setdefault("cuts", {})[f"{s}_{nm}"] = int(ncut)
    L, was, prot = arrs[0], arrs[1], arrs[2]; extra = dict(zip(names, arrs[3:]))
    c = V[F].mean(1); ac, bc, hc = abh(c); A1 = areas(V, F)
    hm = fgrid.sample(hfill, g, c, -99); near = np.linalg.norm(c - o, axis=1) < 16
    vis = near & (hc > hm - DEPTH); deep = near & ~vis & (hc > hm - DEEP) & np.isin(was, [BK, WH])
    for s, d_ in design.items():
        zf = (fgrid.sample(d_["zone"].astype(float), g, c, 0.0) > 0.5)
        sE = fgrid.sample(d_["S_E"], g, c, 9.0); sW = fgrid.sample(d_["S_W"], g, c, 9.0); lab = np.where(sW < 0, WH, BK)
        m = zf & (sE < 0) & ((vis & np.isin(L, [SK, BK, WH])) | deep)
        L[m] = lab[m]; prot[m] = True
        if DEEPFIX:
            dm = zf & near & ~vis & (L == BK) & ~((sE < 0) & (sW >= 0))
            L[dm] = np.where(sW[dm] < 0, WH, SK); prot[dm] = True; info.setdefault("deepfix_mm2", {})[s] = round(float(A1[dm].sum()), 3)
    chg = L != was
    info["changed_mm2"] = {f"{x}->{y}": round(float(A1[chg & (was == x) & (L == y)].sum()), 3) for x in range(8) for y in range(8) if x != y and (chg & (was == x) & (L == y)).any()}
    info["faces"] = int(len(F)); info["seconds"] = round(time.time() - t0, 1)
    out = {"v": V, "f": F.astype(np.int32), "l": L.astype(np.int16)}
    for k in names: out[k] = extra[k]
    out["protect"] = (np.asarray(extra["protect"]).astype(bool) | prot) if "protect" in extra else prot
    np.savez(sys.argv[2], **out)
    json.dump(info, open(sys.argv[2] + ".json", "w"), indent=1); print(json.dumps(info, indent=1))
