"""color_r1c c1: eyes, brows and moustache TRACED TO THE SCULPT (owner 2026-12-10: "trace to geometry not matching to
photo ... like how glass frame of family been colored"), on color_r1b/final_r1b.npz (nape fix, specks, mala, bindi,
hair, shirt kept).  Every outline is on the sculpted edge, cut with pipeline/conforming_cut.split along a smooth
signed-distance field (faces labelled by the MEAN of their vertex field, r1b fix).
1 EYES   white = the sculpted eyeball surface (color_r1/tools/eyefit.py sphere, opening = surface within 0.10 mm of
         the sphere), outline smoothed 0.05 mm, per eye (no designed almond, no mirroring).  Iris: residual relief of
         the eyeball checked for a sculpted disc / dimple / ridge; if none, the r1b iris (r 0.999, same a both eyes as
         r1b = the shared gaze shift -0.78) placed on the sculpted lower lid with the r1b 0.08 mm overlap.  Lash = the
         sculpted upper-lid margin (opening top edge -> lid crest on the height map, per column, >= 0.40 mm).
         Eye windows refined (decal_refine.refine) where edges are > 0.08 mm, max 2 levels.
2 BROWS  couple_gown_sherwani/color_r8/s_brows2.trace AS IS (crease ring / relief plateau above a biharmonic base,
         watershed to the foot crease, 0.06 mm smoothing) with the r1h fix: seed = each brow's OWN paint (r1b KIND 2).
         Cut with conforming_cut instead of relief.paint_h (brief).  Old brow paint outside -> skin.
3 MOUSTACHE  the same trace, seed = the r1b moustache paint (KIND 3); lips guarded: nothing below the r1b lower edge
         (the lip border, no droop).  Old paint outside -> skin.
in : ../color_r1b/final_r1b.npz     out: final_r1c.npz (v, f, l, parent, protect, kind, orig), work/c1.json, work/*.png
usage: c1_trace.py [eyes,brows,moustache]"""
import sys, json, time
from pathlib import Path
HC = Path(__file__).resolve().parent
sys.path.insert(0, str(HC.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import hmap, eyefit  # noqa: E402
import decal_refine, meshops  # noqa: E402
from pipeline import conforming_cut as CC  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
from PIL import Image  # noqa: E402

# s_brows2 with ITS OWN hmap / relief / r6 (couple r8), then our module names restored
R8 = job.ROOT / "projects/couple_gown_sherwani/color_r8"
_names = ("hmap", "relief", "r6", "cut", "rt")
_saved = {k: sys.modules.pop(k) for k in _names if k in sys.modules}
sys.path.insert(0, str(R8))
import s_brows2 as SB  # noqa: E402
sys.path.remove(str(R8))
for k in _names:
    sys.modules.pop(k, None)
sys.modules.update(_saved)

W = HC / "work"; W.mkdir(exist_ok=True)
SK, BK, WH, RD = range(4)
STAGES = sys.argv[1].split(",") if len(sys.argv) > 1 else ["eyes", "brows", "moustache"]
t00 = time.time(); info = {}
z = np.load(HC.parent / "color_r1b/final_r1b.npz")
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
PAR = z["parent"].astype(np.int64); PROT = z["protect"].astype(bool); KIND = z["kind"].astype(np.int64)
ORIG = np.arange(len(F))
rgb0 = job.load("base.npz")["rgb"]
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]
PPM = SB.PPM


def abh(P):
    q = P - o
    return q @ eu, q @ ev, q @ en


def sdf(m, ppm):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / ppm


def disk(r_px):
    r = int(np.ceil(r_px)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return xx ** 2 + yy ** 2 <= r_px ** 2


def in_zone(P, g, zone, depth):
    hm = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, P, -99)
    _, _, hP = abh(P)
    return (hmap.sample(zone.astype(float), g, P, 0.0) > 0.5) & (hP > hm - depth) & ((P - o) @ en > -8)


def cut(S, g, zone, depth):
    global V, F, L, PAR, PROT, KIND, ORIG
    vm = in_zone(V, g, zone, depth)
    sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, g, V[vm], 9.0)
    V, F, arrs, n = CC.split(V, F, sv, [L, PAR, PROT, KIND, ORIG])
    L, PAR, PROT, KIND, ORIG = arrs
    return int(n)


def face_field(S, g):
    return hmap.sample(S, g, V, 9.0)[F].mean(1)


def mesh_ok():
    _, _, cnt = meshops.unique_edges(F, len(V))
    return {"faces": int(len(F)), "open": int((cnt == 1).sum()), "nonmanifold": int((cnt > 2).sum())}


def areas():
    return job.areas(V, F)


def save(tag):
    np.savez(W / f"c1_{tag}.npz", v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=PAR.astype(np.int32),
             protect=PROT, kind=KIND.astype(np.uint8), orig=ORIG.astype(np.int32))


def load(tag):
    global V, F, L, PAR, PROT, KIND, ORIG
    zz = np.load(W / f"c1_{tag}.npz"); V = zz["v"].astype(float); F = zz["f"].astype(np.int64)
    L = zz["l"].astype(np.int64); PAR = zz["parent"].astype(np.int64); PROT = zz["protect"].astype(bool)
    KIND = zz["kind"].astype(np.int64); ORIG = zz["orig"].astype(np.int64)


def shape(mask, A2, B2, step=0.25):
    """length along the principal axis, width per 0.25 mm, area (projected mm2) of an image mask."""
    ys, xs = np.nonzero(mask)
    if len(xs) < 20:
        return {}
    P = np.c_[A2[ys, xs], B2[ys, xs]]; mu = P.mean(0); U = np.linalg.svd(P - mu, full_matrices=False)[2]
    t = (P - mu) @ U[0]; p = (P - mu) @ U[1]
    b = np.floor((t - t.min()) / step).astype(int); nb = b.max() + 1
    lo = np.full(nb, np.inf); hi = np.full(nb, -np.inf); np.minimum.at(lo, b, p); np.maximum.at(hi, b, p)
    w = (hi - lo)[np.isfinite(lo)]
    pix = float(np.median(np.abs(np.diff(A2[0]))))
    return {"length_mm": round(float(t.max() - t.min()), 2), "width_median_mm": round(float(np.median(w)), 3),
            "width_max_mm": round(float(w.max()), 3), "width_every_mm": [round(float(x), 2) for x in w[::4]],
            "projected_mm2": round(float(mask.sum()) * pix * pix, 2)}


class PR:
    def __init__(s, g):
        s.H = np.where(g["fid"] >= 0, g["h"], np.nan)


def trace_feature(kind_id, ab, half, extra_prot=None, tag="x"):
    """s_brows2.trace on a head-frame grid; seed = faces of KIND kind_id in the window."""
    g = hmap.grid(V, F, np.ones(len(F), bool), o, eu, ev, en, ab=ab, half=half, ppm=PPM)
    fid = g["fid"]; ok = fid >= 0; fc = np.maximum(fid, 0)
    Lim = np.where(ok, L[fc], -1)
    near_img = ok & (KIND[fc] == kind_id)
    prot_img = ndi.binary_dilation(ok & (KIND[fc] == 1), structure=disk(0.4 * PPM)) & ok
    if extra_prot is not None:
        prot_img |= extra_prot(g)
    B, base, hair, pl, tinfo = SB.trace(PR(g), Lim, near_img, prot_img, str(W / f"trace_{tag}.jpg"))
    # pass 2 (r1c): the relief fallback only sees 1 mm round the seed (its base = the surface outside that), so the
    # pad ends beyond the r1b art-length band stay out.  Re-seed with the pass-1 plateau (painted black in the image
    # only) so the biharmonic base spans the whole pad, then trace again.
    tinfo1 = dict(tinfo, area_mm2_pass1=tinfo["area_mm2"])
    Lim2 = np.where(B & ok, BK, Lim)
    B2_, base2, hair2, pl2, tinfo2 = SB.trace(PR(g), Lim2, (B | near_img) & ok, prot_img, str(W / f"trace_{tag}_p2.jpg"))
    tinfo2["pass1"] = tinfo1
    # whole pad: the watershed core drops the thin strand tips at the pad ends (0.25 mm erosion, 0.5 mm regrow).
    # Add the raised plateau pieces (rel > max(0.06, 0.15 x plateau), the s_brows2 fallback threshold) touching it,
    # merge the strand tips with a 0.3 mm closing, remove spikes with a 0.12 mm opening, smooth 0.08 mm.
    rel = PR(g).H - base2
    cand = (np.nan_to_num(rel, nan=-1) > max(0.06, 0.15 * pl2)) & ok & ~hair2 & ~prot_img &         ndi.binary_dilation(B2_, structure=disk(1.0 * PPM))
    lb, n = ndi.label(cand)
    hit = np.unique(lb[ndi.binary_dilation(B2_, iterations=2) & cand]); hit = hit[hit > 0]
    Bf = B2_ | np.isin(lb, hit)
    Bf = ndi.binary_fill_holes(ndi.binary_closing(Bf, structure=disk(0.3 * PPM)))
    # view_sawtooth (first run: opening 0.12, sigma 0.08) saw 3 brow-edge flecks 0.006-0.009 mm2 at strand tips:
    # opening 0.2 mm, sigma 0.10 mm (the brief's upper limit)
    Bf = ndi.binary_opening(Bf, structure=disk(0.2 * PPM))
    lb, n = ndi.label(Bf); Bf = lb == 1 + int(np.argmax(ndi.sum(Bf, lb, range(1, n + 1))))
    Bf = (ndi.gaussian_filter((Bf & ~prot_img).astype(np.float32), 0.10 * PPM) > 0.5) & ok
    tinfo2["area_mm2_watershed"] = tinfo2["area_mm2"]; tinfo2["area_mm2_whole_pad"] = round(float(Bf.sum()) / PPM ** 2, 2)
    import cv2
    dbg = np.concatenate([SB.hmap.vis(PR(g).H), SB.hmap.vis(rel, -0.1, max(pl2, 0.3) * 1.3)], 1)
    for k_ in (0, 1):
        sub = dbg[:, k_ * Bf.shape[1]:(k_ + 1) * Bf.shape[1]].copy()
        SB.hmap.contour(sub, near_img, (255, 120, 0)); SB.hmap.contour(sub, Bf, (0, 0, 255)); SB.hmap.contour(sub, prot_img, (0, 200, 0))
        dbg[:, k_ * Bf.shape[1]:(k_ + 1) * Bf.shape[1]] = sub
    cv2.imwrite(str(W / f"trace_{tag}_final.jpg"), dbg)
    return g, Bf, near_img, prot_img, hair2, base2, pl2, tinfo2


# ================================================================ 1 EYES
if "eyes" in STAGES:
    t0 = time.time()
    b1 = json.load(open(HC.parent / "color_r1b/work/b1.json"))["eyes"]
    R_IRIS = float(b1["iris_r"]); LASH_MIN, LASH_MAX, LASH_T0, EYE_DEPTH = 0.40, 0.60, 0.12, 0.35
    _src = Path(eyefit.__file__).read_text(encoding="utf-8").replace("np.abs(A2 - ia) < 4.2", "np.abs(A2 - ia) < 4.9")
    _ns = dict(eyefit.__dict__); exec(compile(_src.split('if __name__ == "__main__":')[0], "eyefit_c1", "exec"), _ns)
    ef = _ns["fit"](V, F, rgb0[PAR])
    info["eyes"] = {"iris_r": R_IRIS}
    designs = {}; sheet = []
    for e in ("eye_l", "eye_r"):
        r = ef[e]; g = r["g"]; A2, B2 = g["a"], g["b"]; P = g["P"]; m = r["mask"]; fid = g["fid"]; ok = fid >= 0
        EPPM = g["ppm"]; c, rad = r["centre"], r["radius"]
        # --- outline: the sculpted opening; per-column top / bottom, notches (iris lines meeting the lid) closed by a
        #     1-D closing (top) / opening (bottom) over 0.6 mm, then a 0.15 mm gaussian; corners from the mask's ends
        m0 = ndi.binary_fill_holes(ndi.binary_closing(m, structure=disk(0.25 * EPPM)))
        lb, n = ndi.label(m0); m0 = lb == 1 + int(np.argmax(ndi.sum(m0, lb, range(1, n + 1))))
        cols = np.flatnonzero(m0.any(0))
        acol = A2[0, cols]
        top = np.array([B2[np.flatnonzero(m0[:, j]), j].max() for j in cols])
        bot = np.array([B2[np.flatnonzero(m0[:, j]), j].min() for j in cols])
        kw = int(0.6 * EPPM) | 1
        topS = ndi.gaussian_filter1d(ndi.grey_closing(top, size=kw, mode="nearest"), 0.15 * EPPM, mode="nearest")
        botS = ndi.gaussian_filter1d(ndi.grey_opening(bot, size=kw, mode="nearest"), 0.15 * EPPM, mode="nearest")
        mid = 0.5 * (top + bot)
        topS = np.maximum(topS, mid); botS = np.minimum(botS, mid)
        midS = ndi.gaussian_filter1d(mid, 0.15 * EPPM, mode="nearest")
        dend = np.minimum(acol - acol.min(), acol.max() - acol) if acol[0] < acol[-1] else np.minimum(acol.max() - acol, acol - acol.min())
        fc_ = np.sqrt(np.clip(dend / 0.35, 0, 1))
        topS = midS + (topS - midS) * fc_; botS = midS + (botS - midS) * fc_
        white_all = np.zeros_like(m0)
        for k, j in enumerate(cols):
            white_all[:, j] = (B2[:, j] <= topS[k]) & (B2[:, j] >= botS[k])
        S0 = ndi.gaussian_filter(sdf(white_all, EPPM), 0.05 * EPPM)
        white_all = (S0 < 0) & ok
        lb, n = ndi.label(white_all); white_all = lb == 1 + int(np.argmax(ndi.sum(white_all, lb, range(1, n + 1))))
        # --- iris check: residual of the eyeball sphere inside the opening; circle fit to the sculpted iris edge
        res = np.linalg.norm(P - c, axis=2) - rad
        inner = ndi.binary_erosion(white_all, iterations=int(0.15 * EPPM))
        ia, ib = r["iris_ab"]
        rr = np.hypot(A2 - ia, B2 - ib)
        prof = []
        for k in range(14):
            s_ = inner & (rr >= k * 0.15) & (rr < (k + 1) * 0.15)
            prof.append(round(float(np.nanmedian(res[s_])), 4) if s_.sum() > 10 else None)
        resv = res[inner]
        dish = inner & (res < -0.005) & (np.abs(A2 - ia) < 2.6)
        lb, n = ndi.label(dish)
        if n:
            cc_ = np.array([np.hypot(*(np.array(ndi.center_of_mass(lb == i + 1)) - [np.argmin(np.abs(B2[:, 0] - ib)), np.argmin(np.abs(A2[0] - ia))])) for i in range(n)])
            szs = ndi.sum(dish, lb, range(1, n + 1))
            keep = [i + 1 for i in range(n) if szs[i] > 0.05 * EPPM ** 2]
            dish = np.isin(lb, keep)
        dish = ndi.binary_fill_holes(ndi.binary_closing(dish, structure=disk(0.2 * EPPM)))
        ep = []
        for i in np.flatnonzero(dish.any(1)):
            js = np.flatnonzero(dish[i])
            for j in (js[0], js[-1]):
                if inner[i, max(j - 3, 0)] and inner[i, min(j + 3, dish.shape[1] - 1)]:
                    ep.append((A2[i, j], B2[i, j]))
        ep = np.array(ep)
        Am = np.c_[2 * ep, np.ones(len(ep))]; sol = np.linalg.lstsq(Am, (ep ** 2).sum(1), rcond=None)[0]
        cfit = sol[:2]; rfit = float(np.sqrt(sol[2] + cfit @ cfit))
        # the arcs are short (top / bottom hidden by the lids): if the free fit is off, keep its centre a and the
        # half-width of the dish at the eye's mid row as the radius
        ib_mid = float(np.median(0.5 * (topS + botS)))
        irow = int(np.argmin(np.abs(B2[:, 0] - ib_mid)))
        js = np.flatnonzero(dish[irow])
        hw = float((A2[irow, js[-1]] - A2[irow, js[0]]) / 2) if len(js) else rfit
        ca_mid = float((A2[irow, js[-1]] + A2[irow, js[0]]) / 2) if len(js) else cfit[0]
        free_ok = 1.2 < rfit < 2.1 and abs(cfit[0] - ca_mid) < 0.25
        best = (0.0, float(cfit[0]) if free_ok else ca_mid, float(cfit[1]) if free_ok else ib_mid,
                rfit if free_ok else max(hw, 1.0), len(ep))
        allsc = [1.0]; sig = np.ones_like(res)
        iris_fit = {"free_fit_centre_ab": [round(float(cfit[0]), 3), round(float(cfit[1]), 3)], "free_fit_r": round(rfit, 3),
                    "edge_points": int(len(ep)), "dish_halfwidth_mid_row": round(hw, 3), "dish_centre_a_mid_row": round(ca_mid, 3),
                    "used": "free circle fit" if free_ok else "mid-row dish width"}
        bg = float(np.median(sig[inner]))
        iris_info = {"residual_rms_mm": round(float(np.sqrt(np.nanmean(resv ** 2))), 4),
                     "residual_p2_p98_mm": [round(float(x), 4) for x in np.nanpercentile(resv, [2, 98])],
                     "radial_median_residual_every_0.15mm": prof, "sphere_rms": round(r["rms"], 4),
                     "sphere_r": round(rad, 3),
                     "edge_fit_centre_ab": [round(best[1], 3), round(best[2], 3)], "edge_fit_r": round(best[3], 3),
                     "edge_fit_visible_samples": best[4] if len(best) > 4 else 0,
                     **iris_fit}
        inner_is_lo = abs(acol[0]) < abs(acol[-1])          # inner corner nearer the face midline (a = 0)
        # --- lash: the upper-lid margin = from the opening top up to the lid-fold crease (max concavity) per column
        Hl = ndi.gaussian_filter(np.where(ok, g["h"], np.nanmin(g["h"][ok])), 0.05 * EPPM)
        lapL = ndi.laplace(Hl) * EPPM ** 2
        wl = np.full(len(cols), np.nan)
        for k, j in enumerate(cols):
            bb = B2[:, j]
            sel = np.flatnonzero((bb > topS[k] + 0.25) & (bb < topS[k] + 1.3) & ok[:, j])
            if len(sel) > 5:
                i = sel[np.argmax(lapL[sel, j])]
                wl[k] = bb[i] - topS[k]
        wl_raw = wl.copy()
        okw = np.isfinite(wl)
        wl = np.interp(np.arange(len(cols)), np.flatnonzero(okw), wl[okw])
        wl = ndi.gaussian_filter1d(ndi.median_filter(wl, size=int(0.8 * EPPM) | 1, mode="nearest"), 0.4 * EPPM, mode="nearest")
        tcol = (acol - acol[0]) / (acol[-1] - acol[0])
        tin = tcol if inner_is_lo else 1 - tcol                # 0 at the inner corner
        # coordinator: lid MARGIN only (0.40-0.60 mm), taper to the outer corner, no square box at the inner end
        taper = np.clip((tin - 0.03) / 0.15, 0, 1) ** 0.7 * (1 - 0.75 * np.clip((tin - 0.80) / 0.20, 0, 1))
        wl_c = np.clip(wl, LASH_MIN, LASH_MAX) * taper
        kk_ = tin >= 0.03
        curve = np.c_[acol[kk_], topS[kk_]]; wcur = wl_c[kk_]
        if not inner_is_lo:
            curve = curve[::-1]; wcur = wcur[::-1]
        d, kq = cKDTree(curve).query(np.c_[A2.ravel(), B2.ravel()]); d = d.reshape(A2.shape); kq = kq.reshape(A2.shape)
        tan = np.gradient(curve, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
        along = (A2 - curve[kq, 0]) * tan[kq, 0] + (B2 - curve[kq, 1]) * tan[kq, 1]
        endcut = ((kq == 0) & (along < 0)) | ((kq == len(curve) - 1) & (along > 0))
        oa = np.argsort(acol); topI = np.interp(A2, acol[oa], topS[oa])
        lash = (d <= wcur[kq]) & (B2 >= topI - 0.02) & ~white_all & ~endcut & ok
        # --- iris = the sculpted iris circle (edge fit), clipped by the lids
        ica, icb, R_I = best[1], best[2], best[3]
        iris = (np.hypot(A2 - ica, B2 - icb) < R_I) & white_all
        white = white_all & ~iris
        eye_all = white_all | lash
        oldimg = ok & (KIND[np.maximum(fid, 0)] == 1)
        zone = ndi.binary_dilation(eye_all | oldimg, structure=disk(0.6 * EPPM))
        S_E = ndi.gaussian_filter(sdf(eye_all, EPPM), 0.03 * EPPM)
        S_W = ndi.gaussian_filter(sdf(white, EPPM), 0.03 * EPPM)
        pix2 = 1.0 / EPPM ** 2
        oldw = ok & (L[np.maximum(fid, 0)] == WH) & oldimg
        oldl = ok & (L[np.maximum(fid, 0)] == BK) & oldimg
        info["eyes"][e] = {
            "iris_check": iris_info,
            "opening_width_mm": round(float(acol.max() - acol.min()), 3),
            "opening_height_max_mm": round(float((top - bot).max()), 3),
            "white_plus_iris_mm2": round(float(white_all.sum()) * pix2, 3),
            "white_mm2": round(float(white.sum()) * pix2, 3), "iris_mm2": round(float(iris.sum()) * pix2, 3),
            "lash_mm2": round(float(lash.sum()) * pix2, 3),
            "lash_width_measured_median_mm": round(float(np.nanmedian(wl_raw)), 3),
            "lash_width_measured_p10_p90_mm": [round(float(x), 3) for x in np.nanpercentile(wl_raw, [10, 90])],
            "lash_width_used_median_max_mm (0.18 < t < 0.8)": [round(float(np.median(wl_c[(tin > 0.18) & (tin < 0.8)])), 3),
                                                                 round(float(wl_c.max()), 3)],
            "lash_width_measured_fold_raw_p10_p50_p90_mm": [round(float(x), 3) for x in np.nanpercentile(wl_raw, [10, 50, 90])],
            "iris_centre_ab": [round(ica, 3), round(icb, 3)],
            "white_left_right_of_iris_mm": [round(ica - R_I - float(acol.min()), 3),
                                            round(float(acol.max()) - ica - R_I, 3)],
            "r1b_iris_centre_ab": b1[e]["iris_centre_ab"],
            "r1b_projected_white_black_mm2": [round(float(oldw.sum()) * pix2, 3), round(float(oldl.sum()) * pix2, 3)]}
        designs[e] = (g, zone, S_E, S_W)
        # design sheet: grey shading | r1b labels | r1c design
        nrm = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
        Ld = -0.3 * eu + 0.5 * ev + 1.0 * en; Ld /= np.linalg.norm(Ld)
        sh = np.zeros(fid.shape); sh[ok] = np.abs(nrm[fid[ok]] @ Ld)
        grey = np.full(fid.shape + (3,), 245, np.uint8); grey[ok] = (40 + 200 * sh[ok, None]).astype(np.uint8)
        pal = np.array([[193, 160, 132], [20, 20, 22], [241, 236, 225], [187, 30, 16]], np.uint8)
        old = np.full(fid.shape + (3,), 245, np.uint8); old[ok] = pal[L[fid[ok]]]
        new = old.copy(); new[ok & (S_E < 0)] = pal[BK]; new[ok & (S_W < 0)] = pal[WH]
        new[ok & (S_E >= 0) & zone & oldimg] = pal[SK]
        for im in (grey,):
            edge = white_all & ~ndi.binary_erosion(white_all); im[edge] = [255, 0, 0]
            le = lash & ~ndi.binary_erosion(lash); im[le] = [0, 200, 0]
        rimg = np.clip((res + 0.1) / 0.2 * 255, 0, 255).astype(np.uint8); rimg = np.where(ok, rimg, 245)
        rimg = np.stack([rimg] * 3, -1); rimg[edge] = [255, 0, 0]
        sheet.append(np.concatenate([grey, rimg, old, new], 1))
    Image.fromarray(np.concatenate(sheet, 0)).save(W / "c1_eyes_design.png")
    print("eyes design", json.dumps(info["eyes"], default=float), flush=True)
    # refine where edges are still coarse (r1b refined its own almond windows; the sculpted opening may reach past them)
    nf0 = len(F)
    for lev in range(2):
        c = V[F].mean(1); sel = np.zeros(len(F), bool)
        for g, zone, *_ in designs.values():
            sel |= in_zone(c, g, zone, EYE_DEPTH + 0.3)
        el = np.linalg.norm(V[F] - V[np.roll(F, 1, 1)], axis=2).max(1)
        sel &= el > 0.08
        if not sel.any():
            break
        idx = np.arange(len(F))
        V, F, _, idx = decal_refine.refine(V, F, idx, idx, sel)
        L, PAR, PROT, KIND, ORIG = L[idx], PAR[idx], PROT[idx], KIND[idx], ORIG[idx]
    info["eyes"]["refine_faces"] = [nf0, int(len(F))]
    ncut = 0
    for e, (g, zone, S_E, S_W) in designs.items():
        ncut += cut(S_E, g, zone, EYE_DEPTH); ncut += cut(S_W, g, zone, EYE_DEPTH)
    A_ = areas(); ch = {}
    for e, (g, zone, S_E, S_W) in designs.items():
        c = V[F].mean(1); zf = in_zone(c, g, zone, EYE_DEPTH)
        fe = face_field(S_E, g); fw = face_field(S_W, g)
        m = zf & (fe < 0)
        Lb = L.copy()
        L[m] = np.where(fw[m] < 0, WH, BK); PROT[m] = True; KIND[m] = 1
        back = zf & (fe >= 0) & (KIND == 1)
        L[back] = SK; PROT[back] = False; KIND[back] = 0
        ch[e] = {"to_white_mm2": round(float(A_[(L == WH) & (Lb != WH) & zf].sum()), 3),
                 "to_black_mm2": round(float(A_[(L == BK) & (Lb != BK) & zf].sum()), 3),
                 "to_skin_mm2": round(float(A_[(L == SK) & (Lb != SK) & zf].sum()), 3),
                 "eye_3d_white_black_mm2": [round(float(A_[zf & (KIND == 1) & (L == WH)].sum()), 3),
                                            round(float(A_[zf & (KIND == 1) & (L == BK)].sum()), 3)]}
    info["eyes"]["changes"] = ch
    info["eyes"]["cut_faces"] = ncut; info["eyes"]["mesh"] = mesh_ok(); info["eyes"]["s"] = round(time.time() - t0, 1)
    print("eyes", json.dumps({k: info["eyes"][k] for k in ("changes", "cut_faces", "mesh", "refine_faces")}), flush=True)
    save("eyes")

# ================================================================ 2 BROWS
if "brows" in STAGES:
    if "eyes" not in STAGES:
        load("eyes")
    t0 = time.time(); info["brows"] = {}
    for side, sg in (("img_left", -1), ("img_right", 1)):
        c = V[F].mean(1); a, b, hh = abh(c)
        sel = (KIND == 2) & (sg * a > 0)
        A_ = areas()
        ca, cb = float((a[sel] * A_[sel]).sum() / A_[sel].sum()), float((b[sel] * A_[sel]).sum() / A_[sel].sum())
        g, B, near_img, prot_img, hair, base, pl, tinfo = trace_feature(2, (ca, cb), 6.5, tag=f"brow_{side}")
        # the seed only from this side
        A2, B2 = g["a"], g["b"]
        st_old = shape(near_img, A2, B2); st_new = shape(B, A2, B2)
        rel = PR(g).H - base
        S_B = ndi.gaussian_filter(sdf(B, PPM), 0.02 * PPM)
        zone = ndi.binary_dilation(B | near_img, structure=disk(0.6 * PPM)) & ~ndi.binary_dilation(hair, iterations=2) & ~prot_img
        n = cut(S_B, g, zone, 0.9)
        c = V[F].mean(1); a, _, _ = abh(c); zf = in_zone(c, g, zone, 0.9) & (sg * a > 0); fe = face_field(S_B, g)
        oldb = zf & (KIND == 2)
        newb = zf & (fe < 0) & ((L == SK) | oldb) & (KIND != 1)
        tosk = oldb & (fe >= 0)
        A_ = areas()
        before = float(A_[oldb].sum())
        L[tosk] = SK; PROT[tosk] = False; KIND[tosk] = 0
        L[newb] = BK; PROT[newb] = True; KIND[newb] = 2
        A_ = areas()
        info["brows"][side] = {"trace": tinfo, "plateau_height_mm": round(pl, 3),
                               "rel_in_B_p50_p97_mm": [round(float(x), 3) for x in np.nanpercentile(rel[B], [50, 97])],
                               "r1b": st_old, "r1c": st_new, "cut_faces": n,
                               "r1b_3d_mm2": round(before, 2),
                               "r1c_3d_mm2": round(float(A_[zf & (KIND == 2)].sum()), 2),
                               "to_skin_mm2": round(float(A_[tosk].sum()), 2),
                               "skin_to_black_mm2": round(float(A_[newb & ~oldb].sum()), 2)}
        print("brow", side, json.dumps(info["brows"][side]), flush=True)
    info["brows"]["mesh"] = mesh_ok(); info["brows"]["s"] = round(time.time() - t0, 1)
    save("brows")

# ================================================================ 3 MOUSTACHE
if "moustache" in STAGES:
    if "brows" not in STAGES:
        load("brows")
    t0 = time.time()
    SC = job.s0()["scale"]
    mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
    mo = mi["mouth"]; mL = np.array(mo["left_uv"]) * SC; mR = np.array(mo["right_uv"]) * SC
    mc = 0.5 * (mL + mR); MW = float(np.linalg.norm(mR - mL))
    du = (mR - mL) / MW; dv = np.array([-du[1], du[0]])
    if dv[1] < 0:
        dv = -dv
    ab0 = (float(mc[0]), float(mc[1] + 1.5))

    def lip_guard(g):
        """below the r1b moustache's lower edge (the lip border, no droop) = never moustache: lips stay skin."""
        A3, B3 = g["a"], g["b"]; fid = g["fid"]; ok = fid >= 0
        Uu = (A3 - mc[0]) * du[0] + (B3 - mc[1]) * du[1]; Vv = (A3 - mc[0]) * dv[0] + (B3 - mc[1]) * dv[1]
        pad = ok & (KIND[np.maximum(fid, 0)] == 3)
        step = 0.05; ub = np.round(Uu[pad] / step).astype(int); u0 = ub.min(); nb = ub.max() - u0 + 1
        lo = np.full(nb, np.inf); np.minimum.at(lo, ub - u0, Vv[pad])
        ug = (u0 + np.arange(nb)) * step; okk = np.isfinite(lo)
        lo = ndi.gaussian_filter1d(np.interp(ug, ug[okk], lo[okk]), 0.3 / step, mode="nearest")
        low = np.interp(Uu, ug, lo)                       # extended flat past the tips
        return ok & (Vv < low - 0.02) & (np.abs(Uu) < 0.75 * MW)

    # try 1 (s_brows2.trace, biharmonic base from 1 mm round the r1b band) FAILED: plateau -0.043 mm, 3.4 mm2 traced
    # (the protruding lips below lift the thin-plate base above the moustache).  Try 2: the r1 ball-opening relief
    # (color_r1/tools/relief.py, rad 1.2, ball 8, as r1b measured the sculpt: threshold 0.35 x p90 = r1b 0.146 mm),
    # the raised component(s) touching the r1b paint, outline snapped to the foot crease by the s_brows2 watershed.
    import relief as RLF
    from skimage.segmentation import watershed
    rm = RLF.relief(V, F, ab0, 12.0, PPM, rad=1.2, ball=8.0)   # half 8 cut the right tip off (u 7.67 of 10.4)
    g = rm["g"]; A3, B3 = g["a"], g["b"]; fid = g["fid"]; ok = fid >= 0
    near_img = ok & (KIND[np.maximum(fid, 0)] == 3)
    prot_img = lip_guard(g) | (ndi.binary_dilation(ok & (KIND[np.maximum(fid, 0)] == 1), iterations=int(0.4 * PPM)))
    rel = rm["rel"]; base = rm["base"]
    Uu = (A3 - mc[0]) * du[0] + (B3 - mc[1]) * du[1]; Vv = (A3 - mc[0]) * dv[0] + (B3 - mc[1]) * dv[1]
    rs = ndi.gaussian_filter(np.nan_to_num(rel, nan=0.0), 0.05 * PPM)
    RTHR = max(0.04, 0.35 * float(np.percentile(rs[near_img], 90)))
    mz = ok & (np.abs(Uu) <= 0.75 * MW) & (Vv < 5.0) & ~prot_img
    cand = mz & (rs > RTHR)
    lb, n = ndi.label(cand)
    hit = np.unique(lb[cand & ndi.binary_dilation(near_img, iterations=2)]); hit = hit[hit > 0]
    hs = ndi.sum(near_img, lb, hit); ar_ = ndi.sum(cand, lb, hit)
    hit = hit[(hs > 0.05 * ar_) | (ar_ < 2.0 * PPM ** 2)]          # pieces that are mostly moustache (not the nose)
    # try 2 alone FAILED: the ball relief is fragmented on the grooved strands (21.2 mm2 vs the 42.1 mm2 r1b band; the
    # philtrum part reads flat).  Try 3 (kept): whole moustache = the r1b band UNION the raised sculpted strand pieces
    # touching it (the strands r1b left in skin), outline snapped to the crease by the watershed below.
    TRY = __import__("os").environ.get("MOU_TRY", "3")
    U0 = np.isin(lb, hit) | (near_img if TRY == "3" else False)
    U0 = ndi.binary_fill_holes(ndi.binary_closing(U0, structure=disk(0.3 * PPM))) & mz
    lb, n = ndi.label(U0); hit = np.unique(lb[U0 & near_img]); hit = hit[hit > 0]
    S = ndi.binary_erosion(np.isin(lb, hit), structure=disk(0.2 * PPM))
    cr = SB.hmap.crease(np.where(ok, g["h"], np.nan), PPM, 0.04)
    import cv2
    cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 10).astype(np.float32), (0, 0), 1.5)
    mk = np.zeros(cand.shape, np.int32)
    mk[~ndi.binary_dilation(np.isin(lb, hit), structure=disk(0.3 * PPM)) | prot_img | ~ok] = 1; mk[S] = 2
    B = watershed(cr, mk) == 2
    # smoothing: first run (closing 0.3, opening 0.12, sigma 0.08) gave hair_edge "beard" 5 notches > 0.15 mm (r1b 0):
    # the watershed follows the strand tips.  Now closing 0.45, opening 0.25, sigma 0.12 mm.
    SMC, SMO, SMS = (float(x) for x in __import__("os").environ.get("MOU_SMOOTH", "0.45,0.3,0.15").split(","))   # 0.25/0.12: 3 sawtooth flecks (top edge, right tip)
    B = ndi.binary_fill_holes(ndi.binary_closing(B, structure=disk(SMC * PPM)))
    B = ndi.binary_opening(B, structure=disk(SMO * PPM))
    lb2, n2 = ndi.label(B); B = lb2 == 1 + int(np.argmax(ndi.sum(B, lb2, range(1, n2 + 1))))
    # try 2 of the smoothing: the left tip kept a 0.193 mm notch where the lip guard re-cut the smoothed outline;
    # smooth AFTER the guard cut (the corner is rounded, not re-cut)
    B = (ndi.gaussian_filter((B & ~prot_img).astype(np.float32), SMS * PPM) > 0.5) & ok
    pl = float(np.nanpercentile(rs[B], 60))
    tinfo = {"method": "r1b band + raised strands (r1 ball relief) + crease watershed" if TRY == "3" else "ball relief",
             "strand_pieces_outside_r1b_mm2": round(float((cand & np.isin(lb, hit) & ~near_img).sum()) / PPM ** 2, 2), "relief_thr_mm": round(RTHR, 3),
             "area_mm2": round(float(B.sum()) / PPM ** 2, 2), "try1_failed": "s_brows2 biharmonic base: plateau -0.043, 3.36 mm2"}
    dbg = np.concatenate([SB.hmap.vis(np.where(ok, g["h"], np.nan)), SB.hmap.vis(rel, -0.1, 1.0), SB.hmap.vis(cr, 0, 4)], 1)
    for k_ in range(3):
        sub = dbg[:, k_ * B.shape[1]:(k_ + 1) * B.shape[1]].copy()
        SB.hmap.contour(sub, near_img, (255, 120, 0)); SB.hmap.contour(sub, B, (0, 0, 255)); SB.hmap.contour(sub, prot_img, (0, 200, 0))
        dbg[:, k_ * B.shape[1]:(k_ + 1) * B.shape[1]] = sub
    cv2.imwrite(str(W / "trace_moustache_final.jpg"), dbg)

    def mstats(m):
        ub = np.floor((Uu[m] + 15) / 0.5).astype(int); lo = np.full(60, np.inf); hi = np.full(60, -np.inf)
        np.minimum.at(lo, ub, Vv[m]); np.maximum.at(hi, ub, Vv[m]); okb = np.isfinite(lo)
        return {"projected_mm2": round(float(m.sum()) / PPM ** 2, 2),
                "span_u_mm": [round(float(Uu[m].min()), 2), round(float(Uu[m].max()), 2)],
                "thickness_median_mm": round(float(np.median((hi - lo)[okb])), 3),
                "thickness_per_0.5mm_mm": [round(float(x), 2) for x in (hi - lo)[okb]],
                "lowest_below_corner_chord_mm": round(float(-Vv[m].min()), 3)}
    # raised sculpt (same measure as r1b: relief over the r1 ball base > 0.146 mm) left in skin
    S_M = ndi.gaussian_filter(sdf(B, PPM), 0.03 * PPM)
    # zone includes the guard: r1b paint under the (smoothed) guard line stayed black outside the zone and made a
    # 0.19 mm notch at the left tip; it now goes back to skin (B never enters the guard)
    zone = ndi.binary_dilation(B | near_img, structure=disk(0.6 * PPM)) & ok
    st_old = mstats(near_img); st_new = mstats(B)
    n = cut(S_M, g, zone, 0.9)
    c = V[F].mean(1); zf = in_zone(c, g, zone, 0.9); fe = face_field(S_M, g)
    oldm = zf & (KIND == 3)
    newm = zf & (fe < 0) & ((L == SK) | oldm) & (KIND != 1) & (KIND != 2)
    tosk = oldm & (fe >= 0)
    A_ = areas(); before = float(A_[oldm].sum())
    L[tosk] = SK; PROT[tosk] = False; KIND[tosk] = 0
    L[newm] = BK; PROT[newm] = True; KIND[newm] = 3
    A_ = areas()
    info["moustache"] = {"trace": tinfo, "plateau_height_mm": round(pl, 3),
                         "rel_in_B_p50_p97_mm": [round(float(x), 3) for x in np.nanpercentile(rel[B], [50, 97])],
                         "r1b": st_old, "r1c": st_new, "cut_faces": n, "r1b_3d_mm2": round(before, 2),
                         "r1c_3d_mm2": round(float(A_[zf & (KIND == 3)].sum()), 2),
                         "to_skin_mm2": round(float(A_[tosk].sum()), 2),
                         "skin_to_black_mm2": round(float(A_[newm & ~oldm].sum()), 2),
                         "mesh": mesh_ok(), "s": round(time.time() - t0, 1)}
    print("moustache", json.dumps(info["moustache"]), flush=True)
    save("moustache")

# ================================================================ final
fa, fb, _ = meshops.face_adjacency(F, len(V))
nbod, _ = connected_components(coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(F), len(F))), directed=False)
A = areas()
L1b = z["l"].astype(np.int64)
chg = L != L1b[ORIG]
info["final"] = {"mesh": mesh_ok(), "bodies": int(nbod),
                 "changed_mm2_total": round(float(A[chg].sum()), 2),
                 "changed_mm2_by_kind_now": {int(k): round(float(A[chg & (KIND == k)].sum()), 2) for k in range(4)},
                 "label_mm2": {job.NAMES[i]: round(float(A[L == i].sum()), 1) for i in range(4)},
                 "label_pct": {job.NAMES[i]: round(float(A[L == i].sum() / A.sum() * 100), 2) for i in range(4)},
                 "seconds": round(time.time() - t00, 1)}
np.savez(HC / "final_r1c.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8),
         parent=PAR.astype(np.int32), protect=PROT, kind=KIND.astype(np.uint8), orig=ORIG.astype(np.int32))
prev = json.load(open(W / "c1.json")) if (W / "c1.json").exists() else {}
prev.update(info); json.dump(prev, open(W / "c1.json", "w"), indent=1, default=float)
print("final", json.dumps(info["final"]), flush=True)
