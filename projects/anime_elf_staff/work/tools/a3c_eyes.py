"""A3c (A3C_BRIEF.md): lid rim BAND + spikes black, R inner white strip, matching brows, leftovers.
in: figure_a3b.npz  out: figure_a3c.npz.  Same face frame / hmap (50 px/mm) / opening + dish code as a3b_eyes.py.
IRIS + CATCHLIGHT kept exactly: faces inside the a3b iris circle (S_iris < 0) are never relabelled.
LASH = upper lid band: relief above a gaussian-smoothed copy (h - g(h, LSIG)) > LTHR in the band dball 0..LBAND above
the corner chord, components touching the opening, plus top-hat spike ridges (TH2) touching that band;
close 0.3 / open 0.2 / gauss 0.15.  R eye opening: on the inner (nose) sector a crease at the dish circle is skipped
for the next strong crease (the lid crease).  usage (cwd work/): a3c_eyes.py  [STAGE=dbg|apply]"""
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
STAGE = os.environ.get("STAGE", "dbg")
PPM = 50; HALF = 17.0
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
LSIG, LTHR, LBAND = E("LSIG", "0.9"), E("LTHR", "0.05"), E("LBAND", "3.4")
TH2, THR2 = E("TH2", "0.25"), E("THR2", "0.06")
BSIG, BTHR = 0.8, 0.12


def log(*a):
    print(f"[{time.time() - t00:5.0f}s]", *a, flush=True)


def sdf(m):
    return (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM


def disk(r):
    r = max(int(round(r * PPM)), 1); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return xx ** 2 + yy ** 2 <= r ** 2


def smooth_mask(m, sig):
    return ndi.gaussian_filter(sdf(m), sig * PPM)


z = np.load("figure_a3b.npz")
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
J = json.load(open("a3_color.json")); fr = J["face_frame"]; EJ = json.load(open("a3b_eyes.json"))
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
BH = ndi.grey_closing(Hf, footprint=disk(0.4)) - Hf
BH = np.where(hit, BH, 0.0)
Minv = np.linalg.inv(np.array([[ca_[0], ca_[1]], [cb_[0], cb_[1]]]))


def ab2px(a, b):
    q = Minv @ np.vstack([np.ravel(a) - ca_[2], np.ravel(b) - cb_[2]])
    return q[0], q[1]


def polar(pa, pb, img, r0=0.3, r1=7.5, dr=0.02, nth=720):
    th = np.linspace(0, 2 * np.pi, nth, endpoint=False); rr = np.arange(r0, r1, dr)
    a = pa + np.outer(np.cos(th), rr); b = pb + np.outer(np.sin(th), rr)
    col, row = ab2px(a, b)
    v = ndi.map_coordinates(img, [row, col], order=1, mode="nearest").reshape(len(th), len(rr))
    return th, rr, v


def circ_smooth(x, w):
    from scipy.ndimage import median_filter, gaussian_filter1d
    return gaussian_filter1d(median_filter(x, size=w, mode="wrap"), w / 4, mode="wrap")


OPEN2, RISE = 0.20, 0.15
Ri = EJ["eyes"]["eye_L"]["iris_r"]
eyes = {}
for nm in ("eye_L", "eye_R"):
    ic = np.array(EJ["eyes"][nm]["iris_c_ab"], float); irr = EJ["eyes"][nm]["dish_r_fit"]
    th2, rr2, v2 = polar(ic[0], ic[1], BH, r0=irr - 0.4, r1=irr + 2.6)
    _, _, h2 = polar(ic[0], ic[1], Hf, r0=irr - 0.4, r1=irr + 2.6)
    r2 = np.full(len(th2), np.nan); n_inner = 0
    # nose side: eye_L nose is +a (theta ~ 0), eye_R nose is -a (theta ~ pi)
    nose_th = 0.0 if nm == "eye_L" else np.pi
    for k in range(len(th2)):
        idx = np.flatnonzero(v2[k] > OPEN2)
        if not len(idx):
            continue
        i0 = idx[0]; seg = v2[k, i0:i0 + int(0.3 / 0.02)]; ip = i0 + int(np.argmax(seg)); r2[k] = rr2[ip]
        rise = h2[k, ip:ip + int(0.6 / 0.02)].max() - h2[k, ip]
        lowi = np.flatnonzero(v2[k, ip:] < 0.5 * OPEN2)
        nxt = idx[idx > ip + lowi[0]] if len(lowi) else idx[:0]
        dth = abs((th2[k] - nose_th + np.pi) % (2 * np.pi) - np.pi)
        at_dish = rr2[ip] < irr + 0.35
        if len(nxt) and (rise < RISE or (nm == "eye_R" and at_dish and dth < np.radians(55))):
            j0 = nxt[0]; seg = v2[k, j0:j0 + int(0.3 / 0.02)]; r2[k] = rr2[j0 + int(np.argmax(seg))]
            n_inner += int(rise >= RISE)
    if nm == "eye_R":       # inner (nose) sector: lid crease = strongest BH peak at r in [irr+0.7, irr+2.3] (> 0.05)
        for k in range(len(th2)):
            dth = abs((th2[k] - nose_th + np.pi) % (2 * np.pi) - np.pi)
            if dth > np.radians(62):
                continue
            w_ = (rr2 > irr + 0.7) & (rr2 < irr + 2.3); vv = np.where(w_, v2[k], 0)
            r2[k] = rr2[int(np.argmax(vv))] if vv.max() > 0.05 else np.nan; n_inner += 1
        okr = np.isfinite(r2); thx = np.r_[th2[okr] - 2 * np.pi, th2[okr], th2[okr] + 2 * np.pi]
        r2 = np.interp(th2, thx, np.tile(r2[okr], 3))
    INFO.setdefault("open_inner_rays_moved", {})[nm] = n_inner
    r2 = np.where(np.isfinite(r2), r2, np.nanmedian(r2))
    r_s = circ_smooth(r2, 41)
    ang = np.arctan2(BB - ic[1], AA - ic[0]) % (2 * np.pi); rad = np.hypot(AA - ic[0], BB - ic[1])
    rb = np.interp(ang, np.r_[th2, 2 * np.pi], np.r_[r_s, r_s[0]])
    S = ndi.gaussian_filter(sdf(rad < rb), 0.15 * PPM); ball = S < 0
    cols = np.flatnonzero(ball.any(0)); a_cols = AA[0, cols]
    top = np.array([BB[ball[:, j], j].max() for j in cols]); bot = np.array([BB[ball[:, j], j].min() for j in cols])
    eyes[nm] = dict(S=S, ball=ball, a_cols=a_cols, top=top, bot=bot, ic=ic,
                    S_iris=np.hypot(AA - ic[0], BB - ic[1]) - Ri,
                    S_catch=np.hypot(AA - (ic[0] + 0.42 * Ri), BB - (ic[1] + 0.42 * Ri)) - 0.3 * Ri)
    log(nm, "opening area %.2f w %.2f inner rays moved %d" % (ball.sum() / PPM ** 2, np.ptp(a_cols), n_inner))
# ------------------------------------------------------------------ lid band (relief above a smoothed copy) + spikes
REL = np.where(hit, Hf - ndi.gaussian_filter(Hf, LSIG * PPM), 0.0)
TOP = np.where(hit, Hf - ndi.grey_opening(Hf, footprint=disk(TH2)), 0.0)
for nm, e in eyes.items():
    dball = sdf(e["ball"]); e["dball"] = dball
    j0, j1 = 0, len(e["a_cols"]) - 1
    p0 = (e["a_cols"][j0], 0.5 * (e["top"][j0] + e["bot"][j0])); p1 = (e["a_cols"][j1], 0.5 * (e["top"][j1] + e["bot"][j1]))
    chord = p0[1] + (p1[1] - p0[1]) * (AA - p0[0]) / (p1[0] - p0[0])
    upper = BB > chord - 0.3
    band = (dball > -0.05) & (dball < LBAND) & upper
    rimring = (dball > -0.05) & (dball < 0.35) & upper
    cand = band & (REL > LTHR)
    L_, _ = ndi.label(cand | rimring); kc = np.unique(L_[rimring]); kc = kc[kc > 0]
    lid = np.isin(L_, kc)
    sp = band & (TOP > THR2)
    L2, _ = ndi.label(sp | lid); kc2 = np.unique(L2[lid]); kc2 = kc2[kc2 > 0]
    lash = np.isin(L2, kc2) & band
    lash = ndi.binary_closing(lash, disk(0.3)); lash = ndi.binary_opening(lash, disk(0.2))
    lash = ndi.binary_fill_holes(lash | e["ball"]) & ~e["ball"]
    L_, nl = ndi.label(lash); sz = np.bincount(L_.ravel()); sz[0] = 0
    lash = L_ == int(np.argmax(sz))                                     # one component per eye
    e["lash_raw"] = lash
    e["S_lash"] = np.maximum(smooth_mask(lash | e["ball"], 0.15), -e["S"])
    e["upper"] = upper
    INFO.setdefault("lash_mm2", {})[nm] = round(float((e["S_lash"] < 0).sum() / PPM ** 2), 2)
# R lash = own band  UNION  the L design mirrored onto the R eye (dish centre + corner-chord angle), clipped to the R rim
eL, eR = eyes["eye_L"], eyes["eye_R"]


def chord_ang(e, mirror=False):
    j1 = len(e["a_cols"]) - 1
    p0 = np.array([e["a_cols"][0], 0.5 * (e["top"][0] + e["bot"][0])]); p1 = np.array([e["a_cols"][j1], 0.5 * (e["top"][j1] + e["bot"][j1])])
    d = p1 - p0
    if mirror:
        d = np.array([d[0], -d[1]])
    return np.arctan2(d[1], d[0])


angL_m = chord_ang(eL, mirror=True); angR = chord_ang(eR)            # L chord mirrored (a -> -a) vs R chord
dA = angR - angL_m if os.environ.get("DA") is None else np.radians(float(os.environ["DA"]))
q = np.vstack([AA.ravel() - eR["ic"][0], BB.ravel() - eR["ic"][1]])
Rr = np.array([[np.cos(-dA), -np.sin(-dA)], [np.sin(-dA), np.cos(-dA)]]); q = Rr @ q
qa, qb = -q[0] + eL["ic"][0], q[1] + eL["ic"][1]
col, row = ab2px(qa, qb)
mirLash = ndi.map_coordinates(eL["lash_raw"].astype(float), [row, col], order=1).reshape(AA.shape) > 0.5
rim = (eR["dball"] > -0.05) & (eR["dball"] < LBAND) & (REL > float(os.environ.get("RCLIP", "-0.03"))) & hit     # stop at the outer crease (valley REL < 0)
uni = (eR["lash_raw"] | (mirLash & rim)) & ~eR["ball"]
uni = ndi.binary_closing(uni, disk(0.3)); uni = ndi.binary_opening(uni, disk(0.2))
uni = ndi.binary_fill_holes(uni | eR["ball"]) & ~eR["ball"]
L_, _ = ndi.label(uni); sz = np.bincount(L_.ravel()); sz[0] = 0; uni = L_ == int(np.argmax(sz))
eR["lash_raw"] = uni
eR["S_lash"] = np.maximum(smooth_mask(uni | eR["ball"], 0.15), -eR["S"])
INFO["lash_R_mirror_deg"] = round(float(np.degrees(dA)), 1)
for nm, e in eyes.items():
    m_ = e["S_lash"] < 0; INFO["lash_mm2"][nm] = round(float(m_.sum() / PPM ** 2), 2)
    th_ = m_.sum(0) / PPM; th_ = th_[th_ > 0]                         # vertical thickness per column (mm)
    a_ = AA[0][m_.any(0)]; inner = (a_ > a_.max() - 0.25 * np.ptp(a_)) if nm == "eye_L" else (a_ < a_.min() + 0.25 * np.ptp(a_))
    INFO.setdefault("lash_thick_mm", {})[nm] = dict(median=round(float(np.median(th_)), 2), inner_quarter=round(float(np.median(th_[inner])), 2),
                                                   outer_3q=round(float(np.median(th_[~inner])), 2))
log("lash", INFO["lash_mm2"], INFO["lash_thick_mm"])
# ------------------------------------------------------------------ brows: R pad traced, L pad by own relief + mirrored R design
BP = np.where(hit, Hf - ndi.gaussian_filter(Hf, BSIG * PPM), 0.0)
SEEDS = {"eye_L": (-5.5, 8.0), "eye_R": (7.0, 7.3)}
pads = {}
for nm, e in eyes.items():
    sa, sb = SEEDS[nm]
    box = (np.abs(AA - sa) < 5.5) & (np.abs(BB - sb) < 3.5) & hit & (e["dball"] > 1.5)
    for thr in (BTHR, 0.08, 0.05):
        m = box & (BP > thr) & (BH < 0.06)
        m = ndi.binary_opening(m, disk(0.12)); L_, nl = ndi.label(m)
        px = np.unravel_index(np.argmin(np.hypot(AA - sa, BB - sb) + 99 * ~m), m.shape); m = L_ == L_[px]
        m = ndi.binary_fill_holes(ndi.binary_closing(m, disk(0.35)))
        if nm == "eye_R" or m.sum() / PPM ** 2 > 8:
            break
    pads[nm] = m
    INFO.setdefault("pad_raw_mm2", {})[nm] = round(float(m.sum() / PPM ** 2), 2)


def moments(m):
    a, b = AA[m], BB[m]; ca, cb = a.mean(), b.mean()
    C = np.cov(np.vstack([a - ca, b - cb])); w, U = np.linalg.eigh(C); ax = U[:, 1]
    if ax[0] < 0:
        ax = -ax
    return np.array([ca, cb]), ax, np.sqrt(w)


cR, axR, sR = moments(pads["eye_R"]); cL, axL, sL = moments(pads["eye_L"])
# map L-pad coords -> R-pad coords: mirror a, rotate mirrored R axis onto L axis
axRm = np.array([-axR[0], axR[1]]); axRm = axRm if axRm[0] < 0 else -axRm
axLo = axL if axL[0] < 0 else -axL                                    # both pointing to the temple (-a) for L
angR = np.arctan2(axRm[1], axRm[0]); angL = np.arctan2(axLo[1], axLo[0]); dang = angL - angR
INFO["brow_axes_deg"] = dict(R_mirrored=round(float(np.degrees(angR)), 1), L=round(float(np.degrees(angL)), 1))
def tip(m, ax):                                                       # nose end = 3 % pixels least along the temple axis
    pr = AA[m] * ax[0] + BB[m] * ax[1]; k = pr <= np.quantile(pr, 0.03)
    return np.array([AA[m][k].mean(), BB[m][k].mean()])


tR, tL = cR, cL                                                      # centroid alignment (brief); nose-end tried: L 7.3 vs R 11.0
INFO["brow_align"] = dict(R_nose_tip=np.round(tR, 2).tolist(), L_nose_tip=np.round(tL, 2).tolist())
q = np.vstack([AA.ravel() - tL[0], BB.ravel() - tL[1]])
Rm = np.array([[np.cos(-dang), -np.sin(-dang)], [np.sin(-dang), np.cos(-dang)]]); q = Rm @ q   # undo rotation
qa, qb = -q[0] + tR[0], q[1] + tR[1]                                 # mirror back into R
col, row = ab2px(qa, qb)
mirR = ndi.map_coordinates(pads["eye_R"].astype(float), [row, col], order=1).reshape(AA.shape) > 0.5
WHpx = (LBpx == WH) & ~ndi.binary_dilation(pads["eye_L"] | pads["eye_R"], disk(0.6))
Lw, nw = ndi.label(WHpx); szw = np.bincount(Lw.ravel()); szw[0] = 0
hairpx = np.isin(Lw, np.flatnonzero(szw > 30 * PPM ** 2))
mirR &= ~ndi.binary_dilation(hairpx, disk(0.4))                     # keep a 0.4 mm skin gap to the fringe
padL = pads["eye_L"] | (mirR & hit)
INFO["brow_mirror_iou_vs_Lpad"] = round(float((pads["eye_L"] & mirR).sum() / max((pads["eye_L"] | mirR).sum(), 1)), 3)
brows = {}
for nm, m in (("eye_L", padL), ("eye_R", pads["eye_R"])):
    m = ndi.binary_fill_holes(ndi.binary_closing(m, disk(0.35))); m = ndi.binary_opening(m, disk(0.15))
    brows[nm] = smooth_mask(m, 0.20)
    INFO.setdefault("brow_mm2", {})[nm] = round(float((brows[nm] < 0).sum() / PPM ** 2), 2)
log("brows", INFO["pad_raw_mm2"], INFO["brow_mm2"], "iou", INFO["brow_mirror_iou_vs_Lpad"])
S_ball = np.minimum(eyes["eye_L"]["S"], eyes["eye_R"]["S"])
S_iris = np.minimum(eyes["eye_L"]["S_iris"], eyes["eye_R"]["S_iris"])
S_catch = np.minimum(eyes["eye_L"]["S_catch"], eyes["eye_R"]["S_catch"])
S_lash = np.minimum(eyes["eye_L"]["S_lash"], eyes["eye_R"]["S_lash"])
S_brow = np.minimum(brows["eye_L"], brows["eye_R"])
D_ball = np.minimum(eyes["eye_L"]["dball"], eyes["eye_R"]["dball"])


def norm(x, lo, hi):
    return (np.clip((x - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)


for nmimg, base in (("rel", norm(REL, -0.15, 0.25)), ("top", norm(TOP, 0, 0.3)), ("bp", norm(BP, -0.4, 0.6))):
    g = np.stack([base] * 3, -1)
    for S_, colr in ((S_ball, (0, 255, 0)), (S_lash, (255, 0, 0)), (S_brow, (0, 128, 255)), (S_iris, (255, 255, 0))):
        m_ = S_ < 0; g[m_ ^ ndi.binary_erosion(m_)] = colr
    Image.fromarray(g[::-1] if False else g).save(f"renders/a3c_dbg_{nmimg}.png")
json.dump(INFO, open("a3c_eyes.json", "w"), indent=1)
if STAGE == "dbg":
    log("dbg done"); sys.exit(0)

# ------------------------------------------------------------------ apply: cut along each field, relabel (iris/catch locked)
hm = np.where(np.isfinite(G["h"]), G["h"], -99.0)
S_win = np.minimum(np.minimum(S_ball, D_ball - 4.2), S_brow - 1.2)


def zone_v(Pp, tol=0.35):
    hmv = hmap.sample(hm, G, Pp, -99.0); hP = (Pp - o) @ en
    return (hP > hmv - tol) & (hmap.sample(S_win, G, Pp, 9.0) < 0.0)


def areas(V_, F_):
    return np.linalg.norm(np.cross(V_[F_[:, 1]] - V_[F_[:, 0]], V_[F_[:, 2]] - V_[F_[:, 0]]), axis=1) / 2


# old iris lock (before any cut): a3b iris circle, mean-vertex
S_iris_old = np.minimum(np.hypot(AA - EJ["eyes"]["eye_L"]["iris_c_ab"][0], BB - EJ["eyes"]["eye_L"]["iris_c_ab"][1]),
                        np.hypot(AA - EJ["eyes"]["eye_R"]["iris_c_ab"][0], BB - EJ["eyes"]["eye_R"]["iris_c_ab"][1])) - Ri
pid0 = np.arange(len(F))
fields = dict(S_ball=np.maximum(S_ball, -S_iris_old), S_lash=S_lash, S_brow=S_brow)
for key, img in fields.items():
    vm = zone_v(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(img, G, V[vm], 9.0)
    V, F, arrs, ncut = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT, pid0])
    lb, RGB, PAR, KIND, PROT, pid0 = arrs
    log(f"cut {key}: {ncut} faces cut -> {len(F)}")
vm = zone_v(V); vm2 = zone_v(V, 1.0)


def vfield(img, m=vm, fill=9.0):
    s_ = np.full(len(V), fill); s_[m] = hmap.sample(img, G, V[m], fill); return s_[F].mean(1)


fS_ball, fS_lash, fS_brow, fS_irisO, fD = (vfield(x) for x in (S_ball, S_lash, S_brow, S_iris_old, D_ball))
cF = V[F].mean(1); relF = cF - o
fDp = hmap.sample(D_ball, G, cF, 9.0); fS_lash2 = hmap.sample(S_lash, G, cF, 9.0)
fz = vm[F].all(1); fz2 = vm2[F].all(1); ar = areas(V, F)
L0 = lb.copy()
lock = fz & (fS_irisO < 0)
INFO["iris_lock_faces"] = int(lock.sum())
free = ~lock
# 1 opening white (restores the R inner strip), lid band black
inside = fz & (fS_ball < 0) & free
lb[inside] = WH
lashF = fz & (fS_ball >= 0) & (fS_lash < 0) & free
lashW = ~fz & fz2 & (fS_lash2 < 0) & (fDp < 4.2) & free & (hmap.sample(S_ball, G, cF, 9.0) >= 0)   # band side walls
lb[lashF | lashW] = BK
INFO["lash_wall_faces"] = int(lashW.sum())
# 2 leftovers within 4 mm of the eyes: dark / gold / gem / red not iris / lash / opening -> skin (also grazing faces)
near = (fDp < 4.0) & (relF @ en > -6) & free & ~(lashF | lashW) & ~inside
left = near & np.isin(lb, [BK, GD, GEM, 4])
INFO["leftover_dark_to_skin_mm2"] = round(float(ar[left].sum()), 3); lb[left] = SK
# 3 brows white; leftover brow / lash-wedge white (small comps) near eyes + brows -> skin
lb[fz & (fS_brow < 0)] = WH
nV = len(V); Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); fi = np.tile(np.arange(len(F)), 3)
key = Ed[:, 0] * (nV + 1) + Ed[:, 1]; oo = np.argsort(key, kind="stable"); kk = key[oo]; s_ = np.flatnonzero(kk[1:] == kk[:-1])
fa, fb = fi[oo][s_], fi[oo][s_ + 1]
wm = (lb == WH) & ~(fz & (fS_brow < 0)) & ~(fz & (fS_ball < 0)) & ~lock
same = wm[fa] & wm[fb]
nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (fa[same], fb[same])), shape=(len(F), len(F))), directed=False)
csz = np.bincount(comp, weights=ar * wm, minlength=nc)
fSb = hmap.sample(S_brow, G, cF, 9.0)
oldw = wm & (csz[comp] < 150.0) & (relF @ en > -6) & ((fSb < 1.2) | (fDp < 2.6))
INFO["old_white_to_skin_mm2"] = round(float(ar[oldw].sum()), 3); lb[oldw] = SK
# 4 face gold / gem -> skin (head front box)
face_box = (np.abs(relF @ eu) < 16) & (relF @ ev > -16) & (relF @ ev < 14) & (relF @ en > -6)
gface = face_box & np.isin(lb, [GD, GEM])
INFO["face_gold_gem_to_skin_mm2"] = round(float(ar[gface].sum()), 3)
INFO["face_gold_gem_ab"] = [np.round([(cF[gface].mean(0) - o) @ eu, (cF[gface].mean(0) - o) @ ev, (cF[gface].mean(0) - o) @ en], 2).tolist()] if gface.any() else []
lb[gface] = SK
PROT[fz & ((fS_ball < 0) | (fS_lash < 0) | (fS_brow < 0))] = True; PROT[lashW] = True
INFO["iris_catch_unchanged"] = bool((lb[lock] == L0[lock]).all())
INFO["changed_faces"] = int((lb != L0).sum())
# per-eye stats from the mesh
for nm, e in eyes.items():
    fE = hmap.sample(e["dball"], G, cF, 9.0) < 4.5
    INFO.setdefault("mesh_lash_mm2", {})[nm] = round(float(ar[fE & (lashF | lashW)].sum()), 2)
    Lf = lb == BK
INFO["mesh_brow_mm2"] = {nm: round(float(ar[fz & (fS_brow < 0) & ((relF @ eu < 0) == (nm == "eye_L"))].sum()), 2) for nm in eyes}
np.savez("figure_a3c.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
         parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
_, cnt = np.unique(Ed, axis=0, return_counts=True)
INFO["figure"] = dict(faces=int(len(F)), edges_not2=int((cnt != 2).sum()),
                      area_mm2={nm: round(float(ar[lb == k].sum()), 1) for k, nm in ((0, "skin"), (1, "black"), (2, "white"), (3, "gold"), (5, "gem"))})
json.dump(INFO, open("a3c_eyes.json", "w"), indent=1)
log(json.dumps({k: v for k, v in INFO.items()}))
log("done")
