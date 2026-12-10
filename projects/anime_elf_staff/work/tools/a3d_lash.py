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


z = np.load("figure_a3c.npz")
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
    eyes[nm] = dict(th=th2, r=r_s, S=S, ball=ball, a_cols=a_cols, top=top, bot=bot, ic=ic,
                    S_iris=np.hypot(AA - ic[0], BB - ic[1]) - Ri,
                    S_catch=np.hypot(AA - (ic[0] + 0.42 * Ri), BB - (ic[1] + 0.42 * Ri)) - 0.3 * Ri)
    log(nm, "opening area %.2f w %.2f inner rays moved %d" % (ball.sum() / PPM ** 2, np.ptp(a_cols), n_inner))
# ======================================================================= A3d: DESIGNED lash (A3D_BRIEF.md)
from PIL import ImageDraw
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
REL = np.where(hit, Hf - ndi.gaussian_filter(Hf, LSIG * PPM), 0.0)
TOP = np.where(hit, Hf - ndi.grey_opening(Hf, footprint=disk(TH2)), 0.0)
NS = 400
T_IN = E("T_IN", "0.5"); SPK_MIN = E("SPK_MIN", "0.45"); KSPK = int(E("KSPK", "3")); SPK_W = E("SPK_W", "0.32")


def samp(img, a, b):
    col, row = ab2px(a, b)
    return ndi.map_coordinates(img, [row, col], order=1, mode="nearest")


for nm, e in eyes.items():
    th, r, ic = e["th"], e["r"], e["ic"]
    thx = np.r_[th - 2 * np.pi, th, th + 2 * np.pi]; rx = np.tile(r, 3)
    t = np.linspace(-np.pi / 2, 3 * np.pi / 2, 2000); rr_ = np.interp(t, thx, rx); aa = ic[0] + rr_ * np.cos(t)
    rgt = (t > -np.pi / 2) & (t < np.pi / 2); lft = (t > np.pi / 2)
    t_max = t[rgt][np.argmax(aa[rgt])]; t_min = t[lft][np.argmin(aa[lft])]
    tk = np.linspace(t_max, t_min, NS); rk = np.interp(tk, thx, rx)
    P_ = np.c_[ic[0] + rk * np.cos(tk), ic[1] + rk * np.sin(tk)]
    P_ = gaussian_filter1d(P_, 8, axis=0, mode="nearest")
    if nm == "eye_R":                    # k = 0 at the INNER (nose) corner
        P_ = P_[::-1]
    Tn = np.gradient(P_, axis=0); Tn /= np.linalg.norm(Tn, axis=1, keepdims=True)
    Nn = np.c_[-Tn[:, 1], Tn[:, 0]]; flip = ((P_ - ic) * Nn).sum(1) < 0; Nn[flip] *= -1
    sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]; s = sl / sl[-1]
    # rim height along the normal: crease (REL<0) -> rim (REL>0.02) -> outer crease (REL<0)
    dd = np.arange(0, 3.5, 0.02); hgt = np.full(NS, np.nan)
    for k in range(NS):
        rel_ = samp(REL, P_[k, 0] + dd * Nn[k, 0], P_[k, 1] + dd * Nn[k, 1])
        up_ = np.flatnonzero(rel_ > 0.02)
        if not len(up_):
            continue
        dn = np.flatnonzero((rel_ < 0.0) & (np.arange(len(dd)) > up_[0]))
        if len(dn):
            hgt[k] = dd[dn[0]]
    e.update(P=P_, N=Nn, Tn=Tn, s=s, sl=sl, hgt=hgt)
    mid = (s > 0.35) & (s < 0.85) & np.isfinite(hgt)
    INFO.setdefault("rim_height_mm", {})[nm] = dict(median_mid=round(float(np.median(hgt[mid])), 3),
                                                    samples=[None if not np.isfinite(x) else round(float(x), 2) for x in hgt[::40]])
T_RIM = float(np.mean([INFO["rim_height_mm"][nm]["median_mid"] for nm in eyes]))
INFO["T_RIM_mean"] = round(T_RIM, 3)


def tprof(s):
    x = np.clip(s / 0.45, 0, 1); return T_IN + (T_RIM - T_IN) * x * x * (3 - 2 * x)


log("rim heights", INFO["rim_height_mm"], "T_RIM", T_RIM)
# spikes: thin ridges (top-hat) outside the band, tips = farthest from the opening
for nm, e in eyes.items():
    P_, s, dball = e["P"], e["s"], sdf(e["ball"]); e["dball"] = dball
    tq = tprof(s)
    pass
    kd = cKDTree(P_)
    cand = hit & (TOP > THR2) & (dball > 0.25) & (dball < 4.0)
    dk, kk = kd.query(np.c_[AA[cand], BB[cand]]); upside = np.zeros_like(cand)
    # keep pixels whose nearest arc point is on the arc (not beyond the corners) and lie outward of it
    vec = np.c_[AA[cand], BB[cand]] - P_[kk]; outw = (vec * e["N"][kk]).sum(1) > 0
    good = outw & (kk > 3)
    tmp = np.zeros(cand.sum(), bool); tmp[good] = True; upside[cand] = tmp
    L_, nl = ndi.label(upside); sp = []
    for ci in range(1, nl + 1):
        m = L_ == ci
        if m.sum() < 0.03 * PPM ** 2:
            continue
        ii_ = np.argmax(np.where(m, dball, -9)); tip = np.array([AA.flat[ii_], BB.flat[ii_]])
        dtip, ktip = kd.query(tip); prot = dtip - INFO["rim_height_mm"][nm]["median_mid"]
        if prot < SPK_MIN:
            continue
        lo = m & (dball < np.quantile(dball[m], 0.2)); base_pts = np.c_[AA[lo], BB[lo]]
        kb = int(np.median(kd.query(base_pts)[1]))
        sp.append(dict(tip=tip.tolist(), ktip=int(ktip), s_tip=float(s[ktip]), s_base=float(s[kb]), kb=kb, prot=float(prot),
                       len=float(dtip), area=float(m.sum() / PPM ** 2)))
    sp.sort(key=lambda d: -d["prot"])
    e["spikes_all"] = sp
    INFO.setdefault("spikes_found", {})[nm] = [dict(s=round(d["s_base"], 2), st=round(d["s_tip"], 2), tip=np.round(d["tip"], 2).tolist(), prot=round(d["prot"], 2), area=round(d["area"], 3)) for d in sp]
log("spikes", INFO["spikes_found"])
json.dump(INFO, open("a3d_lash.json", "w"), indent=1)
if STAGE == "spk":
    g = np.stack([norm_ := (np.clip((REL + 0.15) / 0.4, 0, 1) * 255).astype(np.uint8)] * 3, -1)
    tq_ = (TOP > THR2) & hit; g[tq_] = (g[tq_] * 0.5 + np.array([0, 90, 160]) * 0.5).astype(np.uint8)
    lab = LBpx; g[(lab == BK)] = (g[lab == BK] * 0.6 + np.array([120, 0, 0]) * 0.4).astype(np.uint8)
    im = Image.fromarray(g); dr = ImageDraw.Draw(im)
    for nm, e in eyes.items():
        P_, N_, s = e["P"], e["N"], e["s"]; Q_ = P_ + tprof(s)[:, None] * N_
        for arr, colr in ((P_, (0, 255, 0)), (Q_, (255, 0, 0))):
            c_, r_ = ab2px(arr[:, 0], arr[:, 1]); dr.line(list(zip(c_, r_)), fill=colr, width=2)
        H_ = P_ + np.nan_to_num(e["hgt"])[:, None] * N_; c_, r_ = ab2px(H_[:, 0], H_[:, 1])
        for x_, y_ in zip(c_[::4], r_[::4]):
            dr.point((x_, y_), fill=(255, 255, 0))
        for d in e["spikes_all"]:
            c_, r_ = ab2px(np.array([d["tip"][0]]), np.array([d["tip"][1]])); dr.ellipse([c_[0] - 6, r_[0] - 6, c_[0] + 6, r_[0] + 6], outline=(255, 0, 255), width=2)
        c_, r_ = ab2px(P_[:1, 0], P_[:1, 1]); dr.text((c_[0] + 5, r_[0]), "IN", fill=(0, 255, 255))
    cs, rs = ab2px(np.array([-15.5, 15.5]), np.array([8.5, -5.0]))
    im.crop((int(min(cs)), int(min(rs)), int(max(cs)), int(max(rs)))).save("renders/a3d_dbg_spk.png")
    log("spk dbg saved"); sys.exit(0)
# ---------------------------------------------------------------- design: band + spikes + flick (shared shapes)
def loc(e, k, pt):                       # point -> (u along T, w along N) at arc index k (mirror-invariant)
    d = np.asarray(pt) - e["P"][k]; return np.array([d @ e["Tn"][k], d @ e["N"][k]])


def glob(e, k, uw):
    return e["P"][k] + uw[0] * e["Tn"][k] + uw[1] * e["N"][k]


for nm, e in eyes.items():
    endb = e["P"][-1, 1]
    up_ = [d for d in e["spikes_all"] if d["tip"][1] > endb + 0.3]
    e["corner"] = [d for d in e["spikes_all"] if d["s_tip"] >= 0.97 and d["tip"][1] > endb - 0.3]
    e["spk"] = [d for d in up_ if d["s_tip"] < 0.97][:KSPK]
eL, eR = eyes["eye_L"], eyes["eye_R"]
# flick: the sculpted outer-corner spike (R has it), one local vector at the band end, shared by both eyes
src = eR if eR["corner"] else eL
fl = loc(src, NS - 1, src["corner"][0]["tip"]) if src["corner"] else np.array([0.9, 0.9])
INFO["flick_local_uw_mm"] = np.round(fl, 2).tolist(); INFO["flick_from"] = "sculpt " + ("eye_R" if src is eR else "eye_L")
# spikes: own sculpted spikes; L spikes without an R partner (|ds| < 0.1) are mirrored onto R (local frame), and back
plan = {"eye_L": [], "eye_R": []}
pairs = sorted([(abs(dl["s_base"] - dr["s_base"]), i, j) for i, dl in enumerate(eL["spk"]) for j, dr in enumerate(eR["spk"])])
usedL, usedR = set(), set()
for dsv, i, j in pairs:                  # one-to-one partners, |ds| < 0.12
    if dsv < 0.12 and i not in usedL and j not in usedR:
        usedL.add(i); usedR.add(j)
for a_, b_, used in (("eye_L", "eye_R", usedL), ("eye_R", "eye_L", usedR)):
    ea, eb = eyes[a_], eyes[b_]
    for i, d in enumerate(ea["spk"]):
        plan[a_].append(dict(kb=d["kb"], tip=np.array(d["tip"]), src="sculpt"))
        if i not in used:
            kb2 = int(np.argmin(abs(eb["s"] - d["s_base"]))); uw = loc(ea, d["kb"], d["tip"])
            plan[b_].append(dict(kb=kb2, tip=glob(eb, kb2, uw), src="mirrored from " + a_))
INFO["spikes_used"] = {nm: [dict(s=round(float(eyes[nm]["s"][p["kb"]]), 2), tip=np.round(p["tip"], 2).tolist(), src=p["src"]) for p in v] for nm, v in plan.items()}
log("spikes used", INFO["spikes_used"], "flick", fl)
Mall = np.zeros(AA.shape, bool); masks = {}
for nm, e in eyes.items():
    P_, N_, s = e["P"], e["N"], e["s"]
    Q_ = gaussian_filter1d(P_ + tprof(s)[:, None] * N_, 20, axis=0, mode="nearest")
    Q_[-1] = P_[-1] + tprof(s[-1:])[0] * N_[-1]
    Pin = P_ - 0.35 * N_
    im = Image.new("L", (Wp, Wp), 0); dr = ImageDraw.Draw(im)
    def poly(pts):
        c_, r_ = ab2px(pts[:, 0], pts[:, 1]); dr.polygon(list(zip(c_, r_)), fill=255)
    poly(np.vstack([Pin, Q_[::-1]]))
    m_ = int(round(SPK_W / (e["sl"][-1] / NS)))
    for p in plan[nm]:
        k0, k1 = max(p["kb"] - m_, 0), min(p["kb"] + m_, NS - 1)
        poly(np.vstack([Pin[k0], Q_[k0], p["tip"], Q_[k1], Pin[k1]]))
    tipF = glob(e, NS - 1, fl); k0 = NS - 1 - 2 * m_
    poly(np.vstack([Pin[k0], Q_[k0], tipF, P_[-1], Pin[-1]]))
    e["tipF"] = tipF
    M = np.asarray(im) > 127
    # R upper outer white patch: raised rim (REL > 0.05) inside the opening near its outer upper edge -> lash
    kd = cKDTree(P_); _, kk = kd.query(np.c_[AA.ravel(), BB.ravel()]); sK = s[kk].reshape(AA.shape)
    patch = e["ball"] & (REL > 0.05) & (e["dball"] > -E("PD", "0.8")) & (sK > 0.7) & (e["S_iris"] > 0.05) & (BB > e["ic"][1])
    patch = ndi.binary_opening(ndi.binary_closing(patch, disk(0.25)), disk(0.25)) & e["ball"]
    INFO.setdefault("white_patch_to_lash_mm2", {})[nm] = round(float(patch.sum() / PPM ** 2), 3)
    ballmod = e["ball"] & ~patch
    M = ndi.binary_fill_holes(ndi.binary_closing(M | patch, disk(E("CLO", "0.4"))) | ballmod) & ~ballmod
    e["ballmod"] = ballmod; e["S_ballmod"] = ndi.gaussian_filter(sdf(ballmod), 0.15 * PPM)
    e["S_lash"] = np.maximum(ndi.gaussian_filter(sdf(M), 0.1 * PPM), -e["S_ballmod"])
    m2 = e["S_lash"] < 0; masks[nm] = m2
    INFO.setdefault("lash_mm2", {})[nm] = round(float(m2.sum() / PPM ** 2), 2)
    # thickness samples along the normal (opening edge -> lash outer edge), s = 0, .1, ..., 1
    smp = []
    for sv_ in np.linspace(0, 1, 11):
        k = min(int(round(sv_ * (NS - 1))), NS - 1); dd = np.arange(0, 4, 0.01)
        v_ = samp(e["S_lash"], P_[k, 0] + dd * N_[k, 0], P_[k, 1] + dd * N_[k, 1]); i_ = np.flatnonzero(v_ < 0)
        if not len(i_):
            smp.append(0.0); continue
        o_ = np.flatnonzero(v_[i_[0]:] > 0); smp.append(round(float(dd[i_[0] + o_[0]] - dd[i_[0]]) if len(o_) else 4.0, 2))
    INFO.setdefault("thick_samples_mm", {})[nm] = smp
    INFO.setdefault("spike_count", {})[nm] = len(plan[nm])
log("lash", INFO["lash_mm2"], INFO["thick_samples_mm"], INFO["white_patch_to_lash_mm2"])
S_lash = np.minimum(eL["S_lash"], eR["S_lash"]); S_ballm = np.minimum(eL["S_ballmod"], eR["S_ballmod"])
D_ball = np.minimum(eL["dball"], eR["dball"])
g = np.stack([(np.clip((REL + 0.15) / 0.4, 0, 1) * 255).astype(np.uint8)] * 3, -1)
mm = S_lash < 0; g[mm] = (g[mm] * 0.45).astype(np.uint8) + np.array([0, 0, 110], np.uint8)
for S_, colr in ((S_ballm, (0, 255, 0)), (S_lash, (255, 0, 0))):
    m_ = S_ < 0; g[m_ ^ ndi.binary_erosion(m_)] = colr
cs, rs = ab2px(np.array([-17.5, 15.5]), np.array([8.5, -5.0]))
Image.fromarray(g).crop((int(min(cs)), int(min(rs)), int(max(cs)), int(max(rs)))).save("renders/a3d_dbg_design.png")
json.dump(INFO, open("a3d_lash.json", "w"), indent=1, default=float)
if STAGE == "design":
    log("design dbg saved"); sys.exit(0)

# ---------------------------------------------------------------- apply: one conforming cut on S_lash, relabel
hm = np.where(np.isfinite(G["h"]), G["h"], -99.0); S_win = D_ball - 4.5; ZT = E("ZT", "1.5")


def zone_v(Pp, tol=ZT):
    hmv = hmap.sample(hm, G, Pp, -99.0); hP = (Pp - o) @ en
    return (hP > hmv - tol) & (hmap.sample(S_win, G, Pp, 9.0) < 0.0)


def areas(V_, F_):
    return np.linalg.norm(np.cross(V_[F_[:, 1]] - V_[F_[:, 0]], V_[F_[:, 2]] - V_[F_[:, 0]]), axis=1) / 2


S_iris_old = np.minimum(np.hypot(AA - EJ["eyes"]["eye_L"]["iris_c_ab"][0], BB - EJ["eyes"]["eye_L"]["iris_c_ab"][1]),
                        np.hypot(AA - EJ["eyes"]["eye_R"]["iris_c_ab"][0], BB - EJ["eyes"]["eye_R"]["iris_c_ab"][1])) - Ri
pid0 = np.arange(len(F)); n0 = len(F)
# coarse faces at the lash edge (mirrored spikes land on 0.3-0.5 mm faces): conforming 1->4 refinement, 3 levels
for lev in range(int(E("REF", "3"))):
    cF0 = V[F].mean(1); ed = np.linalg.norm(V[F] - V[np.roll(F, 1, 1)], axis=2).max(1)
    sl_ = hmap.sample(S_lash, G, cF0, 9.0); inz = zone_v(cF0)
    sel = inz & (np.abs(sl_) < np.maximum(0.6, ed)) & (ed > 0.09)
    if not sel.any():
        break
    V, F, idx, _ = decal_refine.refine(V, F, np.arange(len(F)), np.zeros(len(F), np.int64), sel)
    lb, RGB, PAR, KIND, PROT, pid0 = lb[idx], RGB[idx], PAR[idx], KIND[idx], PROT[idx], pid0[idx]
    log(f"refine level {lev}: {int(sel.sum())} faces -> {len(F)}")
INFO["refined_faces"] = int(len(F) - n0)
vm = zone_v(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S_lash, G, V[vm], 9.0)
V, F, arrs, ncut = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT, pid0]); lb, RGB, PAR, KIND, PROT, pid0 = arrs
log(f"cut S_lash: {ncut} faces cut -> {len(F)}")
vm = zone_v(V)


def vfield(img, fill=9.0):
    s_ = np.full(len(V), fill); s_[vm] = hmap.sample(img, G, V[vm], fill); return s_[F].mean(1)


fL, fB, fI, fD = (vfield(x) for x in (S_lash, S_ballm, S_iris_old, D_ball))
fz = vm[F].all(1); ar = areas(V, F); L0 = lb.copy()
lock = fz & (fI < 0); INFO["iris_lock_faces"] = int(lock.sum())
lashF = fz & (fL < 0) & ~lock
INFO["ball_faces_to_lash_mm2"] = round(float(ar[lashF & (fB < 0.15) & (L0 == WH)].sum()), 3)
lb[lashF] = BK
# faces NOT fully in the zone (deep recesses under the rim lip, big faces spanning a crease): centroid field
cF0 = V[F].mean(1); win = (hmap.sample(D_ball, G, cF0, 9.0) < 4.5) & ((cF0 - o) @ en > -6) & ~fz
cL = hmap.sample(S_lash, G, cF0, 9.0); cB = hmap.sample(S_ballm, G, cF0, 9.0); cI = hmap.sample(S_iris_old, G, cF0, 9.0)
deep = win & (cL < 0) & (cI >= 0); lb[deep] = BK; INFO["deep_faces_to_lash"] = int(deep.sum())
deep2 = win & (cL >= 0) & (cB >= 0) & (cI >= 0) & np.isin(lb, [BK, GD, GEM, 4]); lb[deep2] = SK; INFO["deep_dark_to_skin"] = int(deep2.sum())
near = fz & (fL >= 0) & (fL < 1.0) & (fB >= 0) & ~lock & np.isin(lb, [BK, GD, GEM, 4])
old = fz & (fL >= 0) & (fB >= 0) & (fD < 4.2) & ~lock & (lb == BK)
INFO["dark_to_skin_mm2"] = round(float(ar[near | old].sum()), 3); lb[near | old] = SK
PROT[lashF] = True; PROT[fz & (fB < 0)] = True
INFO["iris_catch_unchanged"] = bool((lb[lock] == L0[lock]).all())
INFO["changed_faces"] = int((lb != L0).sum())
cF = V[F].mean(1); relF = cF - o
for nm, e in eyes.items():
    fE = hmap.sample(e["dball"], G, cF, 9.0) < 4.5
    INFO.setdefault("mesh_lash_mm2", {})[nm] = round(float(ar[fE & lashF & ((relF @ eu < 0) == (nm == "eye_L"))].sum()), 2)
np.savez("figure_a3d.npz", v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
         parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
np.save("a3d_protect.npy", np.flatnonzero(PROT))
nV = len(V); Ed = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1)
_, cnt = np.unique(Ed, axis=0, return_counts=True)
INFO["figure"] = dict(faces=int(len(F)), edges_not2=int((cnt != 2).sum()),
                      area_mm2={nm: round(float(ar[lb == k].sum()), 1) for k, nm in ((0, "skin"), (1, "black"), (2, "white"), (3, "gold"), (5, "gem"))})
json.dump(INFO, open("a3d_lash.json", "w"), indent=1, default=float)
log(json.dumps({k: INFO[k] for k in ("lash_mm2", "mesh_lash_mm2", "thick_samples_mm", "spike_count", "white_patch_to_lash_mm2", "ball_faces_to_lash_mm2", "dark_to_skin_mm2", "iris_catch_unchanged", "changed_faces", "figure")}, default=float))
log("done")
