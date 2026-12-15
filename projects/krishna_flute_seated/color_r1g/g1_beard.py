"""r1g g1 BEARD = THE CLAY, MOUSTACHE SYMMETRIC, TIPS JOIN THE BEARD (owner 2026-12-15 on r1f: "Not good well make beard
follow the clay of tripo and both side mustache the same size same position and it should little touch the beard as in
art").  Front head-frame grid, 40 px/mm, from color_r1e/work/krishna_r1e.npz (everything outside the beard box = r1e).
  S2    = sculpted strands (color_r1f strand map: normal deviation > 18 deg, share > 0.30) inside the r1e beard (+RB mm),
          cleaned: closing CL mm, opening OP mm, holes < HOLE mm2 filled, pieces < MINP mm2 dropped; strand flecks hugging
          the upper lip between the corners (thinner than 2 x LIPT mm, within LIPD mm of the lip) dropped
  moust = S2 above the mouth-corner line (+ DT mm below it beside the corners: the down-turn), |a - MID| < MW mm;
          made SYMMETRIC: the SIDE half (R = viewer-right, away from the hand / L) mirrored about a = MID (MID = the
          nose tip / lip centre: 0.49 / 0.54 measured, symmetric lip top to 0.12 mm)
  beard = S2 outside the moustache zone (tuft under the lip, chin beard, jaw band, sideburns): the clay as it is
  join  = each moustache tip -> the nearest jaw-band pixel below the corner line, a JW mm wide capsule (art: the tips
          just touch the beard)
  smooth= Gaussian SM mm, then the same piece / hole filters; gaps < 2 x LIPC mm between the beard and the lips filled
          (no skin slivers); lips never painted
cut = conforming cut along the design SDF (r.design_cut), skin <-> black both ways, only in the beard zone.
python g1_beard.py IN.npz STRANDMAP.npy OUT.npz   (env RB CL OP HOLE MINP LIPT LIPD DT MW MID SIDE JW SM LIPC)"""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
from pathlib import Path
import numpy as np, r
from scipy import ndimage as ndi
from PIL import Image
HF = Path(__file__).resolve().parent
E = lambda k, d: float(os.environ.get(k, d))  # noqa
PPM = 40
RB, CL, OP, HOLE, MINP = E("RB", 0.3), E("CL", 0.25), E("OP", 0.15), E("HOLE", 3.0), E("MINP", 1.5)
LIPT, LIPD, DT, MW, MID, JW, SMOOTH = E("LIPT", 0.35), E("LIPD", 0.8), E("DT", 1.2), E("MW", 8.0), E("MID", 0.51), E("JW", 1.0), E("SM", 0.25)
LIPC = E("LIPC", 0.35)
SIDE = os.environ.get("SIDE", "R")
src, smp, dst = sys.argv[1], sys.argv[2], sys.argv[3]
z, V, F, L = r.load(src); SMf = np.load(smp); assert len(SMf) == len(F)
C = V[F].mean(1); a, b, hh = r.abh(C)
keep = (np.abs(a) < 22) & (b > -30) & (b < 8) & (hh > -12)
g = r.hmap.grid(V, F, keep, r.O, r.EU, r.EV, r.EN, ab=(0.0, -9.0), half=17.0, ppm=PPM)
fid = g["fid"]; ok = fid >= 0; A2, B2 = g["a"], g["b"]; Wp = g["W"]; fi = np.maximum(fid, 0)
Lim = np.where(ok, L[fi], -1); SMi = ok & SMf[fi]
Acol = np.nanmean(np.where(np.isfinite(A2), A2, np.nan), 0); Brow = np.nanmean(np.where(np.isfinite(B2), B2, np.nan), 1)
dA = float(np.median(np.diff(Acol))); A0 = float(Acol[0]) ; ppa = 1 / dA
px = lambda mm: max(1, int(round(mm * PPM)))  # noqa
disk = lambda mm: r.disk(px(mm))  # noqa
mc = 0.5 * (np.array(r.MI["mouth"]["left_uv"]) + np.array(r.MI["mouth"]["right_uv"])) * r.SC
j0 = int(np.nanargmin(np.abs(Acol - mc[0]))); i0 = int(np.nanargmin(np.abs(Brow - (mc[1] - 1.0))))
lb, _ = ndi.label(Lim == r.SKIN); patch = lb == lb[i0, j0]
yy, xx = np.mgrid[:Wp, :Wp]
cols = np.flatnonzero(patch.any(0)); ca, cb = cols.min(), cols.max()
rca = np.flatnonzero(patch[:, ca]).mean(); rcb = np.flatnonzero(patch[:, cb]).mean()
cline = rca + (rcb - rca) * (xx - ca) / (cb - ca)                       # mouth-corner line (row per column)
nose_b = float(Brow[i0]) + 5.2
box = ok & (B2 < nose_b) & (np.abs(A2) < 16.5) & np.isfinite(B2)
beard = box & (Lim == r.BLACK)
lbB, nB = ndi.label(beard); szB = ndi.sum(beard, lbB, range(1, nB + 1)); beard = lbB == 1 + int(np.argmax(szB))
jm = (MID - A0) * ppa                                                     # midline column (float)
def mirror(M):
    jj = np.clip(np.round(2 * jm - xx).astype(int), 0, Wp - 1); out = M[yy, jj]
    out[(2 * jm - xx < 0) | (2 * jm - xx > Wp - 1)] = False; return out
def clean(M, minp=MINP, hole=HOLE):
    lab, n = ndi.label(M); sz = ndi.sum(M, lab, range(1, n + 1)) / PPM ** 2; M = np.isin(lab, 1 + np.flatnonzero(sz >= minp))
    hl, nh = ndi.label(~M); szh = ndi.sum(~M, hl, range(1, nh + 1)) / PPM ** 2
    return M | np.isin(hl, 1 + np.flatnonzero(szh < hole))
R = ndi.binary_dilation(beard, structure=disk(RB)) & box & ~patch
S2 = SMi & R
S2 = ndi.binary_closing(np.pad(S2, 20), structure=disk(CL))[20:-20, 20:-20] & R
S2 = ndi.binary_opening(S2, structure=disk(OP))
dl = ndi.distance_transform_edt(~patch) / PPM
mcols = (xx > ca + px(0.6)) & (xx < cb - px(0.6))
thick = ndi.binary_opening(S2, structure=disk(LIPT))
lipfleck = S2 & ~thick & (dl < LIPD) & mcols & (yy < cline + px(0.5))
S2 &= ~lipfleck
S2 = clean(S2)
info = {"params": dict(RB=RB, CL=CL, OP=OP, HOLE=HOLE, MINP=MINP, LIPT=LIPT, LIPD=LIPD, DT=DT, MW=MW, MID=MID, SIDE=SIDE, JW=JW, SM=SMOOTH, LIPC=LIPC),
        "lip_corners_a": [round(float(Acol[ca]), 2), round(float(Acol[cb]), 2)], "lip_fleck_mm2": round(float(lipfleck.sum()) / PPM ** 2, 2)}
# ---- moustache zone and halves
da = (xx - jm) / ppa                                                       # signed mm from the midline (+ = viewer-right)
mz = (np.abs(da) < MW) & ((yy < cline) | ((yy < cline + px(DT)) & (np.abs(da) > (cb - jm) / ppa - 0.6)))
M = S2 & mz
lm, nm = ndi.label(M); szm = ndi.sum(M, lm, range(1, nm + 1)) / PPM ** 2
M = np.isin(lm, 1 + np.flatnonzero(szm >= 3.0))                          # the moustache mass (not lip-edge crumbs)
half = {"L": M & (da < 0), "R": M & (da > 0)}
def stats(Mh, sgn):
    if not Mh.any():
        return {}
    cs = np.flatnonzero(Mh.any(0)); ext = float(np.max(np.abs(da[Mh])))
    th = []; top = []; gap = []
    for j in cs:
        rr_ = np.flatnonzero(Mh[:, j]); d_ = abs((j - jm) / ppa)
        if 1.0 < d_ < 5.0 and patch[:, j].any():
            th.append(len(rr_) / PPM); top.append(float(Brow[rr_.min()])); gap.append((np.flatnonzero(patch[:, j]).min() - rr_.max()) / PPM)
    # down-turn angle: bottom edge from 3 mm out to the tip end
    pts = [(abs((j - jm) / ppa), float(Brow[np.flatnonzero(Mh[:, j]).max()])) for j in cs]
    pts = np.array([p for p in pts if p[0] > 3.0])
    ang = float(np.degrees(np.arctan2(-(pts[:, 1].min() - pts[pts[:, 0].argmin(), 1]), pts[:, 0].max() - pts[:, 0].min()))) if len(pts) > 3 else None
    return {"length_mm": round(ext, 2), "thickness_mm_1to5": round(float(np.mean(th)), 2) if th else None,
            "top_b_1to5": round(float(np.mean(top)), 2) if top else None, "gap_to_lip_mm_1to5": round(float(np.mean(gap)), 2) if gap else None,
            "tip_bottom_b": round(float(Brow[np.flatnonzero(Mh.any(1)).max()]), 2), "downturn_deg": round(ang, 1) if ang is not None else None,
            "area_mm2": round(float(Mh.sum()) / PPM ** 2, 2)}
info["moustache_clay"] = {"L": stats(half["L"], -1), "R": stats(half["R"], 1)}
keepH = half[SIDE]; Msym = keepH | mirror(keepH)
Msym &= box & ~patch
info["moustache_sym_side"] = SIDE
# ---- beard: the clay outside the moustache zone
Bd = S2 & ~mz
Bd = clean(Bd)
# ---- joins: each tip (lowest pixel with |da| > corner) -> nearest jaw pixel below the corner line + 1.0 mm
jaw = Bd & (yy > cline + px(1.0))
D = Msym | Bd
joins = {}
for s, sg in (("L", -1), ("R", 1)):
    Mh = Msym & (sg * da > 3.0)
    if not Mh.any() or not jaw.any():
        continue
    ys, xs = np.nonzero(Mh); k = int(np.argmax(ys + 0.3 * sg * xs * 0)); ty, tx = ys[k], xs[k]
    jy, jx = np.nonzero(jaw & (sg * da > 2.0)); d2 = (jy - ty) ** 2 + (jx - tx) ** 2; m_ = int(np.argmin(d2))
    gy, gx = jy[m_], jx[m_]
    tt = np.clip(((yy - ty) * (gy - ty) + (xx - tx) * (gx - tx)) / max(1.0, float((gy - ty) ** 2 + (gx - tx) ** 2)), 0, 1)
    cap = (yy - ty - tt * (gy - ty)) ** 2 + (xx - tx - tt * (gx - tx)) ** 2 <= (JW / 2 * PPM) ** 2
    D |= cap & box & ~patch
    joins[s] = {"tip_ab": [round(float(Acol[tx]), 2), round(float(Brow[ty]), 2)], "jaw_ab": [round(float(Acol[gx]), 2), round(float(Brow[gy]), 2)],
                "length_mm": round(float(np.sqrt(d2[m_])) / PPM, 2)}
info["joins"] = joins
D = ndi.gaussian_filter(np.pad(D, 40).astype(float), SMOOTH * PPM)[40:-40, 40:-40] > 0.5
D = clean(D & box & ~patch) & box & ~patch
D |= ndi.binary_closing(np.pad(D | patch, 20), structure=disk(LIPC))[20:-20, 20:-20] & box & ~patch   # no skin slivers between beard and lips
Msym_s = D & mz
info["moustache_final"] = {"L": stats(Msym_s & (da < 0), -1), "R": stats(Msym_s & (da > 0), 1)}
info["design_mm2_2d"] = {"all": round(float(D.sum()) / PPM ** 2, 2), "r1e_beard": round(float(beard.sum()) / PPM ** 2, 2),
                         "strands_clean": round(float(S2.sum()) / PPM ** 2, 2), "moustache": round(float(Msym_s.sum()) / PPM ** 2, 2)}
# ---- debug image
Hh = np.where(ok, g["h"], np.nan); Hf = np.where(np.isfinite(Hh), Hh, np.nanmin(Hh))
gy_, gx_ = np.gradient(Hf * PPM); sh = np.clip(0.75 + 0.25 * (-gx_ - gy_) / np.sqrt(1 + gx_ ** 2 + gy_ ** 2), 0, 1)
img = np.stack([sh * 200] * 3, -1).astype(np.uint8)
img[SMi] = (img[SMi] * np.array([0.55, 0.95, 0.95])).astype(np.uint8)
eD = D ^ ndi.binary_erosion(D, iterations=2); img[eD] = (20, 60, 230)
eP = patch ^ ndi.binary_erosion(patch, iterations=1); img[eP] = (255, 160, 0)
img[:, int(round(jm))] = (255, 0, 0)
Image.fromarray(img).save(HF / "check/g1_design.png")
# ---- cut
zone = ndi.binary_dilation(beard | D, iterations=px(0.4)) & box & ~patch
S = r.sdf(D, PPM)
vis = r.vis_faces(V, F, g, ZT=0.35, ndot=-0.2)
x, y = r.hmap.to_px(g, C); xi = np.clip(np.round(x).astype(int), 0, Wp - 1); yi = np.clip(np.round(y).astype(int), 0, Wp - 1)
inb = (x >= 0) & (y >= 0) & (x < Wp) & (y < Wp)
inz = inb & zone[yi, xi] & vis & np.isin(L, [r.SKIN, r.BLACK]) & (hh > -8)
vx = np.zeros(len(V), bool); vx[F[inz].ravel()] = True
z, fm, inz2, ncut = r.design_cut(z, S, g, inz, vx)
L2 = z["l"].astype(np.int64); Af = r.job.areas(z["v"].astype(float), z["f"].astype(np.int64))
tob = inz2 & np.isfinite(fm) & (fm < 0) & (L2 == r.SKIN); tos = inz2 & np.isfinite(fm) & (fm > 0) & (L2 == r.BLACK)
L2[tob] = r.BLACK; L2[tos] = r.SKIN; z["l"] = L2.astype(np.uint8)
if "protect" in z:
    P = z["protect"].astype(bool); P[tob | tos] = True; z["protect"] = P
info.update({"cut_faces": ncut, "faces": int(len(L2)), "skin_to_black_mm2": round(float(Af[tob].sum()), 2),
             "black_to_skin_mm2": round(float(Af[tos].sum()), 2)})
np.save(HF / "work/g1_D.npy", D)
np.savez(dst, **z); json.dump(info, open(HF / "work/g1.json", "w"), indent=1); print(json.dumps(info))
