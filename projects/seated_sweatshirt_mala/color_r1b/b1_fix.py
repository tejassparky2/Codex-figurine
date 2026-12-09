"""color_r1b b1: the r1 fault fixes on final_r1.npz (BRIEF.md items 1-4), renders-only round.
All designs in the r1 head frame (job.head()), on grids from the r1 tools (eyefit, relief, hmap), cut with
pipeline/conforming_cut.split along a smooth per-vertex signed-distance field; faces labelled by the MEAN of their
vertex field (not the centre sample).
1 EYES   r1 design (s4_face.py, unchanged numbers: one mirrored almond, iris r 0.58 x opening, lash 0.42 square ends,
         no catchlight). Eye windows refined 2 levels (scripts/decal_refine.refine) BEFORE cutting. GAZE: both irises
         shifted by the same DA = r_eyeball * (bust front . right) so the eyes look straight out of the bust front
         (PROVEN C3: same shift both eyes, white both sides); iris overlaps the lower lid by 0.08 mm (no tangent sliver).
2 BROWS  coordinator 2026-12-09: NO Gemini 05 wrap (2.5x the art on the couple). Designed band at the ART width
         (work/art_measure.json, brow width profile / eye width, L<40 core) along the UPPER edge of the r1 brow pad,
         art length (1.25 x eye width) from the inner end; smooth SDF -> conforming cut. Old brow paint outside -> skin.
3 MOUSTACHE  designed band: lower edge = r1 lower edge (the lip border) smoothed, never below the mouth-corner chord
         - 0.3 mm (no droop: art tips end at the lip-corner level); thickness 0.12 x mouth width in the middle tapering
         to 0.6 mm over the outer 25 %, half length 0.62 x mouth width (art). Lips stay skin. Old paint outside -> skin.
4 NAPE   black|white edge behind the head: Gemini 06 smooth_binary_contour as is (14 passes, 1.35 mm halo, exact
         zero-contour split; copied from couple_green_saree/color_r1i/r1i_lib.py with its parent map), labels mapped
         black=1 / white=0, everything else locked.
in : ../color_r1/final_r1.npz        out: final_r1b.npz (v, f, l, parent, protect, kind), work/b1.json, work/b1_*.png
usage: b1_fix.py [eyes,brows,moustache,nape]"""
import sys, json, time, ast
from collections import deque
from pathlib import Path
HB = Path(__file__).resolve().parent
sys.path.insert(0, str(HB.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import hmap, eyefit, relief as RLF  # noqa: E402
import decal_refine, meshops  # noqa: E402
from pipeline import conforming_cut as CC  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
from PIL import Image  # noqa: E402

W = HB / "work"; W.mkdir(exist_ok=True)
SK, BK, WH, RD = range(4)
STAGES = sys.argv[1].split(",") if len(sys.argv) > 1 else ["eyes", "brows", "moustache", "nape"]
# the Gemini 06 functions, as is (with parent), from the r1i copy
_src = (job.ROOT / "projects/couple_green_saree/color_r1i/r1i_lib.py").read_text(encoding="utf-8")
NS = {"np": np, "cKDTree": cKDTree, "coo_matrix": coo_matrix, "connected_components": connected_components, "deque": deque}
for node in ast.parse(_src).body:
    if isinstance(node, ast.FunctionDef) and node.name in ("build_avg_mat", "exact_contour_split_binary",
                                                           "smooth_binary_contour", "face_adj"):
        exec(compile(ast.Module([node], []), "r1i_lib.py", "exec"), NS)

t00 = time.time(); info = {}
z = np.load(job.H / "final_r1.npz")
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
PAR = z["parent"].astype(np.int64); PROT = z["protect"].astype(bool); KIND = np.zeros(len(F), np.int64)
L_R1_AREA = None
rgb0 = job.load("base.npz")["rgb"]
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]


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
    """conforming cut along S = 0 (vertices in the zone only); returns face mean of the vertex field (nan outside)."""
    global V, F, L, PAR, PROT, KIND
    vm = in_zone(V, g, zone, depth)
    sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, g, V[vm], 9.0)
    V, F, arrs, n = CC.split(V, F, sv, [L, PAR, PROT, KIND])
    L, PAR, PROT, KIND = arrs
    return int(n)


def face_field(S, g):
    sv = hmap.sample(S, g, V, 9.0)
    return sv[F].mean(1)


def mesh_ok():
    _, _, cnt = meshops.unique_edges(F, len(V))
    return {"faces": int(len(F)), "open": int((cnt == 1).sum()), "nonmanifold": int((cnt > 2).sum())}


def areas():
    return job.areas(V, F)


def save(tag):
    np.savez(W / f"b1_{tag}.npz", v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=PAR.astype(np.int32),
             protect=PROT, kind=KIND.astype(np.uint8))


# ================================================================ 1 EYES
if "eyes" in STAGES:
    t0 = time.time()
    A0 = areas(); L_before = L.copy()
    rgb = rgb0[PAR]
    ef = eyefit.fit(V, F, rgb)
    LASH, LASH_T0, IRIS_K, EYE_DEPTH = 0.42, 0.12, 0.58, 0.35
    prof = {}
    for e in ("eye_l", "eye_r"):                       # s4_face.py, as is
        r = ef[e]; m = r["mask"]; g = r["g"]; A2, B2 = g["a"], g["b"]
        cols = np.flatnonzero(m.any(0))
        acol = np.array([A2[np.flatnonzero(m[:, j])[0], j] for j in cols])
        top = np.array([B2[np.flatnonzero(m[:, j]), j].max() for j in cols])
        bot = np.array([B2[np.flatnonzero(m[:, j]), j].min() for j in cols])
        k3 = 3
        pL = np.array([acol[:k3].mean(), 0.5 * (top[:k3] + bot[:k3]).mean()])
        pR = np.array([acol[-k3:].mean(), 0.5 * (top[-k3:] + bot[-k3:]).mean()])
        inner, outer = (pR, pL) if r["iris_ab"][0] < 0 else (pL, pR)
        tt = np.linspace(0, 1, 201)
        ta = (acol - inner[0]) / (outer[0] - inner[0])
        chord = inner[1] + (outer[1] - inner[1]) * ta
        o_ = np.argsort(ta)
        up = np.interp(tt, ta[o_], (top - chord)[o_]); lo = np.interp(tt, ta[o_], (chord - bot)[o_])
        prof[e] = {"inner": inner, "outer": outer, "up": up, "lo": lo, "W": float(abs(outer[0] - inner[0]))}
    tt = np.linspace(0, 1, 201)
    Wm = float(np.mean([p["W"] for p in prof.values()]))
    UPm = np.mean([p["up"] for p in prof.values()], 0); LOm = np.mean([p["lo"] for p in prof.values()], 0)

    def fit_lid(y):
        B = np.c_[tt * (1 - tt), tt ** 2 * (1 - tt), tt ** 3 * (1 - tt)]
        cc = np.linalg.lstsq(B, y, rcond=None)[0]
        return lambda t: np.c_[t * (1 - t), t ** 2 * (1 - t), t ** 3 * (1 - t)] @ cc

    fu, fl = fit_lid(np.maximum(UPm, 0)), fit_lid(np.maximum(LOm, 0))
    OH = float(fu(np.array([0.5]))[0] + fl(np.array([0.5]))[0])
    R_IRIS = IRIS_K * OH if OH < 1.8 else 0.8 * OH
    # gaze: the eyeball point that faces the bust front (-Y), same shift both eyes
    r_eb = float(np.mean([ef[e]["radius"] for e in ef]))
    front = np.array([0.0, -1.0, 0.0])
    DA_SPHERE = r_eb * float(front @ eu); DB = r_eb * float(front @ ev)
    # try 1 (DA_SPHERE, -1.10 mm) over-shot from the bust front (near-eye iris at ~0.3 of the eye). Try 2: one shared
    # shift chosen so the iris sits where the ART has it, seen from the bust front (world X across the image): art
    # fractions from the eye's image-left corner 0.41 (image-left eye) and 0.49 (image-right eye), mean 0.45.
    ART_FRAC = {"left": 0.41, "right": 0.49}

    def p3(g, a, b):
        j = int(np.argmin(np.abs(g["a"][0] - a))) if g["a"].ndim == 2 else 0
        i = int(np.argmin(np.abs(g["b"][:, j] - b)))
        hh = g["h"][i, j]
        return o + a * eu + b * ev + (hh if np.isfinite(hh) else 0.0) * en

    def fracs(DAx):
        out = {}
        for e, p in prof.items():
            g = ef[e]["g"]; inner, outer = p["inner"], p["outer"]
            amid = 0.5 * (inner[0] + outer[0]); sg = np.sign(outer[0] - inner[0])
            a_in, a_out = amid - sg * Wm / 2, amid + sg * Wm / 2
            cf = lambda a_: inner[1] + (outer[1] - inner[1]) * ((a_ - inner[0]) / (outer[0] - inner[0]))  # noqa
            ica = amid + DAx; ts = (ica - a_in) / (a_out - a_in)
            icb = cf(ica) - fl(np.array([ts]))[0] + R_IRIS - 0.08
            X = [p3(g, a_in, cf(a_in))[0], p3(g, a_out, cf(a_out))[0], p3(g, ica, icb)[0]]
            out[e] = ((X[2] - min(X[:2])) / abs(X[1] - X[0]), float(np.mean(X[:2])))
        return out

    cands = np.round(np.linspace(-1.2, 0.4, 81), 3); best = None
    for DAx in cands:
        fr = fracs(DAx)
        side = sorted(fr, key=lambda e: fr[e][1])          # image-left eye first (lower X)
        # try 2a (sum of per-eye errors) tied over -1.05..-0.5 and took -0.5 (both 0.49); try 2b: match the art MEAN
        err = abs(0.5 * (fr[side[0]][0] + fr[side[1]][0]) - 0.5 * (ART_FRAC["left"] + ART_FRAC["right"]))
        if best is None or err < best[0]:
            best = (err, float(DAx), {e: round(fr[e][0], 3) for e in fr}, side)
    DA = best[1]
    info["eyes"] = {"almond_width": round(Wm, 3), "opening": round(OH, 3), "iris_r": round(R_IRIS, 3), "lash": LASH,
                    "eyeball_r": round(r_eb, 3), "gaze_shift_sphere_try1_mm": round(DA_SPHERE, 3),
                    "try1_bust_front_fraction": {e: round(v[0], 3) for e, v in fracs(DA_SPHERE).items()},
                    "r1_bust_front_fraction": {e: round(v[0], 3) for e, v in fracs(0.0).items()},
                    "gaze_shift_a_mm": round(DA, 3), "bust_front_fraction": best[2], "image_left_eye": best[3][0],
                    "art_fraction": ART_FRAC, "face_yaw_deg": round(h["yaw"], 2)}
    print("gaze", json.dumps(info["eyes"]), flush=True)
    designs = {}
    for e, p in prof.items():
        g = ef[e]["g"]; A2, B2 = g["a"], g["b"]; PPM = g["ppm"]
        inner, outer = p["inner"], p["outer"]
        amid = 0.5 * (inner[0] + outer[0]); sg = np.sign(outer[0] - inner[0])
        a_in, a_out = amid - sg * Wm / 2, amid + sg * Wm / 2
        chordf = lambda a_: inner[1] + (outer[1] - inner[1]) * ((a_ - inner[0]) / (outer[0] - inner[0]))  # noqa
        t = (A2 - a_in) / (a_out - a_in)
        tc = np.clip(t, 0, 1).ravel()
        upc = (chordf(A2).ravel() + fu(tc)).reshape(A2.shape); loc = (chordf(A2).ravel() - fl(tc)).reshape(A2.shape)
        alm = (t > 0) & (t < 1) & (B2 < upc) & (B2 > loc)
        ica = amid + DA; ts = float((ica - a_in) / (a_out - a_in))
        ic = (float(ica), float(chordf(ica) - fl(np.array([ts]))[0] + R_IRIS - 0.08))
        iris = (np.hypot(A2 - ic[0], B2 - ic[1]) < R_IRIS) & alm
        white = alm & ~iris
        tl = np.linspace(LASH_T0, 1.0, 600); al = a_in + tl * (a_out - a_in)
        curve = np.c_[al, chordf(al) + fu(tl)]
        d, k = cKDTree(curve).query(np.c_[A2.ravel(), B2.ravel()]); d = d.reshape(A2.shape); k = k.reshape(A2.shape)
        tan = np.gradient(curve, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
        along = (A2 - curve[k, 0]) * tan[k, 0] + (B2 - curve[k, 1]) * tan[k, 1]
        endcut = ((k == 0) & (along < 0)) | ((k == len(tl) - 1) & (along > 0))
        lash = (d <= LASH) & (B2 >= upc - 0.01) & ~alm & ~endcut
        zone = ndi.binary_dilation(alm | lash, iterations=int(0.9 * PPM))
        old = ndi.binary_dilation(alm | lash, iterations=max(1, int(0.25 * PPM)))
        S_E = ndi.gaussian_filter(sdf(alm | lash, PPM), 0.03 * PPM); S_W = ndi.gaussian_filter(sdf(white, PPM), 0.03 * PPM)
        lo_, hi_ = sorted([a_in, a_out])
        info["eyes"][e] = {"iris_centre_ab": [round(ic[0], 3), round(ic[1], 3)],
                           "white_left_right_mm": [round(ic[0] - R_IRIS - lo_, 3), round(hi_ - ic[0] - R_IRIS, 3)],
                           "white_mm2": round(float(white.sum()) / PPM ** 2, 3), "iris_mm2": round(float(iris.sum()) / PPM ** 2, 3),
                           "lash_mm2": round(float(lash.sum()) / PPM ** 2, 3)}
        designs[e] = (g, zone, old, S_E, S_W, EYE_DEPTH)
    # refine the eye windows 2 levels BEFORE cutting
    nf0 = len(F)
    for lev in range(2):
        c = V[F].mean(1); sel = np.zeros(len(F), bool)
        for g, zone, *_ in designs.values():
            sel |= in_zone(c, g, zone, EYE_DEPTH + 0.3)
        idx = np.arange(len(F))
        V, F, _, idx = decal_refine.refine(V, F, idx, idx, sel)
        L, PAR, PROT, KIND = L[idx], PAR[idx], PROT[idx], KIND[idx]
    info["eyes"]["refine_faces"] = [nf0, int(len(F))]
    ncut = 0
    for e, (g, zone, old, S_E, S_W, dp) in designs.items():
        ncut += cut(S_E, g, zone, dp); ncut += cut(S_W, g, zone, dp)
    for e, (g, zone, old, S_E, S_W, dp) in designs.items():
        c = V[F].mean(1)
        zf = in_zone(c, g, zone, dp)
        fe = face_field(S_E, g); fw = face_field(S_W, g)
        m = zf & (fe < 0)
        L[m] = np.where(fw[m] < 0, WH, BK); PROT[m] = True; KIND[m] = 1
        oldf = zf & (hmap.sample(old.astype(float), g, c, 0.0) > 0.5)
        back = oldf & (fe >= 0) & np.isin(L, [BK, WH])
        L[back] = SK; PROT[back] = False; KIND[back] = 0
    info["eyes"]["cut_faces"] = ncut; info["eyes"]["mesh"] = mesh_ok(); info["eyes"]["s"] = round(time.time() - t0, 1)
    print("eyes", json.dumps(info["eyes"], default=float), flush=True)
    save("eyes")
    # eyes design sheet (grid colours after the cut)
    tiles = []
    for e, (g, zone, *_r) in designs.items():
        fid = g["fid"]; ok = fid >= 0
        im = np.full(fid.shape + (3,), 235, np.uint8)
        hexs = np.array([[193, 160, 132], [20, 20, 22], [241, 236, 225], [187, 30, 16]], np.uint8)
        # re-render ids on the new mesh: the old grid ids are stale, so use the colour field via sampling of labels
        tiles.append(im)
else:
    pass

# ================================================================ helpers for the band designs
mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
SC = job.s0()["scale"]


def band_along(A2, B2, pad, sel_side, inner_a, art_w, length, up_sign=1, trim_in=0.15):
    """band hugging the UPPER edge of pad (head-frame image), art width profile art_w (inner -> tail, mm, 10 bins),
    from the inner end, `length` mm long.  returns (band mask, stats)."""
    m = pad & sel_side
    ys, xs = np.nonzero(m)
    P = np.c_[A2[ys, xs], B2[ys, xs]]; mu = P.mean(0)
    U = np.linalg.svd(P - mu, full_matrices=False)[2]
    if U[1][1] < 0:
        U[1] = -U[1]
    T = (A2 - mu[0]) * U[0][0] + (B2 - mu[1]) * U[0][1]
    Pp = (A2 - mu[0]) * U[1][0] + (B2 - mu[1]) * U[1][1]
    tb, pb = T[m], Pp[m]
    step = 0.05
    bi = np.round((tb - tb.min()) / step).astype(int); nb = bi.max() + 1
    top = np.full(nb, -np.inf); bot = np.full(nb, np.inf)
    np.maximum.at(top, bi, pb); np.minimum.at(bot, bi, pb)
    ok = np.isfinite(top); tg = tb.min() + np.arange(nb) * step
    top = np.interp(tg, tg[ok], top[ok]); bot = np.interp(tg, tg[ok], bot[ok])
    topS = ndi.gaussian_filter1d(top, 0.5 / step, mode="nearest")
    # inner end: nearer the face midline (a = inner_a)
    ends = [mu + tg[0] * U[0], mu + tg[-1] * U[0]]
    inner_lo = abs(ends[0][0] - inner_a) < abs(ends[1][0] - inner_a)
    pad_len = float(tg[-1] - tg[0])
    Lb = min(length, pad_len - trim_in - 0.1)
    if inner_lo:
        s = (T - (tg[0] + trim_in)) / Lb
    else:
        s = ((tg[-1] - trim_in) - T) / Lb
    xs10 = (np.arange(10) + 0.5) / 10
    w = np.interp(s, np.r_[0, xs10, 1], np.r_[art_w[0] * 0.8, art_w, art_w[-1] * 0.8])
    w = np.maximum(w, 0.42)
    tp = np.interp(T, tg, topS)
    band = (s >= 0) & (s <= 1) & (Pp <= tp) & (Pp >= tp - w)
    wpad = top - bot
    st = {"pad_length_mm": round(pad_len, 2), "pad_width_median_mm": round(float(np.median(wpad)), 3),
          "pad_width_p90_mm": round(float(np.percentile(wpad, 90)), 3),
          "band_length_mm": round(float(Lb), 2), "band_width_profile_mm": [round(float(x), 3) for x in np.maximum(art_w, 0.42)]}
    return band, st


# ================================================================ 2 BROWS
if "brows" in STAGES:
    if "eyes" not in STAGES:
        zz = np.load(W / "b1_eyes.npz"); V = zz["v"].astype(float); F = zz["f"].astype(np.int64); L = zz["l"].astype(np.int64)
        PAR = zz["parent"].astype(np.int64); PROT = zz["protect"].astype(bool); KIND = zz["kind"].astype(np.int64)
    t0 = time.time()
    am = json.load(open(W / "art_measure.json"))
    eye_w_art = am["eye_w_px"]["imgL"]; EYE_W = 7.149
    prof_px = am["brow_imgL_L40"]["profile10_px"]          # tail -> inner (thin end = outer tail)
    art_w = np.array(prof_px[::-1]) / eye_w_art * EYE_W    # inner -> tail, mm
    art_w = ndi.gaussian_filter1d(art_w, 0.8, mode="nearest")
    ART_LEN = am["brow_imgL_L40"]["length_px"] / eye_w_art * EYE_W
    BROW_PPM, PAD_DEPTH = 40, 0.9
    rb = RLF.relief(V, F, (1.2, 4.8), 16.5, BROW_PPM, rad=1.5, ball=8.0)
    g = rb["g"]; A2, B2 = g["a"], g["b"]; fid = g["fid"]; okp = fid >= 0; fidc = np.maximum(fid, 0)
    bz = np.zeros(A2.shape, bool)
    for b in ("brow_l", "brow_r"):
        bd = mi[b]["band"]; ax = np.array(bd["axis"]); cen = np.array(bd["centre"]) * SC
        q0 = A2 - cen[0]; q1 = B2 - cen[1]; s_ = q0 * ax[0] + q1 * ax[1]; t_ = -q0 * ax[1] + q1 * ax[0]
        bz |= (s_ > bd["u0"] * SC - 0.8) & (s_ < bd["u1"] * SC + 0.8) & (np.abs(t_) < 2.6)
    bz &= B2 > 1.4
    pad = okp & (L[fidc] == BK) & PROT[fidc] & (KIND[fidc] != 1) & bz
    band = np.zeros_like(pad); st = {}
    for nm, side in (("R_img_left", A2 < 1.6), ("L_img_right", A2 >= 1.6)):
        b_, s_ = band_along(A2, B2, pad, side, 0.8, art_w, ART_LEN)
        band |= b_ & side; st[nm] = s_
    S_B = ndi.gaussian_filter(sdf(band, BROW_PPM), 0.06 * BROW_PPM)
    zone = ndi.binary_dilation(band | pad, structure=disk(0.5 * BROW_PPM)) & ndi.binary_dilation(bz, structure=disk(0.6 * BROW_PPM))
    A_b = areas(); L_b = L.copy()
    old_mm2 = float(A_b[(L == BK) & PROT & (KIND != 1) & in_zone(V[F].mean(1), g, zone, PAD_DEPTH)].sum())
    n = cut(S_B, g, zone, PAD_DEPTH)
    c = V[F].mean(1); zf = in_zone(c, g, zone, PAD_DEPTH); fe = face_field(S_B, g)
    oldb = zf & (L == BK) & PROT & (KIND != 1)
    newb = zf & (fe < 0) & ((L == SK) | oldb) & (KIND != 1)
    tosk = oldb & (fe >= 0)
    L[tosk] = SK; PROT[tosk] = False
    L[newb] = BK; PROT[newb] = True; KIND[newb] = 2
    A1 = areas()
    info["brows"] = {"art": {"eye_w_px": eye_w_art, "len_mm": round(ART_LEN, 2), "width_profile_inner_to_tail_mm":
                             [round(float(x), 3) for x in art_w]},
                     "sides": st, "cut_faces": n, "before_mm2": round(old_mm2, 2),
                     "after_mm2": round(float(A1[KIND == 2].sum()), 2),
                     "to_skin_mm2": round(float(A1[tosk].sum()), 2), "mesh": mesh_ok(), "s": round(time.time() - t0, 1)}
    # measured width of the result along the band (image): per 0.25 mm of length, perpendicular extent
    print("brows", json.dumps(info["brows"], default=float), flush=True)
    sh = np.full(A2.shape + (3,), 235, np.uint8); sh[okp] = 120; sh[pad] = [90, 60, 40]
    e1 = band & ~ndi.binary_erosion(band); sh[e1] = [0, 255, 0]
    Image.fromarray(sh[::-1] if False else sh).save(W / "b1_brows_design.png")
    save("brows")

# ================================================================ 3 MOUSTACHE
if "moustache" in STAGES:
    if "brows" not in STAGES:
        zz = np.load(W / "b1_brows.npz"); V = zz["v"].astype(float); F = zz["f"].astype(np.int64); L = zz["l"].astype(np.int64)
        PAR = zz["parent"].astype(np.int64); PROT = zz["protect"].astype(bool); KIND = zz["kind"].astype(np.int64)
    t0 = time.time()
    MOU_PPM, PAD_DEPTH = 50, 0.9
    mo = mi["mouth"]; mL = np.array(mo["left_uv"]) * SC; mR = np.array(mo["right_uv"]) * SC
    mc = 0.5 * (mL + mR); MW = float(np.linalg.norm(mR - mL))
    rm = RLF.relief(V, F, (mc[0], mc[1] + 1.5), 12.5, MOU_PPM, rad=1.2, ball=8.0)
    g = rm["g"]; A3, B3 = g["a"], g["b"]; fid = g["fid"]; okp = fid >= 0; fidc = np.maximum(fid, 0)
    ch = mL[1] + (mR[1] - mL[1]) * (A3 - mL[0]) / (mR[0] - mL[0])
    mz = (A3 > min(mL[0], mR[0]) - 4.5) & (A3 < max(mL[0], mR[0]) + 4.5) & (B3 > ch - 4.0) & (B3 < ch + 6.5)
    pad = okp & (L[fidc] == BK) & PROT[fidc] & (KIND[fidc] == 0) & mz
    # u along the corner chord (centred), v up from the chord
    du = (mR - mL) / MW; dv = np.array([-du[1], du[0]])
    if dv[1] < 0:
        dv = -dv
    Uu = (A3 - mc[0]) * du[0] + (B3 - mc[1]) * du[1]; Vv = (A3 - mc[0]) * dv[0] + (B3 - mc[1]) * dv[1]
    step = 0.05; ub = np.round(Uu[pad] / step).astype(int); u0 = ub.min(); nb = ub.max() - u0 + 1
    lo = np.full(nb, np.inf); hi = np.full(nb, -np.inf)
    np.minimum.at(lo, ub - u0, Vv[pad]); np.maximum.at(hi, ub - u0, Vv[pad])
    ug = (u0 + np.arange(nb)) * step; ok = np.isfinite(lo)
    lo = np.interp(ug, ug[ok], lo[ok]); hi = np.interp(ug, ug[ok], hi[ok])
    HALF = 0.62 * MW; T_ART = 0.12 * MW; T_MID = 1.3 * T_ART; T_TIP = 0.9; DROOP = 0.3   # T_TIP 0.6 -> 0.9: view_sawtooth saw 2 tip spikes (0.0092-0.0096 mm2)
    # try 1 (band on the lip border, 1.0 x art) left the raised sculpted strands above it in skin (coordinator).
    # try 2: band centred on the relief RIDGE of the sculpted moustache, 1.3 x the art width (coordinator's limit),
    # bottom never below the lip border (lips skin) nor below the corner chord - 0.3 mm (no droop).
    low = np.maximum(lo, -DROOP)
    low = ndi.gaussian_filter1d(low, 0.6 / step, mode="nearest") + 0.03
    rel = ndi.gaussian_filter(np.nan_to_num(rm["rel"], nan=0.0), 0.25 * MOU_PPM)
    lowI0 = np.interp(Uu, ug, low)
    srch = mz & okp & (Vv >= lowI0 - 0.1) & (Vv <= lowI0 + 4.5) & (np.abs(Uu) <= HALF)
    RTHR = max(0.04, 0.35 * float(np.percentile(rel[pad], 90)))
    sculpt = srch & (rel > RTHR)
    ubs = np.round(Uu[sculpt] / step).astype(int) - u0
    okb = (ubs >= 0) & (ubs < nb)
    wsum = np.bincount(ubs[okb], (rel[sculpt] - RTHR)[okb], nb); vsum = np.bincount(ubs[okb], ((rel[sculpt] - RTHR) * Vv[sculpt])[okb], nb)
    shi = np.full(nb, -np.inf); np.maximum.at(shi, ubs[okb], Vv[sculpt][okb])
    has = wsum > 1e-6
    ridge = np.interp(ug, ug[has], vsum[has] / wsum[has])
    ridge = ndi.gaussian_filter1d(ridge, 1.0 / step, mode="nearest")
    x = np.abs(ug) / HALF
    tk = np.where(x < 0.75, T_MID, T_MID + (T_TIP - T_MID) * np.clip((x - 0.75) / 0.25, 0, 1))
    bot = np.maximum(low, ridge - tk / 2)
    botI = np.interp(Uu, ug, bot); tkI = np.interp(Uu, ug, tk)
    band = (np.abs(Uu) <= HALF) & (Vv >= botI) & (Vv <= botI + tkI) & mz
    left_sk = sculpt & ~band
    S_M = ndi.gaussian_filter(sdf(band, MOU_PPM), 0.12 * MOU_PPM)     # 0.12: rounds the tip corners (0.08 left a 0.01 mm2 fleck)
    zone = ndi.binary_dilation(band | pad, structure=disk(0.5 * MOU_PPM)) & mz
    A_b = areas()
    old_mm2 = float(A_b[(L == BK) & PROT & (KIND == 0) & in_zone(V[F].mean(1), g, zone, PAD_DEPTH)].sum())
    n = cut(S_M, g, zone, PAD_DEPTH)
    c = V[F].mean(1); zf = in_zone(c, g, zone, PAD_DEPTH); fe = face_field(S_M, g)
    oldm = zf & (L == BK) & PROT & (KIND == 0)
    newm = zf & (fe < 0) & ((L == SK) | oldm)
    tosk = oldm & (fe >= 0)
    # the whole old moustache: BK components near the mouth that touch the old pad (the r1 droop was not protected)
    pm3 = 0.5 * (np.asarray(h["mouth"]["left"]) + np.asarray(h["mouth"]["right"]))
    near = np.linalg.norm(c - pm3, axis=1) < 13.0
    ei, ej = NS["face_adj"](F)
    kk = near[ei] & near[ej] & (L[ei] == BK) & (L[ej] == BK)
    ncomp, comp = connected_components(coo_matrix((np.ones(kk.sum()), (ei[kk], ej[kk])), shape=(len(F), len(F))), directed=False)
    seedc = np.unique(comp[oldm | newm])
    oldall = near & (L == BK) & np.isin(comp, seedc) & (KIND == 0) & ~newm & ~(zf & (fe < 0))
    tosk = tosk | oldall
    L[tosk] = SK; PROT[tosk] = False
    L[newm] = BK; PROT[newm] = True; KIND[newm] = 3
    A1 = areas()
    old_lo_tip = float(np.min(lo))
    cm = np.abs(ug) < 0.4 * MW
    info["moustache"] = {"mouth_w_mm": round(MW, 3), "half_len_mm": round(HALF, 2), "art_width_mm": round(T_ART, 3),
                         "band_width_mid_mm": round(T_MID, 3), "band_over_art": 1.3, "tip_mm": T_TIP,
                         "relief_thr_mm": round(RTHR, 3),
                         "sculpt_height_median_mm": round(float(np.median((shi - low)[cm & np.isfinite(shi)])), 3),
                         "ridge_above_lip_border_median_mm": round(float(np.median((ridge - low)[cm])), 3),
                         "raised_sculpt_left_in_skin_mm2_projected": round(float(left_sk.sum()) / MOU_PPM ** 2, 2),
                         "raised_sculpt_covered_pct": round(100 * float((sculpt & band).sum()) / max(1, sculpt.sum()), 1),
                         "r1_lowest_below_chord_mm": round(-old_lo_tip, 3),
                         "r1_thickness_median_mm": round(float(np.median((hi - lo)[cm])), 3),
                         "new_lowest_below_chord_mm": round(float(-bot.min()), 3), "cut_faces": n,
                         "before_mm2": round(old_mm2 + float(A_b[0:0].sum()), 2), "after_mm2": round(float(A1[KIND == 3].sum()), 2),
                         "to_skin_mm2": round(float(A1[tosk].sum()), 2), "old_droop_cleared_mm2": round(float(A1[oldall].sum()), 2),
                         "mesh": mesh_ok(), "s": round(time.time() - t0, 1)}
    print("moustache", json.dumps(info["moustache"], default=float), flush=True)
    sh = np.full(A3.shape + (3,), 235, np.uint8); sh[okp] = 120; sh[pad] = [90, 60, 40]
    sh[left_sk] = [200, 120, 120]
    e1 = band & ~ndi.binary_erosion(band); sh[e1] = [0, 255, 0]
    Image.fromarray(sh).save(W / "b1_moustache_design.png")
    save("moustache")

# ================================================================ 4 NAPE
if "nape" in STAGES:
    if "moustache" not in STAGES:
        zz = np.load(W / "b1_moustache.npz"); V = zz["v"].astype(float); F = zz["f"].astype(np.int64); L = zz["l"].astype(np.int64)
        PAR = zz["parent"].astype(np.int64); PROT = zz["protect"].astype(bool); KIND = zz["kind"].astype(np.int64)
    t0 = time.time()
    ei, ej = NS["face_adj"](F)
    # try 1 (behind the face plane - 3 mm) also smoothed the forehead hairline and ear rims and made 3 + 2 new 0.16-0.20 mm
    # notches there (hair_edge_score); try 2: only the back hair, > 20 mm behind the face plane (r1 notches at -28..-31)
    c = V[F].mean(1); behind = (c - o) @ en < -20.0
    # r1 hair_edge_score "back_hair" zone (the 6 notches) is the SKIN|black edge behind the face (no hair|sweatshirt
    # edge exists: hair meets the neck skin), so the pair is skin(0)/black(1) = the function's own labels
    bw = ((L[ei] == BK) & (L[ej] == SK)) | ((L[ei] == SK) & (L[ej] == BK))
    bf = np.zeros(len(F), bool); bf[ei[bw]] = True; bf[ej[bw]] = True
    bf &= behind & ~PROT
    d, _ = cKDTree(c[bf]).query(c, distance_upper_bound=2.0, workers=-1)
    zone = (d < 1.35) & np.isin(L, [BK, SK]) & ~PROT & behind
    Lt = np.where(L == BK, 1, np.where(L == SK, 0, 10 + L))
    A = NS["build_avg_mat"](len(V), F)
    A_b = areas(); L_b = L.copy()
    NAPE_IT = int(__import__("os").environ.get("NAPE_IT", 6))     # source hairline step: 6 passes
    V2, F2, Lt2, par = NS["smooth_binary_contour"](V, F, Lt, A, zone, smooth_iters=NAPE_IT)
    L2 = np.where(Lt2 == 1, BK, np.where(Lt2 == 0, SK, Lt2 - 10))
    A2_ = job.areas(V2, F2)
    ch_ = L2 != L_b[par]
    info["nape"] = {"boundary_faces": int(bf.sum()), "bbox": [np.round(c[bf].min(0), 2).tolist(), np.round(c[bf].max(0), 2).tolist()],
                    "zone_faces": int(zone.sum()), "changed_mm2": round(float(A2_[ch_].sum()), 3),
                    "black_to_skin_mm2": round(float(A2_[ch_ & (L2 == SK)].sum()), 3),
                    "skin_to_black_mm2": round(float(A2_[ch_ & (L2 == BK)].sum()), 3), "passes": NAPE_IT}
    V, F, L = V2, F2.astype(np.int64), L2.astype(np.int64)
    PAR, PROT, KIND = PAR[par], PROT[par], KIND[par]
    info["nape"]["mesh"] = mesh_ok(); info["nape"]["s"] = round(time.time() - t0, 1)
    print("nape", json.dumps(info["nape"], default=float), flush=True)
    save("nape")

# ================================================================ final
fa, fb, _ = meshops.face_adjacency(F, len(V))
nbod, _ = connected_components(coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(F), len(F))), directed=False)
A = areas()
info["final"] = {"mesh": mesh_ok(), "bodies": int(nbod),
                 "label_mm2": {job.NAMES[i]: round(float(A[L == i].sum()), 1) for i in range(4)},
                 "label_pct": {job.NAMES[i]: round(float(A[L == i].sum() / A.sum() * 100), 2) for i in range(4)},
                 "size_mm": np.round(V.max(0) - V.min(0), 2).tolist(), "seconds": round(time.time() - t00, 1)}
np.savez(HB / "final_r1b.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8),
         parent=PAR.astype(np.int32), protect=PROT, kind=KIND.astype(np.uint8))
prev = json.load(open(W / "b1.json")) if (W / "b1.json").exists() else {}
prev.update(info); json.dump(prev, open(W / "b1.json", "w"), indent=1, default=float)
print("final", json.dumps(info["final"]), flush=True)
