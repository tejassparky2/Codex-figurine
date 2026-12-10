"""A6 eyes (owner 2026-12-10 on a5_hero_v1: "So much jagged please follow the clay geometry", outer side of both
eyes): on the OUTER part of both eyes every black lash / liner edge = the foot line of the clay relief.
Per eye a face-frame hmap at 80 px/mm (a6_probe.py -> a6/hm_<eye>.npz, z-buffer = front of the lid), then
 1. relief = h - grey_opening(h, disk R mm) (white top-hat, flat base = foot line); RM = relief > THR, opened
    (disk OPN mm: drops the thin lower-lid rim line), on skin/black pixels only;
 2. eyeball EB = filled (white U iris disk) component of the iris;
 3. liner zone Z: per ray from the iris centre, from the eyeball edge across a gap <= GAP mm to the END of the first
    relief run (the lid ridge band foot line), + every RM component touching Z (spikes, curved spikes) + lower bump
    components (area AMIN..AMAX, <= LOWD mm from the eyeball);
 4. B_new = (old black on EB) U Z; lid black fragments not on relief removed; skin holes < 0.3 mm2 filled;
    S = w * sdf(B_new) + (1 - w) * sdf(B_old), w = 0 at d_out <= W0 mm, 1 at >= W1 mm (outer distance from the iris
    centre along the eye axis), gaussian SIG mm; cut + label only lid faces (skin <-> black), eyeball untouched.
usage (cwd work/): IN=figure_a5.npz OUT=figure_a6.npz a6_eyes.py [STAGE=design|apply]"""
import sys, json, time, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "projects/seated_sweatshirt_mala/color_r1/tools"))
import hmap  # noqa
from PIL import Image
t00 = time.time()
E = lambda k, d: float(os.environ.get(k, d))  # noqa: E731
STAGE = os.environ.get("STAGE", "design")
R, THR, OPN = E("R", "0.7"), E("THR", "0.05"), E("OPN", "0.08")
GAP, MAXR, AMIN, AMAX, LOWD = E("GAP", "3.0"), E("MAXR", "4.0"), E("AMIN", "0.02"), E("AMAX", "1.2"), E("LOWD", "1.2")
W0, W1, SIG = E("W0", "0.4"), E("W1", "1.4"), E("SIG", "0.07")
LOWH, FOOT, ATT = E("LOWH", "0.12"), E("FOOT", "0.2"), E("ATT", "0.3")
SK, BK, WH = 0, 1, 2


def log(*a):
    print(f"[{time.time() - t00:5.0f}s]", *a, flush=True)


z = np.load(os.environ.get("IN", "figure_a5.npz"))
Lf = z["l"].astype(np.int64)
J = json.load(open("a3_color.json"))["face_frame"]; o, eu, ev, en = (np.array(J[k], float) for k in ("o", "right", "up", "normal"))
EJ = json.load(open("a3b_eyes.json"))["eyes"]
D = {}
INFO = {}
for nm, e in EJ.items():
    g = np.load(f"a6/hm_{nm}.npz"); PPM = int(g["ppm"]); HALF = float(g["half"]); ctr = g["ctr"]
    fid = g["fid"]; hit = fid >= 0; Wp = fid.shape[0]
    jj, ii = np.meshgrid(np.arange(Wp), np.arange(Wp))
    AA = ctr[0] - HALF + (jj + 0.5) / PPM; BB = ctr[1] + HALF - (ii + 0.5) / PPM
    disk = lambda r: (lambda q: (np.mgrid[-q:q + 1, -q:q + 1] ** 2).sum(0) <= q * q)(max(int(round(r * PPM)), 1))  # noqa: E731
    sdf = lambda m: (ndi.distance_transform_edt(~m) - ndi.distance_transform_edt(m)) / PPM  # noqa: E731
    h = np.where(hit, g["h"], np.nan); hf = np.where(hit, h, np.nanmin(h))
    s = 4; rs = max(int(R * PPM / s), 1); yy, xx = np.mgrid[-rs:rs + 1, -rs:rs + 1]
    op = ndi.zoom(ndi.grey_opening(hf[::s, ::s], footprint=xx ** 2 + yy ** 2 <= rs * rs), s, order=1)[:Wp, :Wp]
    th = hf - op
    LB = np.where(hit, Lf[np.clip(fid, 0, None)], -1)
    ic = np.array(e["iris_c_ab"]); Ri = float(e["iris_r"]); out = -1.0 if nm == "eye_L" else 1.0
    rr = np.hypot(AA - ic[0], BB - ic[1])
    # eyeball
    EB0 = ((LB == WH) | (rr < Ri + 0.02)) & (rr < 6.5)
    EB0 = ndi.binary_closing(EB0, disk(0.06)) | EB0
    lab, _ = ndi.label(EB0); cl = lab[int(round((ctr[1] + HALF - ic[1]) * PPM)), int(round((ic[0] - ctr[0] + HALF) * PPM))]
    EB = ndi.binary_fill_holes(lab == cl)
    lid = hit & ~EB & np.isin(LB, [SK, BK])
    lowpx = (BB - ic[1]) < E("UPS", "-0.05") * np.maximum(rr, 1e-6)
    core = (th > np.where(lowpx, E("LOWH2", "0.18"), LOWH)) & lid & (rr < 7.6)
    core = ndi.binary_opening(core, disk(OPN))
    RM = (th > THR) & lid & (rr < 7.6) & (ndi.distance_transform_edt(~core) / PPM <= FOOT)
    RM = ndi.binary_opening(RM, disk(OPN))
    # upper sector: rays above the line from the iris centre to the eyeball's outer corner (and inner corner)
    dout_ = (AA - ic[0]) * out
    ebo = EB & (dout_ > dout_[EB].max() - 0.15); cb = BB[ebo].mean(); ca = AA[ebo].mean()
    ebi = EB & (dout_ < dout_[EB].min() + 0.15); cbi = BB[ebi].mean(); cai = AA[ebi].mean()
    INFO.setdefault("corners_ab", {})[nm] = dict(outer=[round(float(ca), 2), round(float(cb), 2)], inner=[round(float(cai), 2), round(float(cbi), 2)])
    # polar runs from the iris centre
    NT = 2880; dr = 1.0 / PPM; rad = np.arange(0.3, 7.0, dr); thg = np.linspace(-np.pi, np.pi, NT, endpoint=False)
    pa = ic[0] + np.outer(np.cos(thg), rad); pb = ic[1] + np.outer(np.sin(thg), rad)
    pc = (pa - ctr[0] + HALF) * PPM - 0.5; pr = (ctr[1] + HALF - pb) * PPM - 0.5
    smp = lambda m: ndi.map_coordinates(m.astype(np.float32), [pr, pc], order=0, cval=0) > 0.5  # noqa: E731
    eb_p, rm_p = smp(EB), smp(RM)
    rstop = np.zeros(NT); reye = np.zeros(NT); rstart = np.full(NT, np.nan)
    phc_o = np.arctan2(cb - ic[1], ca - ic[0]); phc_i = np.arctan2(cbi - ic[1], cai - ic[0])
    def upper(ph):
        return np.sin(ph) > E("UPS", "-0.05")
    UP = upper(thg)
    for t in range(NT):
        if not UP[t]:
            continue
        eb = eb_p[t]; k = 0
        while k < len(rad) and eb[k]:
            k += 1
        reye[t] = rad[k - 1] if k > 0 else rad[0]
        rm = rm_p[t]; j = k; lim = k + int(GAP * PPM)
        while j < len(rad) and j < lim and not rm[j]:
            j += 1
        if j >= len(rad) or j >= lim:
            rstop[t] = np.nan; continue
        rstart[t] = rad[j]
        jmax = k + int(MAXR * PPM)
        while j < len(rad) and j < jmax and rm[j]:
            j += 1
        rstop[t] = rad[min(j, len(rad) - 1)]
    # no-hit upper rays: liner = the lid margin only, width interpolated (in angle) from the hit rays' gap to the band
    gapw = rstart - reye; hitr = UP & np.isfinite(rstop)
    if hitr.any():
        idx = np.arange(NT); gi = np.interp(idx, idx[hitr], gapw[hitr], period=NT)
        gi = ndi.gaussian_filter1d(gi, 8, mode="wrap")
        nh_ = UP & ~np.isfinite(rstop)
        rstop[nh_] = reye[nh_] + gi[nh_]
    rstop[~UP] = reye[~UP]
    rstop = np.where(np.isfinite(rstop), rstop, reye)
    thp = np.arctan2(BB - ic[1], AA - ic[0]); ti = ((thp + np.pi) / (2 * np.pi) * NT).astype(int) % NT
    Z = hit & ~EB & (rr <= rstop[ti]) & (rr >= reye[ti] - 0.05) & (rstop[ti] > reye[ti] + 0.01)
    dEB = ndi.distance_transform_edt(~EB) / PPM
    # lower sector: drop the thin lower-lid RIM strip that hugs the eyeball (dEB < RIMD); bumps keep their protruding part
    RM = RM & ~(lowpx & (dEB < E("RIMD", "0.0")) & ~Z)
    RM = ndi.binary_opening(RM, disk(OPN))
    RLIM = E("RLIM", "7.4")
    lr0, nl0 = ndi.label(RM & (rr < RLIM))
    bord = np.zeros_like(RM); bord[:3, :] = bord[-3:, :] = bord[:, :3] = bord[:, -3:] = True
    bad = np.unique(lr0[bord]); bad = bad[bad > 0]
    RM = (lr0 > 0) & ~np.isin(lr0, bad)
    INFO.setdefault("relief_comps_dropped_at_edge", {})[nm] = int(len(bad))
    lr, nl = ndi.label(RM); tz = np.unique(lr[ndi.binary_dilation(Z, disk(0.03)) & RM]); tz = tz[tz > 0]
    dEB = ndi.distance_transform_edt(~EB) / PPM
    comps = []
    Zs = Z | (np.isin(lr, tz) & (dEB < MAXR))
    for ci in range(1, nl + 1):
        if ci in tz:
            continue
        m = lr == ci; a_ = m.sum() / PPM ** 2
        if (AMIN <= a_ <= AMAX and dEB[m].min() < LOWD) or (a_ <= 2.0 and dEB[m].min() < ATT):
            Zs |= m; comps.append(dict(mm2=round(float(a_), 3), ab=[round(float(AA[m].mean()), 2), round(float(BB[m].mean()), 2)]))
    Zs &= lid | (hit & ~EB & (LB == BK))
    Bold = hit & (LB == BK)
    Bnew = (Bold & EB) | Zs
    # skin holes < 0.3 mm2 inside the new lid black -> black
    holes = ndi.binary_fill_holes(Bnew) & ~Bnew & lid; hl, nh = ndi.label(holes)
    if nh:
        hs = ndi.sum(holes, hl, range(1, nh + 1)) / PPM ** 2; Bnew |= np.isin(hl, 1 + np.flatnonzero(hs < 0.3))
    dout = (AA - ic[0]) * out
    w = np.clip((dout - W0) / (W1 - W0), 0, 1)
    S = w * sdf(Bnew) + (1 - w) * sdf(Bold)
    S = ndi.gaussian_filter(S, SIG * PPM)
    Bf = (S < 0)
    # lid black fragments not touching relief and < 0.3 mm2 -> skin (outer zone only)
    fl, nf_ = ndi.label(Bf & lid & (w > 0.5))
    rmd = ndi.binary_dilation(RM, disk(0.05)); drop = 0.0
    for ci in range(1, nf_ + 1):
        m = fl == ci
        if not (m & rmd).any() and not ndi.binary_dilation(m, disk(0.03))[EB & Bold].any() and m.sum() / PPM ** 2 < 0.3:
            S[m] = 0.05; drop += m.sum() / PPM ** 2
    zone = (w > 0.0) & (rr < E("ZR", "8.5"))
    chg_sb = (S < 0) & lid & (LB == SK) & zone; chg_bs = (S >= 0) & lid & (LB == BK) & zone
    INFO[nm] = dict(relief_comps_lower=len(comps), lower=comps, skin_to_black_px_mm2=round(float(chg_sb.sum() / PPM ** 2), 3),
                    black_to_skin_px_mm2=round(float(chg_bs.sum() / PPM ** 2), 3), frag_dropped_mm2=round(drop, 3),
                    eyeball_mm2=round(float(EB.sum() / PPM ** 2), 2))
    np.save(f"a6/rm_{nm}.npy", RM); np.save(f"a6/blk_{nm}.npy", (S < 0) & lid & zone)
    D[nm] = dict(S=S, EB=EB, zone=zone, lid=lid, RM=RM, ctr=ctr, PPM=PPM, HALF=HALF, th=th, LB=LB, hit=hit, hf=hf, w=w, P=g["P"], Bnew=Bnew)
    # debug: shaded clay, relief mask outline red, new black outline green, old black outline blue, eyeball yellow
    gy, gx = np.gradient(hf * PPM); sh = np.clip(0.62 + (gx - gy) * 0.35, 0, 1)
    img = np.stack([sh * 255] * 3, -1).astype(np.uint8)
    img[(S < 0) & lid & zone] = (img[(S < 0) & lid & zone] * 0.55 + np.array([0, 0, 80])).astype(np.uint8)
    for m_, c_ in ((RM, (255, 0, 0)), (EB, (230, 200, 0)), (Bold, (0, 140, 255)), (S < 0, (0, 220, 0))):
        img[m_ ^ ndi.binary_erosion(m_)] = c_
    Image.fromarray(img).save(f"renders/a6_dbg_mask_{nm[-1]}.png")
    log(nm, json.dumps({k: v for k, v in INFO[nm].items() if k != "lower"}))
json.dump(INFO, open("a6_eyes.json", "w"), indent=1)
if STAGE == "design":
    sys.exit(0)
# ---------------------------------------------------------------- apply: refine + conforming cut on S, per eye
import ffcam, decal_refine  # noqa: E402
from pipeline import conforming_cut as CC  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402
TOL = E("TOL", "0.8")
V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); lb = z["l"].astype(np.int64)
RGB, PAR, KIND, PROT = z["rgb"], z["parent"].astype(np.int64), z["kind"].astype(np.int64), z["protect"].astype(bool)
L0full = None; n0 = len(F)
for nm, d in D.items():
    S, PPM, HALF, ctr = d["S"], d["PPM"], d["HALF"], d["ctr"]; Wp = S.shape[0]
    g = dict(cam=ffcam.cam(o, eu, ev, en, tuple(ctr), HALF, Wp, fov_deg=1.0))
    hfi = np.where(d["hit"], d["hf"], -99.0)
    allow = (d["zone"] & ~d["EB"] & d["hit"]).astype(np.float32)
    allow = ndi.gaussian_filter(allow, 1.0)

    def vis(Pp):
        return ((Pp - o) @ en > hmap.sample(hfi, g, Pp, -99.0) - TOL) & (hmap.sample(allow, g, Pp, 0.0) > 0.5)
    for lev in range(int(E("LEV", "2"))):
        cF0 = V[F].mean(1); ed = np.linalg.norm(V[F] - V[np.roll(F, 1, 1)], axis=2).max(1)
        sl_ = hmap.sample(S, g, cF0, 9.0)
        sel = vis(cF0) & (np.abs(sl_) < np.maximum(0.15, ed)) & (ed > E("EDMIN", "0.04"))
        if not sel.any():
            break
        V, F, idx, _ = decal_refine.refine(V, F, np.arange(len(F)), np.zeros(len(F), np.int64), sel)
        lb, RGB, PAR, KIND, PROT = lb[idx], RGB[idx], PAR[idx], KIND[idx], PROT[idx]
        log(nm, f"refine {lev}: {int(sel.sum())} -> {len(F)}")
    vm = vis(V); sv = np.full(len(V), np.nan); sv[vm] = hmap.sample(S, g, V[vm], 9.0)
    V, F, arrs, ncut = CC.split(V, F, sv, [lb, RGB, PAR, KIND, PROT]); lb, RGB, PAR, KIND, PROT = arrs
    log(nm, "cut", ncut, "->", len(F))
    vm = vis(V); s_ = np.full(len(V), 9.0); s_[vm] = hmap.sample(S, g, V[vm], 9.0); fS = s_[F].mean(1)
    fz = vm[F].all(1); cF = V[F].mean(1); rel = cF - o
    ic = np.array(EJ[nm]["iris_c_ab"]); Ri = float(EJ[nm]["iris_r"])
    rrF = np.hypot(rel @ eu - ic[0], rel @ ev - ic[1])
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
    sb = fz & (fS < 0) & (lb == SK)
    bs = fz & (fS >= 0) & (lb == BK) & (rrF > Ri + 0.1)
    lb[sb] = BK; lb[bs] = SK; PROT[sb | bs] = True
    # faces hidden from the face-frame camera (steep spike / wing sides seen at yaw +-35..60): nearest relabelled-zone
    # face within HID mm, on the outer side (dout >= W1), skin <-> black only (iris and whites never touched)
    from scipy.spatial import cKDTree
    outF = (rel @ eu - ic[0]) * (-1.0 if nm == "eye_L" else 1.0)
    rzone = fz & (outF > W0) & np.isin(lb, [SK, BK])
    hid = ~fz & (outF > W1) & (rrF < 8.5) & (rel @ en > -8) & np.isin(lb, [SK, BK])
    if rzone.any() and hid.any():
        kd = cKDTree(cF[rzone]); dd, kk = kd.query(cF[hid], workers=-1)
        src = lb[np.flatnonzero(rzone)[kk]]; hi = np.flatnonzero(hid)
        okh = dd < E("HID", "0.35")
        new = np.where(okh, src, lb[hi])
        flip = (new != lb[hi]) & ~((lb[hi] == BK) & (rrF[hi] <= Ri + 0.1))
        INFO[nm]["hidden_relabelled_mm2"] = round(float(ar[hi[flip]].sum()), 3)
        lb[hi[flip]] = new[flip]
    INFO[nm].update(mesh_skin_to_black_mm2=round(float(ar[sb].sum()), 3), mesh_black_to_skin_mm2=round(float(ar[bs].sum()), 3))
    log(nm, "skin->black", INFO[nm]["mesh_skin_to_black_mm2"], "black->skin", INFO[nm]["mesh_black_to_skin_mm2"])
# islands in the two eye windows: skin enclosed by black < 0.3 mm2 -> black; black < 0.02 mm2 not on relief -> skin
cF = V[F].mean(1); rel = cF - o
win = np.zeros(len(F), bool)
for nm in EJ:
    ic = np.array(EJ[nm]["iris_c_ab"]); win |= (np.hypot(rel @ eu - ic[0], rel @ ev - ic[1]) < 8.5) & (rel @ en > -8)
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
LL = lb.copy(); LL[LL == 5] = 3
Ed = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; fidx = np.tile(np.arange(len(F)), 3)
Ed.sort(1); key = Ed[:, 0] * len(V) + Ed[:, 1]; oo = np.argsort(key); k_ = key[oo]; f_ = fidx[oo]
same = k_[1:] == k_[:-1]; a_, b_ = f_[:-1][same], f_[1:][same]
ok = LL[a_] == LL[b_]
ncc, cl = connected_components(coo_matrix((np.ones(ok.sum()), (a_[ok], b_[ok])), shape=(len(F), len(F))), directed=False)
car = np.bincount(cl, ar); cwin = np.bincount(cl, win.astype(float)) > 0
small = np.flatnonzero(cwin & (car < 0.3))
fixed = []
for ci in small:
    fs = np.flatnonzero(cl == ci)
    if not win[fs].all():
        continue
    lab0 = LL[fs[0]]
    if lab0 not in (SK, BK):
        continue
    m = np.isin(a_, fs) ^ np.isin(b_, fs); nb = np.where(np.isin(a_[m], fs), b_[m], a_[m])
    if not len(nb):
        continue
    nbl = np.unique(LL[nb])
    if lab0 == SK and len(nbl) == 1 and nbl[0] == BK:
        lb[fs] = BK; fixed.append(("skin->black", round(float(car[ci]), 3)))
    elif lab0 == BK and car[ci] < 0.02 and len(nbl) == 1 and nbl[0] == SK:
        lb[fs] = SK; fixed.append(("black->skin", round(float(car[ci]), 3)))
INFO["island_fixes"] = fixed
OUT = os.environ.get("OUT", "figure_a6.npz")
np.savez(OUT, v=V.astype(np.float32), f=F.astype(np.int32), l=lb.astype(np.int16), rgb=RGB,
         parent=PAR.astype(np.int32), kind=KIND.astype(np.int8), protect=PROT)
Ed2 = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, cnt = np.unique(Ed2, axis=0, return_counts=True)
INFO["edges_not2"] = int((cnt != 2).sum()); INFO["faces"] = int(len(F)); INFO["faces_in"] = n0
json.dump(INFO, open("a6_eyes.json", "w"), indent=1, default=float)
log(json.dumps({k: INFO[k] for k in ("faces", "faces_in", "edges_not2")}), "islands", len(fixed)); log("done")
