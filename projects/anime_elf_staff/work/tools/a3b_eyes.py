"""A3b eyes + brows ON THE SCULPT (coordinator brief A3B_BRIEF.md).  in: figure_a3_col.npz  out: figure_a3b.npz
Face frame from a3_color.json.  hmap id grid 50 px/mm (ssm hmap).  Per eye a sphere fitted to the sculpted eyeball
(ssm r1c eyefit approach: seed round the eye, |d| < 0.15 refits, eyeball = |d| < TOL connected to the seed) ->
eye WHITE = the visible eyeball inside the lid crease (SDF, gauss 0.15 mm).  IRIS = black disc, radius IRF x the mean
visible opening height (same size + same gaze both eyes), catchlight r 0.3 R at +0.42R/+0.42R (upper RIGHT as viewed).
LASH = upper lid rim + sculpted spikes by shape: top-hat of the height map (radius TH mm) above THR in a band round
the upper half of the eyeball, components touching the eyeball ring, closing + opening, gauss 0.18 mm.
CLEAN: within 4 mm of each eyeball every black / gold / gem / red face that is not ball / iris / lash -> skin, and
white faces (old lash wedges) within 2.6 mm -> skin.  BROWS = sculpted pads by band-pass relief (h - gauss(h, BSIG))
above BTHR in a box over each eye, biggest component, fill, smooth 0.2 mm -> white; old brow paint round the pad -> skin.
Eye + brow windows refined (decal_refine, faces > 0.004 mm2, 2 levels), conforming_cut per field, mean-vertex labels.
usage (cwd work/): a3b_eyes.py [DRY=1]"""
import sys, json, time, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap, decal_refine  # noqa: E402
from pipeline import conforming_cut as CC  # noqa: E402
from PIL import Image  # noqa: E402
t00 = time.time(); INFO = {}
SK, BK, WH, GD, GEM = 0, 1, 2, 3, 5
DRY = os.environ.get("DRY", "0") == "1"
PPM = 50; HALF = 17.0
TOL = float(os.environ.get("TOL", "0.10")); IRF = float(os.environ.get("IRF", "0.56"))
TH = float(os.environ.get("TH", "0.45")); THR = float(os.environ.get("THR", "0.12"))
BSIG = float(os.environ.get("BSIG", "0.8")); BTHR = float(os.environ.get("BTHR", "0.12"))
LBAND = float(os.environ.get("LBAND", "3.2"))


def log(*a):
    print(f"[{time.time() - t00:5.0f}s]", *a, flush=True)


def fit_sphere(X):
    A = np.c_[2 * X, np.ones(len(X))]; b = (X ** 2).sum(1)
    s = np.linalg.lstsq(A, b, rcond=None)[0]; c = s[:3]
    return c, float(np.sqrt(max(s[3] + c @ c, 1e-9)))


def sdf(m):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM


def disk(r):
    r = max(int(round(r * PPM)), 1); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return xx ** 2 + yy ** 2 <= r ** 2


def smooth_mask(m, sig):
    return ndi.gaussian_filter(sdf(m), sig * PPM)


z = np.load("figure_a3_col.npz")
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT0 = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json")); fr = J["face_frame"]
o, eu, ev, en = (np.array(fr[k], float) for k in ("o", "right", "up", "normal"))
n = len(F); c = V[F].mean(1); rel = c - o
keep = (np.abs(rel @ eu) < HALF + 1) & (np.abs(rel @ ev) < HALF + 1) & (rel @ en > -10)
G = hmap.grid(V, F, keep, o, eu, ev, en, ab=(0.0, 0.0), half=HALF, ppm=PPM)
FID = G["fid"]; hit = FID >= 0; A, B, P = G["a"], G["b"], G["P"]; Wp = G["W"]
jj, ii = np.meshgrid(np.arange(Wp), np.arange(Wp)); ok = np.isfinite(A)
Xa = np.c_[jj[ok], ii[ok], np.ones(ok.sum())]
ca_ = np.linalg.lstsq(Xa, A[ok], rcond=None)[0]; cb_ = np.linalg.lstsq(Xa, B[ok], rcond=None)[0]
AA = ca_[0] * jj + ca_[1] * ii + ca_[2]; BB = cb_[0] * jj + cb_[1] * ii + cb_[2]
Hh = np.where(np.isfinite(G["h"]), G["h"], np.nan)
Hf = np.where(np.isfinite(Hh), Hh, np.nanmin(Hh))
LBpx = np.where(hit, lb[np.clip(FID, 0, n - 1)], -1)
log("grid", Wp, "hit", hit.mean().round(3))
# ------------------------------------------------------------------ eyeball dome + opening (crease loop) + iris dish
BH = ndi.grey_closing(Hf, footprint=disk(0.4)) - Hf
BH = np.where(hit, BH, 0.0)
Minv = np.linalg.inv(np.array([[ca_[0], ca_[1]], [cb_[0], cb_[1]]]))


def ab2px(a, b):
    q = Minv @ np.vstack([np.ravel(a) - ca_[2], np.ravel(b) - cb_[2]])
    return q[0], q[1]                                               # col, row


def polar(pa, pb, img, r0=0.3, r1=7.5, dr=0.02, nth=720):
    th = np.linspace(0, 2 * np.pi, nth, endpoint=False); rr = np.arange(r0, r1, dr)
    a = pa + np.outer(np.cos(th), rr); b = pb + np.outer(np.sin(th), rr)
    col, row = ab2px(a, b)
    v = ndi.map_coordinates(img, [row, col], order=1, mode="nearest").reshape(len(th), len(rr))
    return th, rr, v


def circ_smooth(x, w):
    from scipy.ndimage import median_filter, gaussian_filter1d
    return gaussian_filter1d(median_filter(x, size=w, mode="wrap"), w / 4, mode="wrap")


eyes = {}
OPEN_T = float(os.environ.get("OPEN_T", "0.15")); OPEN2 = float(os.environ.get("OPEN2", "0.20")); DT = float(os.environ.get("DT", "0.15")); RISE = float(os.environ.get("RISE", "0.15")); IRIS_T = float(os.environ.get("IRIS_T", "0.05"))
for nm in ("eye_L", "eye_R"):
    ga, gb = J["eyes"][nm]["iris_c_ab"]
    seed = hit & (np.hypot(AA - ga, BB - gb) < 1.8)
    cc, R = fit_sphere(P[seed])
    for _ in range(6):
        d = np.linalg.norm(np.nan_to_num(P) - cc, axis=2) - R
        pa, pb = (cc - o) @ eu, (cc - o) @ ev
        on = hit & (np.abs(d) < 0.15) & (np.hypot(AA - pa, BB - pb) < 0.35 * R)
        cc, R = fit_sphere(P[on])
    rms = float(np.sqrt(np.mean(d[on] ** 2)))
    pa, pb = (cc - o) @ eu, (cc - o) @ ev
    th, rr, v = polar(pa, pb, BH)
    r_open = np.full(len(th), np.nan); r_iris = np.full(len(th), np.nan)
    for k in range(len(th)):
        idx = np.flatnonzero((v[k] > OPEN_T) & (rr > 1.2))
        if len(idx):
            i0 = idx[0]; seg = v[k, i0:i0 + int(0.4 / 0.02)]; r_open[k] = rr[i0 + int(np.argmax(seg))]
        idx2 = np.flatnonzero((v[k] > IRIS_T) & (rr > 1.2))
        if len(idx2) and np.isfinite(r_open[k]) and rr[idx2[0]] < r_open[k] - 0.35:
            i0 = idx2[0]; seg = v[k, i0:i0 + int(0.3 / 0.02)]; r_iris[k] = rr[i0 + int(np.argmax(seg))]
    r_open = np.where(np.isfinite(r_open), r_open, np.nanmedian(r_open))
    r_s = circ_smooth(r_open, 31)
    ang = np.arctan2(BB - pb, AA - pa) % (2 * np.pi); rad = np.hypot(AA - pa, BB - pb)
    rb = np.interp(ang, np.r_[th, 2 * np.pi], np.r_[r_s, r_s[0]])
    S = ndi.gaussian_filter(sdf(rad < rb), 0.15 * PPM); ball = S < 0
    # iris dish circle (algebraic fit on the dish crease points, 3 rejection rounds)
    okk = np.isfinite(r_iris)
    xa, xb = pa + r_iris[okk] * np.cos(th[okk]), pb + r_iris[okk] * np.sin(th[okk])
    for _ in range(3):
        M_ = np.c_[2 * xa, 2 * xb, np.ones(len(xa))]; sol = np.linalg.lstsq(M_, xa ** 2 + xb ** 2, rcond=None)[0]
        ic = sol[:2]; irr = float(np.sqrt(sol[2] + ic @ ic)); res = np.abs(np.hypot(xa - ic[0], xb - ic[1]) - irr)
        k_ = res < max(0.12, 2.5 * np.median(res)); xa, xb = xa[k_], xb[k_]
    # opening = the LID crease: rays from the dish centre, first STRONG crease (BH > OPEN2) at r >= dish r - 0.4,
    # snapped to its valley bottom (local max within 0.3 mm); circular median + gauss
    th2, rr2, v2 = polar(ic[0], ic[1], BH, r0=irr - 0.4, r1=irr + 2.6)
    _, _, h2 = polar(ic[0], ic[1], Hf, r0=irr - 0.4, r1=irr + 2.6)
    r2 = np.full(len(th2), np.nan); n_second = 0
    for k in range(len(th2)):
        idx = np.flatnonzero(v2[k] > OPEN2)
        if len(idx):
            i0 = idx[0]; seg = v2[k, i0:i0 + int(0.3 / 0.02)]; ip = i0 + int(np.argmax(seg)); r2[k] = rr2[ip]
            # a low rise after this valley = eyeball white (not the lid): take the next strong crease
            rise = h2[k, ip:ip + int(0.6 / 0.02)].max() - h2[k, ip]
            lowi = np.flatnonzero(v2[k, ip:] < 0.5 * OPEN2)
            nxt = idx[idx > ip + lowi[0]] if len(lowi) else idx[:0]
            if rise < RISE and len(nxt):
                j0 = nxt[0]; seg = v2[k, j0:j0 + int(0.3 / 0.02)]; r2[k] = rr2[j0 + int(np.argmax(seg))]; n_second += 1
    INFO.setdefault("open_second_crease_rays", {})[nm] = n_second
    r2 = np.where(np.isfinite(r2), r2, np.nanmedian(r2))
    r_s = circ_smooth(r2, 41)
    ang = np.arctan2(BB - ic[1], AA - ic[0]) % (2 * np.pi); rad = np.hypot(AA - ic[0], BB - ic[1])
    rb = np.interp(ang, np.r_[th2, 2 * np.pi], np.r_[r_s, r_s[0]])
    S = ndi.gaussian_filter(sdf(rad < rb), 0.15 * PPM); ball = S < 0
    cols = np.flatnonzero(ball.any(0)); a_cols = AA[0, cols]
    top = np.array([BB[ball[:, j], j].max() for j in cols]); bot = np.array([BB[ball[:, j], j].min() for j in cols])
    eyes[nm] = dict(c=cc, R=R, pa=pa, pb=pb, rms=rms, S=S, ball=ball, a_cols=a_cols, top=top, bot=bot, dish_c=ic, dish_r=irr,
                    dish_pts=int(len(xa)), dish_rms=float(np.sqrt(np.mean(res[k_] ** 2))),
                    width=float(a_cols.max() - a_cols.min()), area=float(ball.sum() / PPM ** 2))
    log(nm, "dome R %.3f rms %.4f | opening w %.2f area %.1f | dish c (%.2f, %.2f) r %.3f pts %d rms %.3f" % (
        R, rms, eyes[nm]["width"], eyes[nm]["area"], ic[0], ic[1], irr, len(xa), eyes[nm]["dish_rms"]))
# ------------------------------------------------------------------ iris = the sculpted dish (same radius both eyes)
OHs = []
for nm, e in eyes.items():
    k = int(np.argmin(np.abs(e["a_cols"] - e["dish_c"][0]))); OHs.append(float(e["top"][k] - e["bot"][k]))
Ri = float(np.mean([e["dish_r"] for e in eyes.values()]))
INFO["eyes"] = {}
for (nm, e), OH in zip(eyes.items(), OHs):
    a_c, b_c = e["dish_c"]
    e["S_iris"] = np.hypot(AA - a_c, BB - b_c) - Ri
    e["S_catch"] = np.hypot(AA - (a_c + 0.42 * Ri), BB - (b_c + 0.42 * Ri)) - 0.3 * Ri
    e["ic"] = (a_c, b_c)
    INFO["eyes"][nm] = dict(dome_R=round(e["R"], 3), dome_rms=round(e["rms"], 4), dish_r_fit=round(e["dish_r"], 3), dish_fit_rms=round(e["dish_rms"], 3),
                           opening_width=round(e["width"], 3), opening_height_at_iris=round(OH, 3), opening_area_mm2=round(e["area"], 2),
                           iris_r=round(Ri, 3), iris_r_over_opening_h=round(Ri / OH, 3), iris_c_ab=[round(float(a_c), 3), round(float(b_c), 3)],
                           iris_offset_from_opening_centre=round(float(a_c - 0.5 * (e["a_cols"].min() + e["a_cols"].max())), 3),
                           catch_r=round(0.3 * Ri, 3), catch_side="upper right as viewed (art), both eyes")
# ------------------------------------------------------------------ lash / lid rim by shape (top-hat)
TOP = Hf - ndi.grey_opening(Hf, footprint=disk(TH))
TOP = np.where(hit, TOP, 0.0)
for nm, e in eyes.items():
    dball = sdf(e["ball"])
    e["dball"] = dball
    # chord through the eye corners: lash only above it (upper lid)
    j0, j1 = 0, len(e["a_cols"]) - 1
    p0 = (e["a_cols"][j0], 0.5 * (e["top"][j0] + e["bot"][j0])); p1 = (e["a_cols"][j1], 0.5 * (e["top"][j1] + e["bot"][j1]))
    chord = p0[1] + (p1[1] - p0[1]) * (AA - p0[0]) / (p1[0] - p0[0])
    upper = BB > chord - 0.2
    band = (dball > -0.05) & (dball < LBAND) & upper
    cand = band & (TOP > THR)
    rimring = (dball > -0.05) & (dball < 0.55) & upper
    L_, nl = ndi.label(cand); keepc = np.unique(L_[rimring & cand]); keepc = keepc[keepc > 0]
    lash = np.isin(L_, keepc)
    lash |= rimring & (dball < 0.30)                                   # the lid line itself always black
    lash = ndi.binary_closing(lash, disk(0.2)); lash = ndi.binary_opening(lash, disk(0.08))
    lash = ndi.binary_fill_holes(lash | e["ball"]) & ~e["ball"]
    L_, nl = ndi.label(lash); sz = np.bincount(L_.ravel()); sz[0] = 0
    lash = np.isin(L_, np.flatnonzero(sz > 0.08 * PPM ** 2))
    e["S_lash"] = np.maximum(smooth_mask(lash | e["ball"], 0.18), -e["S"])   # outside the ball only
    e["dball"] = dball; e["upper"] = upper
    INFO["eyes"][nm]["lash_area_mm2"] = round(float((e["S_lash"] < 0).sum() / PPM ** 2), 2)
# ------------------------------------------------------------------ brows: sculpted pads (band-pass relief)
BP = Hf - ndi.gaussian_filter(Hf, BSIG * PPM)
BP = np.where(hit, BP, 0.0)
brows = []; pads = []
SEEDS = {"eye_L": (-5.5, 8.0), "eye_R": (7.0, 7.3)}
for nm, e in eyes.items():
    sa, sb = SEEDS[nm]
    box = (np.abs(AA - sa) < 5.5) & (np.abs(BB - sb) < 3.5) & hit & (e["dball"] > 1.5)
    m = box & (BP > BTHR) & (BH < 0.06)
    m = ndi.binary_opening(m, disk(0.12))
    L_, nl = ndi.label(m)
    px = np.unravel_index(np.argmin(np.hypot(AA - sa, BB - sb) + 99 * ~m), m.shape)
    m = L_ == L_[px]
    m = ndi.binary_closing(m, disk(0.35)); m = ndi.binary_fill_holes(m)
    pads.append(m)
# balance: compare the right pad mirrored about the midline (a = mean dome a) with the left pad
mid = 0.5 * (eyes["eye_L"]["pa"] + eyes["eye_R"]["pa"])
col, row = ab2px(2 * mid - AA.ravel(), BB.ravel())
mirR = ndi.map_coordinates(pads[1].astype(float), [row, col], order=1).reshape(AA.shape) > 0.5
mirL = ndi.map_coordinates(pads[0].astype(float), [row, col], order=1).reshape(AA.shape) > 0.5
iou = float((pads[0] & mirR).sum() / max((pads[0] | mirR).sum(), 1))
INFO["brows_raw"] = dict(L_mm2=round(float(pads[0].sum() / PPM ** 2), 2), R_mm2=round(float(pads[1].sum() / PPM ** 2), 2), mirror_iou=round(iou, 3))
# symmetric design: each side = (own pad OR mirrored other pad) restricted to raised surface (BP > BTHR/3) or the hair
raised = (BP > BTHR / 3) | (LBpx == WH)
padL, padR = pads[0], pads[1]          # exact pads (mirror union added a blob on the fringe: dropped)
for nm, m in (("eye_L", padL), ("eye_R", padR)):
    m = ndi.binary_closing(m, disk(0.35)); m = ndi.binary_fill_holes(m); m = ndi.binary_opening(m, disk(0.15))
    Sb = smooth_mask(m, 0.20); brows.append(Sb)
    INFO.setdefault("brows", {})[nm] = dict(area_mm2=round(float((Sb < 0).sum() / PPM ** 2), 2),
                                           a=[round(float(AA[0][(Sb < 0).any(0)].min()), 2), round(float(AA[0][(Sb < 0).any(0)].max()), 2)],
                                           b=[round(float(BB[:, 0][(Sb < 0).any(1)].min()), 2), round(float(BB[:, 0][(Sb < 0).any(1)].max()), 2)])
log("eyes", json.dumps(INFO["eyes"]))
log("brows", json.dumps(INFO["brows"]))
S_ball = np.minimum(eyes["eye_L"]["S"], eyes["eye_R"]["S"])
S_iris = np.minimum(eyes["eye_L"]["S_iris"], eyes["eye_R"]["S_iris"])
S_catch = np.minimum(eyes["eye_L"]["S_catch"], eyes["eye_R"]["S_catch"])
S_lash = np.minimum(eyes["eye_L"]["S_lash"], eyes["eye_R"]["S_lash"])
S_brow = np.minimum(brows[0], brows[1])
D_ball = np.minimum(eyes["eye_L"]["dball"], eyes["eye_R"]["dball"])
# ------------------------------------------------------------------ debug images
def norm(x, lo, hi):
    return (np.clip((x - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)


g = np.stack([norm(TOP, 0, 0.4)] * 3, -1)
for S_, col in ((S_ball, (0, 255, 0)), (S_lash, (255, 0, 0)), (S_brow, (0, 128, 255)), (S_iris, (255, 255, 0)), (S_catch, (255, 0, 255))):
    m_ = S_ < 0; g[m_ ^ ndi.binary_erosion(m_)] = col
Image.fromarray(g).save("renders/a3b_dbg_tophat.png")
g2 = np.stack([norm(BP, -0.4, 0.6)] * 3, -1)
m_ = S_brow < 0; g2[m_ ^ ndi.binary_erosion(m_)] = (0, 128, 255)
Image.fromarray(g2).save("renders/a3b_dbg_browbp.png")
Image.fromarray(norm(BH, 0, 0.25)).save("renders/a3b_dbg_bh.png")
pal = np.array([[210, 180, 140], [20, 20, 22], [244, 244, 244], [255, 204, 51], [200, 0, 0], [255, 204, 51], [255, 0, 255]], np.uint8)
lp = pal[np.clip(np.where(LBpx < 0, 6, LBpx), 0, 6)]
for S_, col in ((S_ball, (0, 255, 0)), (S_lash, (255, 0, 0)), (S_brow, (0, 128, 255))):
    m_ = S_ < 0; lp[m_ ^ ndi.binary_erosion(m_)] = col
Image.fromarray(lp).save("renders/a3b_dbg_labels.png")
json.dump(INFO, open("a3b_eyes.json", "w"), indent=1)
if DRY:
    log("DRY done"); sys.exit(0)
# ------------------------------------------------------------------ refine + cut + label
hm = np.where(np.isfinite(G["h"]), G["h"], -99.0)
S_win = np.minimum(np.minimum(S_ball, D_ball - 4.2), S_brow - 1.0)       # eye + 4.2 mm, brows + 1 mm


def zone_v(Pp):
    hmv = hmap.sample(hm, G, Pp, -99.0); hP = (Pp - o) @ en
    return (hP > hmv - 0.35) & (hmap.sample(S_win, G, Pp, 9.0) < 0.0)


def areas(V_, F_):
    return np.linalg.norm(np.cross(V_[F_[:, 1]] - V_[F_[:, 0]], V_[F_[:, 2]] - V_[F_[:, 0]]), axis=1) / 2


PROT = PROT0.copy()
for lev in range(2):
    cF = V[F].mean(1)
    near_feat = hmap.sample(np.minimum(np.minimum(np.abs(S_ball), np.abs(S_lash)), np.minimum(np.abs(S_brow), np.minimum(np.abs(S_iris), np.abs(S_catch)))), G, cF, 9.0) < 0.35
    sel = zone_v(cF) & near_feat & (areas(V, F) > 0.004)
    pidx = np.arange(len(F))
    V, F, lb, pidx = decal_refine.refine(V, F, lb, pidx, sel)
    V = np.asarray(V, float); F = np.asarray(F, np.int64)
    RGB, PAR, KIND, PROT = RGB[pidx], PAR[pidx], KIND[pidx], PROT[pidx]
    log(f"refine level {lev + 1}: {len(F)} faces (sel {sel.sum()})")
inside_any = S_ball < 0.05
fields = dict(S_ball=S_ball, S_lash=S_lash, S_brow=S_brow,
              S_iris=np.where(inside_any, S_iris, 9.0), S_catch=np.where(inside_any, S_catch, 9.0))
for key, img in fields.items():
    vm = zone_v(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(img, G, V[vm], 9.0)
    if key in ("S_iris", "S_catch"):
        sv[hmap.sample(S_ball, G, V, 9.0) > 0.05] = np.nan
    pid = np.arange(len(F))
    V, F, arrs, ncut = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT, pid])
    lb, RGB, PAR, KIND, PROT, pid = arrs
    log(f"cut {key}: {ncut} faces cut -> {len(F)}")
vm = zone_v(V)


def vfield(img, fill=9.0):
    s = np.full(len(V), fill); s[vm] = hmap.sample(img, G, V[vm], fill); return s[F].mean(1)


fS_ball, fS_lash, fS_brow, fS_iris, fS_catch = (vfield(fields[k]) for k in ("S_ball", "S_lash", "S_brow", "S_iris", "S_catch"))
fD = vfield(D_ball)
fz = vm[F].all(1)
L_before = lb.copy()
# 1 clean texture paint round the eyes (not ball / lash): dark / gold / gem / red -> skin; white wedges near -> skin
ring4 = fz & (fD < 4.0) & (fS_ball >= 0) & (fS_lash >= 0) & (fS_brow >= 0)
INFO["clean_dark_to_skin_faces"] = int((ring4 & np.isin(lb, [BK, GD, GEM, 4])).sum())
lb[ring4 & np.isin(lb, [BK, GD, GEM, 4])] = SK
w_ring = fz & (fD < 2.6) & (fS_ball >= 0) & (fS_lash >= 0) & (fS_brow >= 0) & (lb == WH)
INFO["clean_white_to_skin_faces"] = int(w_ring.sum()); lb[w_ring] = SK
# 2 eye
inside = fz & (fS_ball < 0)
lb[inside] = WH; lb[inside & (fS_iris < 0)] = BK; lb[inside & (fS_catch < 0)] = WH
lb[fz & (fS_ball >= 0) & (fS_lash < 0)] = BK
# 3 brows: pad white; white old brow paint within 1.2 mm of the pad -> skin unless part of the hair (big component)
lb[fz & (fS_brow < 0)] = WH
nV = len(V); E = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); fi = np.tile(np.arange(len(F)), 3)
key = E[:, 0] * (nV + 1) + E[:, 1]; oo = np.argsort(key, kind="stable"); kk = key[oo]; s_ = np.flatnonzero(kk[1:] == kk[:-1])
fa, fb = fi[oo][s_], fi[oo][s_ + 1]
ar = areas(V, F)
wm = (lb == WH) & ~(fz & (fS_brow < 0)) & ~(fz & (fS_ball < 0))
same = wm[fa] & wm[fb]
nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))), directed=False)
csz = np.bincount(comp, weights=ar * wm, minlength=nc)
old_brow = fz & wm & (fS_brow < 1.2) & (csz[comp] < 150.0)
INFO["old_brow_to_skin_faces"] = int(old_brow.sum()); lb[old_brow] = SK
PROT[fz & ((fS_ball < 0) | (fS_lash < 0) | (fS_brow < 0))] = True
# 4 no gold / gem anywhere on the face (head front, above the chin)
cF = V[F].mean(1); relF = cF - o
face_box = (np.abs(relF @ eu) < 16) & (relF @ ev > -16) & (relF @ ev < 14) & (relF @ en > -6)
gface = face_box & np.isin(lb, [GD, GEM])
INFO["face_gold_gem_faces"] = int(gface.sum()); INFO["face_gold_gem_mm2"] = round(float(ar[gface].sum()), 2)
INFO["face_gold_gem_centroids"] = [np.round(cF[gface].mean(0), 2).tolist()] if gface.any() else []
np.save("a3b_face_gold_mask.npy", gface)
INFO["changed_faces"] = int((lb != L_before).sum())
np.savez("figure_a3b.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
         parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
_, cnt = np.unique(E, axis=0, return_counts=True)
INFO["figure"] = dict(faces=int(len(F)), edges_not2=int((cnt != 2).sum()),
                      area_mm2={nm: round(float(ar[lb == k].sum()), 1) for k, nm in ((0, "skin"), (1, "black"), (2, "white"), (3, "gold"), (5, "gem"))})
json.dump(INFO, open("a3b_eyes.json", "w"), indent=1)
log("figure", INFO["figure"], "face gold/gem", INFO["face_gold_gem_mm2"])
log("done")
