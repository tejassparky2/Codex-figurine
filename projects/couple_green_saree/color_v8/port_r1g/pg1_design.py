"""r1g G1 (copy of r1f f1_design.py): bride eyes + brows like the owner reference render (owner 2026-12-08 "Please make
eyes like this"; approved/eye_ref/ref_bride_eyes.png, local only).  r1g changes: rounder almond (SH_IN/SH_OUT narrow the
designed opening inside the sculpted corners, RAISE lifts the designed upper lid onto the lid, P_UP < 0.85 = fuller arch),
iris IRIS_F x designed width, lash = thin constant band along the WHOLE upper lid, heavier on the outer half
(LASH_IN -> LASH_OUT), ending along the lid own downward tangent at the outer corner (EXT_DN, no flick); brows longer
(inner end above the inner eye corner, tail ~0.25 W past the outer corner) with the wrap part of the tail flattened
(TAIL_SLOPE caps the descent past WRAP_A), width WB0 -> WB1.
Original r1f text:
Design in her face frame (color_r1/work/frames.json 'bride'), from the grey sculpt (work/p3, p7, p9 probes):
 EYES (RULES 4.10 + BRIEF): ONE almond shape (mean of the two sculpted openings), mirrored, each placed on its own
   sculpted corners; upper lid profile skewed so its apex sits where the sculpt's is (|a| 3.8, inner third); iris
   centred in the almond (same gaze), touching the lower lid, top hidden by the upper lid; white on both sides; thin
   upper lash band of constant width LASH outside the upper lid, from the inner corner to past the outer corner with a
   short outward LIFT, ends cut square; nothing black on the lower lid.
 BROWS: the sculpted brow pad's TOP crease (relief sigma 0.12 mm > 0.008 mm, traced per column, Gaussian-smoothed
   along a) is the brow's upper edge; the band hangs below it, perpendicular width WB0 at the inner end tapering to WB1
   at the tail (>= 0.42 mm), both ends cut square; each brow on its own pad (the sculpt has her left brow 0.3 mm
   higher, the art 0.24 mm: kept), shape traced, not mirrored.
 Reset first: old eye black/white (zone boxes) and the old brow black components -> skin.  Then conforming cuts along
   the design SDFs (face-on, faces within DEPTH of the front surface) and labels; protect mask = every designed face.
usage: f1_design.py in.npz out.npz [--dry]      (env: IRIS_R, LASH, LIFT, EXT, WB0, WB1 ...)
writes out_design.png (design over the grey sculpt + art overlay), out_prot.npy, out.npz.json"""
import sys, os, json, time, math
import numpy as np
from scipy import ndimage as ndi
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "color_r1e"))
import r1e, hmap, rv, ffcam  # noqa
sys.path.insert(0, str(r1e.r1d.ROOT / "scripts"))
from face_trace import cut_split  # noqa
SK, BK, WH = 0, 1, 2
PPM, HALF, AB = 80, 7.6, (0.0, 0.9)
E = lambda k, d: float(os.environ.get(k, d))  # noqa
LASH, LASH_T0 = E("LASH", 0.42), E("LASH_T0", 0.03)
LASH_IN, LASH_OUT, EXT_DN = E("LASH_IN", 0.40), E("LASH_OUT", 0.46), E("EXT_DN", 0.10)
SH_IN, SH_OUT, RAISE = E("SH_IN", 0.06), E("SH_OUT", 0.04), E("RAISE", 0.0)
P_UP, P_LO, IRIS_F = E("P_UP", 0.60), E("P_LO", 0.85), E("IRIS_F", 0.45)
WRAP_A, TAIL_SLOPE, PK = E("WRAP_A", 5.3), E("TAIL_SLOPE", 0.45), E("PK", 0.58)    # |a| where the temple wrap starts; max descent (mm/mm) past it
LIFT, EXT = E("LIFT", 25.0), E("EXT", 0.38)        # outer-corner flick: degrees above horizontal, length mm
T_END = E("T_END", 0.975)                           # lash follows the lid to here, then the flick
IRIS_R = E("IRIS_R", 0.74)
HMIN = E("HMIN", 0.22)                               # min almond height for white at the tips                           # mm
Q_UP, Q_LO = E("Q_UP", 0.80), E("Q_LO", 1.05)        # profile skews (t^q; < 1 = apex toward the inner corner)
WB0, WB1 = E("WB0", 0.45), E("WB1", 0.42)            # brow width inner end / tail
BROW_SIG = E("BROW_SIG", 0.30)                       # smoothing of the traced pad top crease along a (mm)
DROP, S_PK = E("DROP", 0.18), E("S_PK", 0.55)
TFLAT = E("TFLAT", 1.0)
FIT_DEG = int(E("FIT_DEG", 3))                       # r1f-2: crease fit order (0 = follow the traced crease)
OFFS, OFF_S0, OFF_S1 = E("OFFS", 0.12), E("OFF_S0", 0.45), E("OFF_S1", 0.65)        # brow top lowered by DROP at the inner end, 0 from S_PK on
DEPTH, BLUR = E("DEPTH", 0.40), 0.03
GRAZE = E("GRAZE", 0.35)
DEEP = E("DEEP", 1.0)
# sculpted openings (face frame, mm), measured on the grey sculpt (work/p3.png relief, work/p7.py upper-margin trace)
# PORT (color_v8, 2026-12-14): openings measured on the v8 clay (white of the s4_eyes sphere opening, v8 bride frame):
#   l inner (-2.483,-0.182) outer (-5.479,-0.378) lo -0.727;  r inner (2.823,-0.200) outer (5.290,-0.063) lo -0.599
#   W 2.996 / 2.467.  up = chord mid + Hu with Hu = 0.375 x (0.90 x mean W) - mean Hl (RAISE=0): h/W 0.375 as r1g.
_WM = 0.5 * (2.996 + 2.467); _HL = 0.5 * (0.447 + 0.4675); _HU = E("PORT_HW", 0.375) * 0.90 * _WM - _HL
EYES = {"l": dict(inner=(-2.483, -0.182), outer=(-5.479, -0.378), up=-0.280 + _HU, lo=-0.727),
        "r": dict(inner=(2.823, -0.200), outer=(5.290, -0.063), up=-0.1315 + _HU, lo=-0.599)}
# PORT q-round (coordinator 14:25 "EYES TOO SMALL ... paint the eye to FILL that opening like r1j"): openings re-measured
# on the CLAY crease map (port_r1g/q_measure.py: the inner crease ring = upper / lower lid margins on the eyeball, corners
# = ring tips, interior extent + 0.2 mm), env PORT_EYES = json {"l": [ai, bi, ao, bo, lo], "r": [...]}; upper lid from
# h/W PORT_HW x designed width (1 - SH_IN - SH_OUT) so the iris (IRIS_F W) stays ~17 % under it.
if os.environ.get("PORT_EYES"):
    _pe = json.loads(os.environ["PORT_EYES"])
    _W = [abs(v[2] - v[0]) for v in _pe.values()]; _WM = float(np.mean(_W))
    _HL = float(np.mean([0.5 * (v[1] + v[3]) - v[4] for v in _pe.values()]))
    _HU = E("PORT_HW", 0.375) * (1 - SH_IN - SH_OUT) * _WM - _HL
    EYES = {k: dict(inner=(v[0], v[1]), outer=(v[2], v[3]), up=0.5 * (v[1] + v[3]) + _HU, lo=v[4]) for k, v in _pe.items()}
BROW_A = {"l": (E("IN_L", -2.25), E("TAIL_L", -7.0)), "r": (E("IN_R", 2.15), E("TAIL_R", 6.65))}
if E("PORT_BROWS", 0) == 0:
    BROW_A = {}                                       # PORT: brows = r1j chain (port_r1j)   # r1g: inner end above the sculpted inner corner, tail outer corner + 0.25 W   # inner / tail end along a; r1f-2 (coordinator): tails end where the temple wrap starts (surface > ~45-50 deg, work/p12_wrap.py); was -6.25 / 6.12 (hooked at y+-35)
ART = os.path.join(H, "..", "..", "approved", "eye_ref", "ref_bride_eyes.png")   # owner reference (local only)
ART_EYES = ((255.0, 294.0), (840.0, 266.0))        # ref px: iris centres viewer-left, right        # art px: eye centres (corner mids, iris row) viewer-left, right


def sdf(m):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM


def prof(t, q, p=0.85):
    tt = np.clip(t, 0, 1) ** q
    return np.clip(4 * tt * (1 - tt), 0, 1) ** p


def band_below(curve, pts, w_of_k, side_sign, cut_ends=True):
    """mask of points within w(k) of the polyline on the side 'side_sign' of its left normal; square ends."""
    d, k = cKDTree(curve).query(pts)
    tan = np.gradient(curve, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
    nrm = np.c_[-tan[:, 1], tan[:, 0]] * side_sign
    rel = pts - curve[k]
    along = (rel * tan[k]).sum(1); across = (rel * nrm[k]).sum(1)
    m = (across >= -0.005) & (d <= w_of_k[k])
    if cut_ends:
        m &= ~(((k == 0) & (along < 0)) | ((k == len(curve) - 1) & (along > 0)))
    return m


def main():
    t0 = time.time(); info = {"params": dict(TFLAT=TFLAT, FIT_DEG=FIT_DEG, TAIL=BROW_A, DROP=DROP, S_PK=S_PK, OFFS=OFFS, OFF_S0=OFF_S0, OFF_S1=OFF_S1, LASH=LASH, LASH_T0=LASH_T0, LASH_IN=LASH_IN, LASH_OUT=LASH_OUT, EXT_DN=EXT_DN, SH_IN=SH_IN, SH_OUT=SH_OUT, RAISE=RAISE, P_UP=P_UP, P_LO=P_LO, IRIS_F=IRIS_F, WRAP_A=WRAP_A, TAIL_SLOPE=TAIL_SLOPE, PK=PK, Q_UP=Q_UP,
                                             Q_LO=Q_LO, WB0=WB0, WB1=WB1, BROW_SIG=BROW_SIG, DEPTH=DEPTH)}
    dry = "--dry" in sys.argv
    z = r1e.load(sys.argv[1], "bride"); V = z["V"]; F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
    cap = z["cap"].astype(bool); src = z["src"].astype(np.int64)
    o, eu, ev, en, _ = r1e.frame("bride")

    def abh(P):
        q = P - o
        return q @ eu, q @ ev, q @ en

    g = hmap.grid(V, F, ~cap, o, eu, ev, en, ab=AB, half=HALF, ppm=PPM)
    Wp = g["W"]; jj, ii = np.meshgrid(np.arange(Wp), np.arange(Wp)); ok = g["fid"] >= 0
    Aa = np.c_[jj[ok], ii[ok], np.ones(ok.sum())]
    ca = np.linalg.lstsq(Aa, g["a"][ok], rcond=None)[0]; cb = np.linalg.lstsq(Aa, g["b"][ok], rcond=None)[0]
    A2 = ca[0] * jj + ca[1] * ii + ca[2]; B2 = cb[0] * jj + cb[1] * ii + cb[2]
    pts = np.c_[A2.ravel(), B2.ravel()]
    hh = np.where(np.isfinite(g["h"]), g["h"], np.nan)

    # ---------------- eyes ----------------
    par = {}
    for s, e in EYES.items():
        (ai, bi), (ao, bo) = e["inner"], e["outer"]
        par[s] = dict(W=abs(ao - ai), Hu=e["up"] - 0.5 * (bi + bo), Hl=0.5 * (bi + bo) - e["lo"])
    Wm = float(np.mean([p["W"] for p in par.values()])); Hu = float(np.mean([p["Hu"] for p in par.values()]))
    Hl = float(np.mean([p["Hl"] for p in par.values()]))
    OH = Hu + Hl
    info["eye_shape"] = {"width_mm": round(Wm, 3), "upper_mm": round(Hu, 3), "lower_mm": round(Hl, 3),
                         "open_h_mm": round(OH, 3), "iris_d_over_width_sculpt": round(IRIS_F * (1 - SH_IN - SH_OUT), 3),
                         "per_eye": {k: {kk: round(v, 3) for kk, v in p.items()} for k, p in par.items()}}
    design = {}
    for s, e in EYES.items():
        (ai, bi), (ao, bo) = e["inner"], e["outer"]
        amid = 0.5 * (ai + ao); sg = np.sign(ao - ai)
        a_in, a_out = amid - sg * Wm / 2 + sg * SH_IN * Wm, amid + sg * Wm / 2 - sg * SH_OUT * Wm
        Wd = abs(a_out - a_in); HuD = Hu + RAISE; IRIS_R = IRIS_F * Wd / 2
        chordf = lambda a_: bi + (bo - bi) * ((a_ - ai) / (ao - ai))  # noqa   (designed corners stay on the sculpt corner chord)
        t = (A2 - a_in) / (a_out - a_in)
        up = chordf(A2) + HuD * prof(t, Q_UP, P_UP); lo = chordf(A2) - Hl * prof(t, Q_LO, P_LO)
        alm = (t > 0) & (t < 1) & (B2 < up) & (B2 > lo)
        tip = alm & ((up - lo) < HMIN)            # white tips thinner than HMIN cannot print: outer -> lash, inner -> skin
        tip_out = tip & (t > 0.5); alm &= ~(tip & (t <= 0.5))
        upf = lambda a_: chordf(a_) + HuD * prof((a_ - a_in) / (a_out - a_in), Q_UP, P_UP)  # noqa
        lof = lambda a_: chordf(a_) - Hl * prof((a_ - a_in) / (a_out - a_in), Q_LO, P_LO)  # noqa
        # iris centred in its own opening on the iris-centre row (equal white both sides = same gaze), touching the lower lid
        ica = float(amid); aq = np.linspace(min(a_in, a_out), max(a_in, a_out), 4001)
        for _ in range(6):
            icb = float(lof(ica) + IRIS_R)
            inside = aq[(upf(aq) > icb) & (lof(aq) < icb)]
            ica = float(0.5 * (inside.min() + inside.max()))
        lo_mid, up_mid = float(lof(ica)), float(upf(ica))
        ic = (ica, float(lo_mid + IRIS_R))
        iris = (np.hypot(A2 - ic[0], B2 - ic[1]) < IRIS_R) & alm
        white = alm & ~iris & ~tip_out
        # r1g lash: the designed upper lid from t0 to the outer corner, then EXT_DN mm along the lid own (downward)
        # tangent over its last 0.25 mm of arc: the line curves DOWN into the outer corner, no outward flick
        tt = np.linspace(LASH_T0, 1.0, 900); ac_ = a_in + tt * (a_out - a_in)
        curve = np.c_[ac_, upf(ac_)]
        arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(curve, axis=0), axis=1))]
        kk = int(np.searchsorted(arc, arc[-1] - 0.25))
        tan_o = curve[-1] - curve[kk]; tan_o /= np.linalg.norm(tan_o)
        if os.environ.get("PORT_EXT_DEG"):          # PORT q-round: r1j outer end runs out along the lid fold, not down
            th = math.radians(float(os.environ["PORT_EXT_DEG"])); tan_o = np.array([sg * math.cos(th), math.sin(th)])
        ext = curve[-1] + np.outer(np.linspace(0, EXT_DN, 40)[1:], tan_o)
        lc = np.r_[curve, ext]
        sm_ = np.clip((tt - 0.35) / 0.30, 0, 1); sm_ = sm_ * sm_ * (3 - 2 * sm_)
        wk = np.r_[LASH_IN + (LASH_OUT - LASH_IN) * sm_, np.full(len(ext), LASH_OUT)]
        side = 1 if sg > 0 else -1     # left normal of a curve running inner->outer: up when it runs to +a
        lash = band_below(lc, pts, wk, side).reshape(A2.shape) & ~alm
        info.setdefault("lash_end_tangent_deg", {})[s] = round(math.degrees(math.atan2(tan_o[1], abs(tan_o[0]))), 1)
        lash |= tip_out
        zone = (np.abs(A2 - amid) < Wm / 2 + 1.0) & (B2 > ic[1] - IRIS_R - 1.0) & (B2 < up_mid + 1.1)
        rzone = (np.abs(A2 - amid) < Wm / 2 + E("PORT_RSIDE", 1.3)) & (B2 > ic[1] - IRIS_R - 1.0) & (B2 < up_mid + E("PORT_RTOP", 1.6))
        design[s] = dict(alm=alm, iris=iris, white=white, lash=lash, ic=ic, zone=zone, rzone=rzone)
        r_ = int(np.argmin(np.abs(B2[:, int(np.argmin(np.abs(A2[0] - ic[0])))] - ic[1])))
        wr = white[r_]; rowA = A2[r_]
        info.setdefault("eyes", {})[s] = {
            "iris_centre_ab": [round(ic[0], 3), round(ic[1], 3)], "iris_r_mm": round(IRIS_R, 3), "designed_width_mm": round(Wd, 3),
            "iris_d_over_designed_width": round(2 * IRIS_R / Wd, 3), "open_h_over_W": round(float(up_mid - lo_mid) / Wd, 3), "almond_a": [round(min(a_in, a_out), 3), round(max(a_in, a_out), 3)],
            "opening_at_iris_mm": round(float(up_mid - lo_mid), 3),
            "iris_hidden_frac": round(float(max(0.0, ic[1] + IRIS_R - up_mid) / (2 * IRIS_R)), 3),
            "white_mm2": round(float(white.sum()) / PPM ** 2, 3), "iris_mm2": round(float(iris.sum()) / PPM ** 2, 3),
            "lash_mm2": round(float(lash.sum()) / PPM ** 2, 3),
            "white_each_side_mm": [round(float(wr[rowA < ic[0]].sum()) / PPM, 3), round(float(wr[rowA > ic[0]].sum()) / PPM, 3)]}

    # ---------------- brows: traced pad top crease ----------------
    brows = {}
    hfill = np.where(np.isfinite(hh), hh, np.nanmin(hh))
    rel = hfill - ndi.gaussian_filter(hfill, 0.12 * PPM)
    for s, (a_i, a_t) in BROW_A.items():
        sg = np.sign(a_t)
        m = (rel > 0.008) & ok & (B2 > 0.9) & (B2 < 3.4) & (sg * A2 > 1.4) & (sg * A2 < 7.6)
        m = ndi.binary_opening(m, iterations=2)
        lb, n = ndi.label(m); sz = ndi.sum(m, lb, range(1, n + 1)); pad = ndi.binary_fill_holes(lb == 1 + np.argmax(sz))
        cols_a, cols_t = [], []
        for j in range(Wp):
            c_ = pad[:, j]
            if c_.sum() < 3:
                continue
            a_ = float(np.median(A2[c_, j]))
            if min(abs(a_i), abs(a_t)) - 0.3 <= abs(a_) <= max(abs(a_i), abs(a_t)) + 0.3:
                cols_a.append(a_); cols_t.append(float(B2[c_, j].max()))
        cols_a = np.array(cols_a); cols_t = np.array(cols_t); o_ = np.argsort(cols_a); cols_a, cols_t = cols_a[o_], cols_t[o_]
        top_s = gaussian_filter1d(cols_t, BROW_SIG * PPM, mode="nearest")
        aa = np.linspace(a_i, a_t, 900)
        sfrac = np.linspace(0, 1, len(aa))
        drop = DROP * np.clip(1 - sfrac / S_PK, 0, 1) ** 2      # inner part sits lower on the pad (art: inner end lower)
        sm = np.clip((sfrac - OFF_S0) / (OFF_S1 - OFF_S0), 0, 1); sm = sm * sm * (3 - 2 * sm)
        drop = drop + OFFS * sm      # outer part: top edge OFFS below the crease, off the serrated (sawtooth) pad wall
        top_a = np.interp(aa, cols_a, top_s)
        if FIT_DEG > 0:   # r1f-2: one smooth arch (low-order fit of the traced crease) instead of following its end hooks
            cfit = np.polyfit(aa, top_a, FIT_DEG); top_a = np.polyval(cfit, aa)
        # r1g: move the arch peak to PK of the length (reference ~0.6; the pad top is a plateau there, so the warp moves
        # the curve only a little): piecewise-linear re-parametrisation of the fitted top curve
        if PK > 0:
            kp = int(np.argmax(top_a)); s_old = float(sfrac[kp])
            s_src = np.where(sfrac <= PK, sfrac * s_old / PK, s_old + (sfrac - PK) * (1 - s_old) / (1 - PK))
            top_a = np.interp(s_src, sfrac, top_a)
        # r1g: past WRAP_A (temple wrap) the tail may descend at most TAIL_SLOPE mm per mm of a (flattened, no hook)
        top_raw = top_a.copy()
        wr_ = np.abs(aa) > WRAP_A
        if wr_.any():
            k0 = int(np.argmax(wr_)); top_a = top_a.copy()
            for k in range(k0 + 1, len(aa)):
                da = abs(aa[k] - aa[k - 1])
                top_a[k] = max(top_a[k], top_a[k - 1] - (E("TAIL_SLOPE_R", TAIL_SLOPE) if sg > 0 else TAIL_SLOPE) * da)   # per side: her right pad tail is serrated past a 5.6
        if TFLAT < 1.0:   # r1f-2: outer tail dips only TFLAT x the crease's dip past the peak (coordinator: gentle tail)
            kp = int(np.argmax(top_a)); top_a = top_a.copy(); top_a[kp:] = top_a[kp] - TFLAT * (top_a[kp] - top_a[kp:])
        curve = np.c_[aa, top_a - drop]
        w = WB0 + (WB1 - WB0) * sfrac
        side = -1 if sg > 0 else 1     # band BELOW the top crease
        band = band_below(curve, pts, w, side).reshape(A2.shape)
        zone = (sg * A2 > 1.3) & (sg * A2 < 7.6) & (B2 > 0.3) & (B2 < 3.6)
        brows[s] = dict(band=band, pad=pad, curve=curve, zone=zone)
        info.setdefault("brow_crease", {})[s] = {"a": np.round(cols_a[::4], 3).tolist(), "top": np.round(cols_t[::4], 3).tolist(),
                                                 "fit_raw_drop_at_tail": round(float(top_raw.max() - top_raw[-1]), 3)}
        # measured width perpendicular to the curve (sampled)
        info.setdefault("brows", {})[s] = {
            "a_range": [round(min(a_i, a_t), 3), round(max(a_i, a_t), 3)],
            "peak_top_b": round(float(curve[:, 1].max()), 3), "peak_at_a": round(float(curve[np.argmax(curve[:, 1]), 0]), 3),
            "peak_frac_from_inner": round(float(abs(curve[np.argmax(curve[:, 1]), 0] - a_i) / abs(a_t - a_i)), 3),
            "inner_top_b": round(float(curve[0, 1]), 3), "tail_top_b": round(float(curve[-1, 1]), 3),
            "band_mm2": round(float(band.sum()) / PPM ** 2, 3), "width_inner_tail_mm": [WB0, WB1],
            "band_on_pad_frac": round(float((band & pad).sum()) / max(1, band.sum()), 3)}
    # brow-to-eye gap (in eye widths): brow centre above the upper lid at the eye centre column, both eyes
    for s in ("l", "r"):
        if s not in brows:
            continue
        ic = design[s]["ic"]; j = int(np.argmin(np.abs(A2[0] - ic[0])))
        bcol = brows[s]["band"][:, j]; lcol = design[s]["lash"][:, j] | design[s]["alm"][:, j]
        if bcol.any() and lcol.any():
            bc = float(B2[bcol, j].mean()); lt = float(B2[design[s]["alm"][:, j], j].max())
            info["brows"][s]["gap_browcentre_to_upperlid_over_W"] = round((bc - lt) / Wm, 3)
            info["brows"][s]["browcentre_minus_eyecentre_over_W"] = round((bc - ic[1]) / Wm, 3)

    # ---------------- design image: grey sculpt + design outlines | flat design | art warped into the frame ----------
    lkg = rv.Look(V, F[~cap], np.zeros(int((~cap).sum()), np.int16))
    cam = ffcam.cam(o, eu, ev, en, AB, HALF, Wp, fov_deg=1.0)
    grey = np.array(ffcam.shot(lkg, cam, mode="grey", ss=1)).astype(float)
    flat = np.full(A2.shape + (3,), (224, 162, 132), np.uint8)
    blk = np.zeros(A2.shape, bool); wht = np.zeros(A2.shape, bool)
    for s, d_ in design.items():
        wht |= d_["white"]; blk |= d_["iris"] | d_["lash"]
    for s, b_ in brows.items():
        blk |= b_["band"]
    flat[wht] = 245; flat[blk] = 22
    ov = grey.copy()
    for m_, col in ((blk, (220, 0, 0)), (wht, (0, 120, 255))):
        ov[m_ ^ ndi.binary_erosion(m_)] = col
    for s, b_ in brows.items():
        p_ = b_["pad"]; ov[p_ ^ ndi.binary_erosion(p_)] = (0, 170, 0)
    # art warped by the eye centres (similarity)
    art = np.asarray(Image.open(ART).convert("RGB")).astype(float)
    P0 = np.array(ART_EYES); Q0 = np.array([design["l"]["ic"], design["r"]["ic"]])
    # model (a,b) -> art (x,y): x right, y down
    za = complex(*(Q0[1] - Q0[0])); zx = complex(P0[1, 0] - P0[0, 0], -(P0[1, 1] - P0[0, 1]))
    kz = zx / za
    qa = (A2 - Q0[0, 0]) + 1j * (B2 - Q0[0, 1]); px = kz * qa
    X = P0[0, 0] + px.real; Y = P0[0, 1] - px.imag
    artw = np.stack([ndi.map_coordinates(art[..., c], [Y.ravel(), X.ravel()], order=1).reshape(A2.shape) for c in range(3)], -1)
    info["art_mm_per_px"] = round(1 / abs(kz), 4)
    # art + design outline
    aov = artw.copy()
    aov[blk ^ ndi.binary_erosion(blk)] = (0, 255, 0); aov[wht ^ ndi.binary_erosion(wht)] = (0, 120, 255)
    crop = (slice(int(Wp * 0.18), int(Wp * 0.72)), slice(int(Wp * 0.03), int(Wp * 0.97)))
    tiles = [rv.label(Image.fromarray(x[crop].astype(np.uint8)), t) for x, t in
             ((ov, "grey sculpt + design (red black, blue white, green pad)"), (flat, "design (filament colours)"),
              (artw, "owner reference (scaled by the iris centres)"), (aov, "reference + design outline"))]
    rv.grid(tiles, 1).save(sys.argv[2].replace(".npz", "_design.png"))
    json.dump(info, open(sys.argv[2] + ".json", "w"), indent=1)
    if dry:
        print(json.dumps(info, indent=1)); return

    # ---------------- reset: old eye black/white + old brow black -> skin ----------------
    c = V[F].mean(1); ac, bc, hc = abh(c); A0 = r1e.areas(V, F)
    zz_e = np.zeros(len(F), bool); zz_b = np.zeros(len(F), bool)
    for s, d_ in design.items():
        zz_e |= hmap.sample(d_["rzone"].astype(float), g, c, 0.0) > 0.5     # PORT: v8 lash up to 0.95 mm above
    for s, b_ in brows.items():
        zz_b |= hmap.sample(b_["zone"].astype(float), g, c, 0.0) > 0.5
    front = hc > -4.0
    win = (zz_e | zz_b) & front & ~cap & np.isin(L, [BK, WH])
    idx = np.flatnonzero(win); sub = F[idx]
    M = coo_matrix((np.ones(3 * len(idx)), (np.tile(np.arange(len(idx)), 3), np.r_[sub[:, 0], sub[:, 1], sub[:, 2]])),
                   shape=(len(idx), len(V))).tocsr()
    nc_, comp = connected_components(M @ M.T, directed=False)
    # a component that also reaches outside both zones (hair) is not touched
    out_v = np.zeros(len(V), bool)
    allblk = np.flatnonzero(np.isin(L, [BK, WH]) & ~(zz_e | zz_b)
                            & (~cap if os.environ.get("PORT_ALLBLK_NOCAP") else True))   # q4 groom: his lash touches the capped frame
    out_v[F[allblk].ravel()] = True
    touches_out = np.zeros(nc_, bool); np.logical_or.at(touches_out, comp, out_v[sub].any(1))
    carea = np.bincount(comp, A0[idx], nc_)
    reset = np.zeros(len(F), bool); reset[idx[~touches_out[comp]]] = True
    info["reset_to_skin_mm2"] = round(float(A0[reset].sum()), 3)
    info["reset_components"] = [{"mm2": round(float(carea[i]), 3), "kept_touches_outside": bool(touches_out[i])}
                                for i in np.argsort(-carea)[:12]]
    L0 = L.copy(); L[reset] = SK

    # ---------------- conforming cuts + labels ----------------
    fields = []
    for s, d_ in design.items():
        d_["S_E"] = ndi.gaussian_filter(sdf(d_["alm"] | d_["lash"]), BLUR * PPM)
        d_["S_W"] = ndi.gaussian_filter(sdf(d_["white"]), BLUR * PPM)
        fields += [(d_["zone"], d_["S_E"], f"{s}_eye"), (d_["zone"], d_["S_W"], f"{s}_white")]
    for s, b_ in brows.items():
        b_["S_B"] = ndi.gaussian_filter(sdf(b_["band"]), BLUR * PPM)
        fields += [(b_["zone"], b_["S_B"], f"{s}_brow")]
    prot = np.zeros(len(F), bool)
    arrs = [L, cap, src, prot, L0]
    # front surface height: min over 5x5 px so a steep (serrated) lid edge does not hide its own flanks
    hm_img = ndi.minimum_filter(np.where(np.isfinite(g["h"]), g["h"], -99), size=5)
    for zone, fld, nm in fields:
        L_, cap_, src_, prot_, _ = arrs
        aV, bV, hV = abh(V)
        vz = hmap.sample(zone.astype(float), g, V, 0.0) > 0.5
        vbad = np.zeros(len(V), bool); vbad[F[cap_].ravel()] = True
        hm = hmap.sample(hm_img, g, V, -99)
        vm = np.flatnonzero(vz & ~vbad & (hV > hm - DEPTH))
        sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(fld, g, V[vm], 9.0)
        V, F, arrs, ncut = cut_split(V, F, sv, arrs, tmin=0.06)
        info.setdefault("cuts", {})[nm] = int(ncut)
    L, cap, src, prot, L0 = arrs
    L = L.copy(); prot = prot.copy()
    c = V[F].mean(1); ac, bc, hc = abh(c); A1 = r1e.areas(V, F)
    hm = hmap.sample(hm_img, g, c, -99)
    infid = np.zeros(len(F), bool)   # (face ids changed by the cuts: the depth test below is the main rule)
    vis = ~cap & (hc > hm - DEPTH)
    for s, d_ in design.items():
        zf = vis & (hmap.sample(d_["zone"].astype(float), g, c, 0.0) > 0.5) & np.isin(L, [SK, BK, WH])
        sE = hmap.sample(d_["S_E"], g, c, 9.0); sW = hmap.sample(d_["S_W"], g, c, 9.0)
        lab = np.where(sW < 0, WH, BK)
        m = zf & (sE < 0)
        L[m] = lab[m]; prot[m] = True
        prot |= zf & (sE >= 0) & (sE < 0.15)        # the skin rim round each eye design is designed too
        # lash: hidden faces under the lid roll that face UP (the groove seen from above) inside the lash band -> black
        Nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); Nf /= np.maximum(np.linalg.norm(Nf, axis=1, keepdims=True), 1e-12)
        deep = (~cap & ~vis & (hc > hm - DEEP) & (hmap.sample(d_["zone"].astype(float), g, c, 0.0) > 0.5)
                & np.isin(L, [SK, BK, WH]) & (sE < 0) & (sW >= 0) & (Nf @ ev > -0.1))
        L[deep] = BK; prot[deep] = True
        info.setdefault("lash_hidden_up_faces_to_black_mm2", {})[s] = round(float(A1[deep].sum()), 4)
    for s, b_ in brows.items():
        zf = vis & (hmap.sample(b_["zone"].astype(float), g, c, 0.0) > 0.5) & np.isin(L, [SK, BK])
        sB = hmap.sample(b_["S_B"], g, c, 9.0)
        m = zf & (sB < 0)
        L[m] = BK; prot[m] = True
        prot |= zf & (sB >= 0) & (sB < 0.15)
    # grazing faces (|n . en| < GRAZE) in the design zones: 3 rounds of an edge-neighbour mode filter among skin /
    # black / white (2 of 3 neighbours agree) -> no single-face spikes or notches on the serrated lid and brow edges
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
    zall = np.zeros(len(F), bool)
    for d_ in list(design.values()) + list(brows.values()):
        zall |= hmap.sample(d_["zone"].astype(float), g, c, 0.0) > 0.5
    gz = zall & ~cap & (hc > -4.0) & (np.abs(N @ en) < GRAZE) & np.isin(L, [SK, BK, WH])
    e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fi = np.tile(np.arange(len(F)), 3)
    key = np.minimum(e[:, 0], e[:, 1]).astype(np.int64) * len(V) + np.maximum(e[:, 0], e[:, 1])
    o_ = np.argsort(key, kind="stable"); ks = key[o_]; same = ks[1:] == ks[:-1]
    fa, fb = fi[o_][:-1][same], fi[o_][1:][same]
    nb = np.full((len(F), 3), -1, np.int64); cnt = np.zeros(len(F), np.int64)
    # vectorised neighbour table
    pairs = np.r_[np.c_[fa, fb], np.c_[fb, fa]]; pairs = pairs[np.argsort(pairs[:, 0], kind="stable")]
    first = np.searchsorted(pairs[:, 0], np.arange(len(F))); last = np.searchsorted(pairs[:, 0], np.arange(len(F)), side="right")
    for k in range(3):
        sel = (last - first) > k
        nb[sel, k] = pairs[first[sel] + k, 1]
    nfix = 0
    for _ in range(3):
        idx = np.flatnonzero(gz & (nb >= 0).all(1))
        ln = L[nb[idx]]
        maj = np.where((ln[:, 0] == ln[:, 1]) | (ln[:, 0] == ln[:, 2]), ln[:, 0], np.where(ln[:, 1] == ln[:, 2], ln[:, 1], -1))
        ch = (maj >= 0) & (maj != L[idx]) & np.isin(maj, [SK, BK, WH])
        L[idx[ch]] = maj[ch]; nfix += int(ch.sum())
    info["graze_mode_fixed_faces"] = nfix
    prot |= zall & np.isin(L, [BK, WH]) & ~cap & (hc > -4.0)
    chg = L != L0
    info["changed_mm2"] = {f"{x}->{y}": round(float(A1[chg & (L0 == x) & (L == y)].sum()), 3)
                           for x in range(6) for y in range(6) if x != y and (chg & (L0 == x) & (L == y)).any()}
    info["faces"] = len(F); info["seconds"] = round(time.time() - t0, 1)
    z.update({"V": V, "f": F.astype(np.int32), "l": L.astype(np.int16), "cap": cap, "src": src})
    r1e.save(sys.argv[2], z, "bride")
    np.save(sys.argv[2].replace(".npz", "_prot.npy"), prot)
    json.dump(info, open(sys.argv[2] + ".json", "w"), indent=1); print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
