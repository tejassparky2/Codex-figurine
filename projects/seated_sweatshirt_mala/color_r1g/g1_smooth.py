"""color_r1g g1 (= color_r1e/e1_smooth.py on final_r1f.npz, owner 2026-12-10: "reduce the eyebrows and mustag so it
looks like art"): brows = same r1e mid-line, radius R_MM and a-range from the art (eye-width units, work/g0_art.json);
moustache = designed stroke along the lower edge of the r1f moustache, ends at the sculpt mouth corners, art thickness
profile.  Black of that kind outside the design -> skin, also on grazing faces the grid does not see (CLEAN).
color_r1e e1: SMOOTH, EVEN brows + moustache that still cover the clay strands coloured in r1d (owner 2026-12-10 on
r1d: "Not smooth and even"; r1d outlines followed every strand tip: ragged edges, hooked claw at the img-left brow inner
end, brows of different widths).  Input ../color_r1d/final_r1d.npz (eyes, nape, mala, bindi, specks unchanged).
Head-frame grid (hmap.grid, 50 px/mm, d1 helpers).  The r1d black of each kind (2 brow, 3 moustache) = strands to cover.
  BROWS  = designed STROKE: centre line = robust deg-2 fit b(a) of the r1d band mid-line (the inner 18 % that holds the
           claw is left out of the fit), radius r(t) = R * p(t), t = 0 inner end .. 1 tail tip, p rises 0.78 -> 1 at
           t = TP (~1/3) and tapers to 0.10 at the tail (pointed); union of disks along the line -> ONE round inner end,
           tapered tail.  SAME profile p and SAME R on both brows: R = quantile Q of need(t)/p(t) over both brows
           (need = half-band of the closed r1d mask about the fitted line).
  MOUSTACHE = SDF of the closed (1 mm) r1d mask, mirrored about the mouth centre (mean of S and its mirror), gauss
           smoothed (SIG_M), threshold at +DIL (<= 0.2 mm dilation).
Conforming cut on the final outline (pipeline/conforming_cut), label by the mean vertex field.  Inside the zone (the
grid-visible surface round the feature) skin|this-kind black -> black inside the design, skin outside.  Faces the grid
does not see (grazing tail / curl undersides) keep their r1d label.
out: final_r1e.npz, work/e1.json, work/e1_<feature>.jpg (H with r1d (orange) / r1e (red) outlines)"""
import sys, json, time, os
from pathlib import Path
HE = Path(__file__).resolve().parent
sys.path.insert(0, str(HE.parent / "color_r1"))
import numpy as np, job  # noqa: E402
sys.path.insert(0, str(job.H / "tools"))
import hmap  # noqa: E402
import meshops  # noqa: E402
from pipeline import conforming_cut as CC  # noqa: E402
from scipy import ndimage as ndi  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
import cv2  # noqa: E402

W = HE / "work"; W.mkdir(exist_ok=True)
SK, BK, WH, RD = range(4)
PPM = 50
TP = float(os.environ.get("TP", "0.3")); P0 = float(os.environ.get("P0", "0.9")); PT = float(os.environ.get("PT", "0.35"))
Q = float(os.environ.get("Q", "0.65")); EXCL = float(os.environ.get("EXCL", "0.04"))
SIG_M = float(os.environ.get("SIG_M", "0.45")); DIL = float(os.environ.get("DIL", "0.15"))
MIRW = float(os.environ.get("MIRW", "0.5"))
NP = float(os.environ.get("NP", "95")); TR0 = float(os.environ.get("TR0", "0.05")); TR1 = float(os.environ.get("TR1", "0.9"))
DRY = os.environ.get("DRY", "0") == "1"
# r1e try 1: inner cap start 0.9 r0 crossed the brow window (a = -1.0) by 0.07 mm; zone without steep pixels left r1d
# strand flicks on the grazing brow tail / curl flanks (bust-front renders): STEEPZ=0 drops the steep mask from the zone
BHALF = float(os.environ.get("BHALF", "8.0")); EXT = float(os.environ.get("EXT", "0.0")); TAILB = float(os.environ.get("TAILB", "-0.5")); CAP = float(os.environ.get("CAP", "1.08")); STEEPZ = os.environ.get("STEEPZ", "0") == "1"
OUTN = os.environ.get("OUT", "final_r1g.npz")
EW = 0.5 * (7.08 + 7.03)                       # model eye width mm (intake measure, both eyes)
R_MM = float(os.environ.get("R_MM", str(0.5 * 0.19 * EW)))     # art brow max thickness 0.19 EW
B_IN = float(os.environ.get("B_IN", "0.05")); B_OUT = float(os.environ.get("B_OUT", "0.15"))   # EW past inner/outer eye corner
HM_C = float(os.environ.get("HM_C", str(0.15 * EW))); HM_MAX = float(os.environ.get("HM_MAX", str(0.20 * EW)))
HM_END = float(os.environ.get("HM_END", str(0.09 * EW))); HM_TP = float(os.environ.get("HM_TP", "0.45"))
GAPF = float(os.environ.get("GAPF", str(0.60 / 0.78))); LEN_EW = float(os.environ.get("LEN_EW", "1.17"))
M_EXT = float(os.environ.get("M_EXT", "0.0")); GAP = float(os.environ.get("GAP", "0.0")); CLEAN = float(os.environ.get("CLEAN", "0.05"))
t00 = time.time()
info = {"params": dict(CAP=CAP, STEEPZ=STEEPZ, TP=TP, P0=P0, PT=PT, Q=Q, EXCL=EXCL, SIG_M=SIG_M, DIL=DIL, MIRW=MIRW, NP=NP, TR=[TR0, TR1])}
z = np.load(HE.parent / "color_r1f/final_r1f.npz")
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
PAR = z["parent"].astype(np.int64); PROT = z["protect"].astype(bool); KIND = z["kind"].astype(np.int64)
O1C = z["orig"].astype(np.int64); OD = z["orig_r1d"].astype(np.int64); OE = z["orig_r1e"].astype(np.int64)
ORIG = np.arange(len(F)); L0 = L.copy(); K0 = KIND.copy()
h = job.head(); o, eu, ev, en = h["origin"], h["right"], h["up"], h["normal"]


def abh(P):
    q = P - o
    return q @ eu, q @ ev, q @ en


def sdf(m):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM


def disk(r_px):
    r = int(np.ceil(r_px)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return xx ** 2 + yy ** 2 <= r_px ** 2


def in_zone(P, g, zone, depth):
    hm = hmap.sample(np.where(np.isfinite(g["h"]), g["h"], -99), g, P, -99)
    _, _, hP = abh(P)
    return (hmap.sample(zone.astype(float), g, P, 0.0) > 0.5) & (hP > hm - depth) & ((P - o) @ en > -8)


def mesh_ok():
    _, _, cnt = meshops.unique_edges(F, len(V))
    return {"faces": int(len(F)), "open": int((cnt == 1).sum()), "nonmanifold": int((cnt > 2).sum())}


def setup(kind_id, ab, half, sel_side=None):
    g = hmap.grid(V, F, np.ones(len(F), bool), o, eu, ev, en, ab=ab, half=half, ppm=PPM)
    fid = g["fid"]; fc = np.maximum(fid, 0); ok = fid >= 0
    side = np.ones_like(ok) if sel_side is None else (sel_side * np.nan_to_num(g["a"]) > 0)
    old = ok & (KIND[fc] == kind_id) & (L[fc] == BK) & side
    eye = ok & (KIND[fc] == 1)
    block = ndi.binary_dilation(eye, structure=disk(0.35 * PPM)) | (ok & (L[fc] == RD)) | (ok & (L[fc] == WH)) | \
        (ok & (L[fc] == BK) & (KIND[fc] != kind_id))
    Hf = np.where(ok, g["h"], np.nanmedian(g["h"][ok]))
    gy, gx = np.gradient(Hf, 1.0 / PPM)
    steep = ndi.binary_dilation(np.hypot(gx, gy) > np.tan(np.radians(70)), iterations=2)
    return g, ok, old, block, steep


def debug(g, old, B, block, tag):
    H = g["h"]; lo, hi = np.nanpercentile(H, 2), np.nanpercentile(H, 99.5)
    y = np.clip((np.nan_to_num(H, nan=lo) - lo) / max(hi - lo, 1e-9), 0, 1)
    im = cv2.cvtColor((y * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    for m, col in ((old, (0, 140, 255)), (B, (0, 0, 255)), (block, (0, 200, 0))):
        cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(im, cs, -1, col, 1)
    cv2.imwrite(str(W / f"g1_{tag}.jpg"), im)


def outline_stats(B):
    """max curvature (1/mm) of the design outline, measured on the 0.05 mm-smoothed contour (sub-pixel noise off)."""
    cs, _ = cv2.findContours(B.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = []
    for c in cs:
        p = c[:, 0, :].astype(float) / PPM
        if len(p) < 30:
            continue
        ps = ndi.gaussian_filter1d(p, 3.0, axis=0, mode="wrap")   # 3 px = 0.06 mm
        d1 = np.gradient(ps, axis=0); d2 = np.gradient(d1, axis=0)
        k = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.maximum(np.hypot(*d1.T) ** 3, 1e-12)
        out.append(float(np.percentile(k, 99.5)))
    return round(max(out), 2) if out else None


def apply(g, B, zone, kind_id, sel_side=None):
    """conforming cut on the smooth outline; in the zone: skin | this-kind black -> black inside, skin outside."""
    global V, F, L, PAR, PROT, KIND, ORIG, O1C, OD, OE
    S_B = ndi.gaussian_filter(sdf(B), 0.02 * PPM)
    vm = in_zone(V, g, zone, 0.9)
    sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S_B, g, V[vm], 9.0)
    V, F, arrs, n = CC.split(V, F, sv, [L, PAR, PROT, KIND, ORIG, O1C, OD, OE])
    L, PAR, PROT, KIND, ORIG, O1C, OD, OE = arrs
    c = V[F].mean(1); a, _, _ = abh(c)
    zf = in_zone(c, g, zone, 0.9)
    if sel_side is not None:
        zf &= sel_side * a > 0
    fe = hmap.sample(S_B, g, V, 9.0)[F].mean(1)
    mine = (L == SK) | ((L == BK) & (KIND == kind_id))
    A_ = job.areas(V, F)
    tob = zf & mine & (fe < 0) & (L == SK)
    tos = zf & mine & (fe >= 0) & (L == BK)
    L[tob] = BK; PROT[tob] = True; KIND[tob] = kind_id
    L[tos] = SK; PROT[tos] = False; KIND[tos] = 0
    side_ok = np.ones(len(F), bool) if sel_side is None else (sel_side * a > 0)
    fs = hmap.sample(S_B, g, c, 9.0)
    cl = side_ok & ~zf & (L == BK) & (KIND == kind_id) & (fs > CLEAN)
    L[cl] = SK; PROT[cl] = False; KIND[cl] = 0
    return {"cut_faces": int(n), "skin_to_black_mm2_3d": round(float(A_[tob].sum()), 3),
            "black_to_skin_mm2_3d": round(float(A_[tos].sum()), 3), "grazing_black_to_skin_mm2_3d": round(float(A_[cl].sum()), 3)}


def stroke(P, r, shape):
    """union of disks along polyline P (N,2 px) with radii r (px): signed distance field (px)."""
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    D = np.full(shape, 1e9)
    for (x, y), rr in zip(P, r):
        np.minimum(D, np.hypot(xx - x, yy - y) - rr, out=D)
    return D


def p_of_t(t):
    t = np.asarray(t, float)
    up = P0 + (1 - P0) * np.sin(np.pi / 2 * np.clip(t / TP, 0, 1))
    s = np.clip((t - TP) / (1 - TP), 0, 1)
    dn = PT + (1 - PT) * np.cos(np.pi / 2 * s) ** 1.2
    return np.where(t < TP, up, dn)


# ---------------------------------------------------------------- brows: measure both, one shared profile
brows = {}
for side, sg in (("brow_img_left", -1), ("brow_img_right", 1)):
    c = V[F].mean(1); a, b, _ = abh(c); A_ = job.areas(V, F)
    sel = (KIND == 2) & (L == BK) & (sg * a > 0)
    ca, cb = float((a[sel] * A_[sel]).sum() / A_[sel].sum()), float((b[sel] * A_[sel]).sum() / A_[sel].sum())
    g, ok, old, block, steep = setup(2, (ca, cb), BHALF, sel_side=sg)   # BHALF 9.5 (v5) changed nothing: the tail is inside half 8
    M = ndi.binary_fill_holes(ndi.binary_closing(old, structure=disk(0.5 * PPM), iterations=2))
    M = np.isin(*(lambda lb: (lb, [np.argmax(np.bincount(lb[lb > 0]))]))(ndi.label(M)[0]))   # largest piece
    ii, jj = np.nonzero(M)
    cols = np.unique(jj)
    top = np.array([ii[jj == j].min() for j in cols]); bot = np.array([ii[jj == j].max() for j in cols])
    mid = 0.5 * (top + bot)
    # column index -> head a: inner end = the end nearer a = 0
    a_cols = np.array([np.nanmedian(g["a"][:, j][M[:, j]]) for j in cols])
    inner_first = abs(a_cols[0]) < abs(a_cols[-1])
    if not inner_first:
        cols, top, bot, mid, a_cols = cols[::-1], top[::-1], bot[::-1], mid[::-1], a_cols[::-1]
    t = np.linspace(0, 1, len(cols))
    okp = np.isfinite(g["a"]) & ok
    I_, J_ = np.nonzero(okp); sub = slice(None, None, 97)
    ka = np.polyfit(J_[sub], g["a"][okp][sub], 1); kb = np.polyfit(I_[sub], g["b"][okp][sub], 1)   # px -> mm (linear)
    brows[side] = dict(sg=sg, g=g, ok=ok, old=old, block=block, steep=steep, M=M, cols=cols, t=t, mid=mid, ka=ka, kb=kb,
                       ii=ii, jj=jj, ab=(ca, cb))
    info[side] = {"centre_ab": [round(ca, 3), round(cb, 3)], "length_mm": round(float(abs(cols[-1] - cols[0])) / PPM, 2),
                  "r1d_width_mm_median": round(float(np.median((bot - top + 1)) / PPM), 3),
                  "r1d_width_mm_max": round(float((bot - top + 1).max() / PPM), 3)}

# ONE mid-line shape for both brows (mirror about the face mid a_mid = mean of the two brow centres):
# b = c0 + c1 u + c2 u^2 + d * side, u = |a - a_mid|, robust, inner EXCL of each brow left out (the claw)
a_mid = 0.5 * (brows["brow_img_left"]["ab"][0] + brows["brow_img_right"]["ab"][0])
U_, B_, S_, Wf = [], [], [], []
for side, d in brows.items():
    aa = np.polyval(d["ka"], d["cols"]); bb = np.polyval(d["kb"], d["mid"])
    f_ = d["t"] > EXCL
    U_.append(np.abs(aa - a_mid)[f_]); B_.append(bb[f_]); S_.append(np.full(f_.sum(), float(d["sg"])))
U_, B_, S_ = map(np.concatenate, (U_, B_, S_))
DEG = int(os.environ.get("DEG", "3"))
X = np.c_[[U_ ** k for k in range(DEG + 1)]].T
X = np.c_[X, S_]
w_ = np.ones(len(U_))
for _ in range(4):
    cf, *_ = np.linalg.lstsq(X * w_[:, None], B_ * w_, rcond=None)
    res = np.abs(X @ cf - B_); w_ = 1.0 / np.maximum(res / 0.15, 1.0)
info["brow_midline"] = {"a_mid": round(float(a_mid), 3), "coef_c0..cDEG_side": [round(float(x), 4) for x in cf],
                        "rms_mm": round(float(np.sqrt(np.mean((X @ cf - B_) ** 2))), 3)}
print("brow midline", json.dumps(info["brow_midline"]), flush=True)
from scipy.spatial import cKDTree
for side, d in brows.items():
    cols = d["cols"]; x0, x1 = cols[0], cols[-1]
    x1e = x1 + np.sign(x1 - x0) * EXT * PPM          # tail extended along the fitted line (r1d tail strands at the temple)
    d["r1f_a_range"] = [float(np.polyval(d["ka"], x0)), float(np.polyval(d["ka"], x1e))]
    eye = h["eye_l"] if d["sg"] < 0 else h["eye_r"]
    ai, ao = eye["inner_uv"][0], eye["outer_uv"][0]; dr = np.sign(ao - ai)
    # art: the brow inner ends are GAPF x the eye inner-corner gap apart (0.60 / 0.78 EW), brow length LEN_EW (1.17 EW)
    hg = 0.5 * abs(h["eye_r"]["inner_uv"][0] - h["eye_l"]["inner_uv"][0])
    a_in = a_mid + dr * GAPF * hg; a_out = a_in + dr * LEN_EW * EW
    x0, x1e = (a_in - d["ka"][1]) / d["ka"][0], (a_out - d["ka"][1]) / d["ka"][0]
    d["g_a_range"] = [float(a_in), float(a_out)]
    xs = np.linspace(x0, x1e, 400); aa = np.polyval(d["ka"], xs); u = np.abs(aa - a_mid)
    bb = sum(cf[k] * u ** k for k in range(DEG + 1)) + cf[-1] * d["sg"]
    ys = (bb - d["kb"][1]) / d["kb"][0]
    P = np.c_[xs, ys]
    tr = cKDTree(P); dist, idx = tr.query(np.c_[d["jj"], d["ii"]])
    tt = idx / (len(xs) - 1)
    nb = 60; need = np.zeros(nb)
    for k_ in range(nb):
        m_ = (tt >= k_ / nb) & (tt < (k_ + 1) / nb + (k_ == nb - 1))
        need[k_] = np.percentile(dist[m_], NP) if m_.sum() > 5 else 0.0
    d.update(P=P, need=need / PPM)

nb = 60; tc = (np.arange(nb) + 0.5) / nb
rng = (tc >= TR0) & (tc <= TR1)
ratio = np.concatenate([(brows[s]["need"] / p_of_t(tc))[rng] for s in brows])
for s_ in brows:
    print(s_, "need(t) mm", np.round(brows[s_]["need"][::3], 2).tolist(), flush=True)
R_r1f = float(np.quantile(ratio, Q)); R = R_MM
info["brow_r1f_R_mm"] = round(R_r1f, 3)
for s_ in brows: info[s_]["r1f_a_range"] = [round(x, 2) for x in brows[s_]["r1f_a_range"]]; info[s_]["g_a_range"] = [round(x, 2) for x in brows[s_]["g_a_range"]]
info["brow_profile"] = {"R_mm": round(R, 3), "widest_mm": round(2 * R, 3), "inner_end_width_mm": round(2 * R * P0, 3),
                        "tail_tip_width_mm": round(2 * R * PT, 3), "peak_t": TP}
print("brow profile", json.dumps(info["brow_profile"]), flush=True)
if DRY:
    sys.exit(0)

for side, d in brows.items():
    g, M, P = d["g"], d["M"], d["P"]
    t = np.linspace(0, 1, len(P))
    r_px = R * PPM * p_of_t(t)
    # shift the line so the round inner cap ends where the r1d inner end was, and the tail tip where the tail was
    seg = np.hypot(*np.diff(P, axis=0).T); s_ = np.r_[0, np.cumsum(seg)]; Ltot = s_[-1]
    s_new = np.interp(t, [0, 1], [r_px[0] * CAP, Ltot - TAILB * r_px[-1]])
    s_new = np.clip(s_new, 0, Ltot)
    Pn = np.c_[np.interp(s_new, s_, P[:, 0]), np.interp(s_new, s_, P[:, 1])]
    Dst = stroke(Pn, r_px, M.shape) / PPM
    B = (Dst < 0) & d["ok"] & ~d["block"]
    B = ndi.binary_opening(B, structure=disk(0.1 * PPM))
    old = d["old"]
    zone = ndi.binary_dilation(B | old, structure=disk(0.6 * PPM)) & ~d["block"] & d["ok"] & (~d["steep"] if STEEPZ else True)
    debug(g, old, B, d["block"], side)
    widths = 2 * R * p_of_t(t)
    st = {"design_projected_mm2": round(float(B.sum()) / PPM ** 2, 2), "r1d_projected_mm2": round(float(old.sum()) / PPM ** 2, 2),
          "r1d_covered_projected_pct": round(100.0 * float((old & B).sum()) / max(old.sum(), 1), 2),
          "design_width_mm_median": round(float(np.median(widths)), 3), "design_width_mm_max": round(float(widths.max()), 3),
          "max_curvature_per_mm": outline_stats(B)}
    st.update(apply(g, B, zone, 2, sel_side=d["sg"]))
    info[side].update(st); print(side, json.dumps(info[side]), flush=True)

# ---------------------------------------------------------------- moustache: closed, mirrored, smoothed SDF
SC = job.s0()["scale"]
mi = json.load(open(job.JOBD / "intake/measure.json"))["heads"]["person1"]
mL = np.array(mi["mouth"]["left_uv"]) * SC; mR = np.array(mi["mouth"]["right_uv"]) * SC
mc = 0.5 * (mL + mR)
c = V[F].mean(1); a, b, _ = abh(c); A_ = job.areas(V, F)
sel = (KIND == 3) & (L == BK)
acm = float((a[sel] * A_[sel]).sum() / A_[sel].sum())
bcm = float((b[sel] * A_[sel]).sum() / A_[sel].sum()) - 1.0
info["moustache"] = {"mouth_centre_a": round(float(mc[0]), 3), "moustache_centroid_a": round(acm, 3)}
axis_a = float(os.environ.get("AXIS_A", str(acm)))
g, ok, old, block, steep = setup(3, (axis_a, bcm), 13.0)
M = ndi.binary_fill_holes(ndi.binary_closing(old, structure=disk(0.5 * PPM), iterations=2))
# designed stroke: lower edge = parabola through the r1f lower edge at the centre and the two sculpt mouth corners,
# thickness HM_C (centre) -> HM_MAX (at HM_TP of the half width) -> HM_END (tip), mirrored about the mouth centre
okp = np.isfinite(g["a"]) & ok
I_, J_ = np.nonzero(okp); sub = slice(None, None, 97)
ka = np.polyfit(J_[sub], g["a"][okp][sub], 1); kb = np.polyfit(I_[sub], g["b"][okp][sub], 1)
Ia, Ja = np.nonzero(M); am = np.polyval(ka, Ja); bm = np.polyval(kb, Ia)
half = 0.5 * abs(mR[0] - mL[0]) + M_EXT; ac = float(mc[0])
cen = np.abs(am - ac) < 0.2 * half
b_low_c = float(np.percentile(bm[cen], 3))          # lowest black at the centre = upper lip edge
info["moustache"].update({"r1f_a_range": [round(float(am.min()), 2), round(float(am.max()), 2)],
                          "r1f_b_range": [round(float(bm.min()), 2), round(float(bm.max()), 2)],
                          "r1f_height_centre_mm": round(float(np.ptp(bm[cen])), 2),
                          "r1f_drop_below_corner_mm": round(float(0.5 * (mL[1] + mR[1]) - bm.min()), 2),
                          "mouth_corners_ab": [[round(float(x), 2) for x in mL], [round(float(x), 2) for x in mR]],
                          "lip_edge_b_centre": round(b_low_c, 2)})
Xp = np.array([[1, -half, half ** 2], [1, 0, 0], [1, half, half ** 2]])
uL, uR = mL[0] - ac, mR[0] - ac
Xp = np.array([[1, uL, uL ** 2], [1, 0, 0], [1, uR, uR ** 2]])
cpar = np.linalg.solve(Xp, [mL[1], b_low_c, mR[1]])
EXL = float(os.environ.get('M_EXT_L', '0')); EXR = float(os.environ.get('M_EXT_R', '0'))   # r1i: per-side end extension (img-left = -a)
hL, hR = half + EXL, half + EXR
us = np.linspace(-hL, hR, 500); sN = np.where(us < 0, -us / hL, us / hR)
up_ = HM_C + (HM_MAX - HM_C) * np.sin(np.pi / 2 * np.clip(sN / HM_TP, 0, 1))
dn_ = HM_END + (HM_MAX - HM_END) * np.cos(np.pi / 2 * np.clip((sN - HM_TP) / (1 - HM_TP), 0, 1)) ** 1.2
th = np.where(sN < HM_TP, up_, dn_)
bl = cpar[0] + cpar[1] * us + cpar[2] * us ** 2 + GAP
xs_ = (ac + us - ka[1]) / ka[0]; ys_ = (bl + th / 2 - kb[1]) / kb[0]
Dm = stroke(np.c_[xs_, ys_], th / 2 * PPM, M.shape) / PPM
Dm = 0.5 * (Dm + Dm[:, ::-1]) if os.environ.get("MIRM", "0") == "1" else Dm
if os.environ.get("MCLAY", "0") == "1":
    # r1i: keep the CLAY moustache outline (its drooping ends, owner: "Match moustache") but thin it from the top:
    # keep the r1f pixels within th(u) of the LOWER boundary of the clay moustache (rows grow downward in the grid)
    low = M & ~np.vstack([M[1:], np.zeros((1, M.shape[1]), bool)])
    dlow = ndi.distance_transform_edt(~low) / PPM
    Jc = np.arange(M.shape[1]); uc = np.polyval(ka, Jc) - ac; sc = np.clip(np.abs(uc) / half, 0, 1)
    upc = HM_C + (HM_MAX - HM_C) * np.sin(np.pi / 2 * np.clip(sc / HM_TP, 0, 1))
    dnc = HM_END + (HM_MAX - HM_END) * np.cos(np.pi / 2 * np.clip((sc - HM_TP) / (1 - HM_TP), 0, 1)) ** 1.2
    thc = np.where(sc < HM_TP, upc, dnc)
    keepm = M & (dlow < thc[None, :])
    keepm = 0.5 * (keepm.astype(float) + keepm[:, ::-1].astype(float)) if os.environ.get("MIRM", "0") == "1" else keepm.astype(float)
    Dm = 0.5 - ndi.gaussian_filter(keepm, float(os.environ.get("MSIG", "0.25")) * PPM)
Sg = ndi.gaussian_filter(Dm, 0.05 * PPM)
B = (Sg < 0) & ok & ~block
B = ndi.binary_opening(B, structure=disk(0.1 * PPM))
B_all = B.copy(); B &= ndi.binary_dilation(M, structure=disk(0.05 * PPM))   # stay ON the sculpted moustache (no paint onto the lip)
info["moustache"]["design_clipped_to_r1f_projected_mm2"] = round(float((B_all & ~B).sum()) / PPM ** 2, 3)
info["moustache"].update({"design_half_width_mm": round(float(half), 2), "ends_ext_LR": [EXL, EXR], "design_thick_mm_centre_max_end": [round(HM_C, 2), round(HM_MAX, 2), round(HM_END, 2)],
                          "lower_edge_parabola": [round(float(x), 4) for x in cpar]})
zone = ndi.binary_dilation(B | old, structure=disk(0.6 * PPM)) & ~block & ok & (~steep if STEEPZ else True)
debug(g, old, B, block, "moustache")
info["moustache"].update({"axis_a": round(axis_a, 3), "grid_a_flip_check": round(float(np.nanmean(g["a"][:, 0]) + np.nanmean(g["a"][:, -1]) - 2 * axis_a), 3),
                          "design_projected_mm2": round(float(B.sum()) / PPM ** 2, 2), "r1d_projected_mm2": round(float(old.sum()) / PPM ** 2, 2),
                          "r1d_covered_projected_pct": round(100.0 * float((old & B).sum()) / max(old.sum(), 1), 2),
                          "max_curvature_per_mm": outline_stats(B)})
info["moustache"].update(apply(g, B, zone, 3))
print("moustache", json.dumps(info["moustache"]), flush=True)

# ---------------------------------------------------------------- final
fa, fb, _ = meshops.face_adjacency(F, len(V))
nbod, _ = connected_components(coo_matrix((np.ones(len(fa)), (fa, fb)), shape=(len(F), len(F))), directed=False)
A = job.areas(V, F)
Lr, Kr = L0[ORIG], K0[ORIG]
chg = L != Lr
cov = {}
for k, nm in ((2, "brows"), (3, "moustache")):
    was = (Lr == BK) & (Kr == k)
    cov[nm] = {"r1f_black_mm2": round(float(A[was].sum()), 3),
               "r1f_black_still_black_pct": round(100.0 * float(A[was & (L == BK)].sum() / A[was].sum()), 2),
               "skin_to_black_mm2": round(float(A[(Lr == SK) & (L == BK) & (KIND == k)].sum()), 3),
               "black_to_skin_mm2": round(float(A[was & (L == SK)].sum()), 3)}
info["coverage_3d"] = cov
info["final"] = {"mesh": mesh_ok(), "bodies": int(nbod), "changed_mm2_total": round(float(A[chg].sum()), 3),
                 "changed_mm2_other_labels": round(float(A[chg & ~(np.isin(L, [SK, BK]) & np.isin(Lr, [SK, BK]))].sum()), 4),
                 "label_pct": {job.NAMES[i]: round(float(A[L == i].sum() / A.sum() * 100), 2) for i in range(4)},
                 "seconds": round(time.time() - t00, 1)}
np.savez(HE / OUTN, v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), parent=PAR.astype(np.int32),
         protect=PROT, kind=KIND.astype(np.uint8), orig=O1C.astype(np.int32), orig_r1d=OD.astype(np.int32),
         orig_r1e=OE.astype(np.int32), orig_r1f=ORIG.astype(np.int32))
json.dump(info, open(W / OUTN.replace("final_r1g", "g1").replace(".npz", ".json"), "w"), indent=1, default=float)
print("coverage", json.dumps(cov)); print("final", json.dumps(info["final"]), flush=True)
