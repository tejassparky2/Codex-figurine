"""r1h h1 MOUSTACHE TIPS FREE OF THE BEARD (owner 2026-12-15 on r1g: "For krishna remove that brard join to moustage").
On krishna_r1g.npz, front head-frame grid 40 px/mm.  Changes ONLY the two mouth-corner areas (|da| > CZ mm from the
midline, rows from CU mm above to 3.5 mm below the mouth-corner line):
  moustache = r1g black above the corner line + TIP mm below it, |da| < MW, the viewer-RIGHT half mirrored (as r1g),
              smoothed (Gaussian SM mm): both tips end at the same place just past the mouth corners
  beard     = r1g black outside that zone, minus everything within GAP mm of the moustache: a clear skin gap
  hidden    = faces the front grid cannot see, within 1.5 mm behind the front surface, inside the gap -> skin
python h1_gap.py IN.npz STRANDMAP.npy OUT.npz   (env TIP GAP MW MID SM CZ CU CB)"""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
from pathlib import Path
import numpy as np, r
from scipy import ndimage as ndi
from PIL import Image
HF = Path(__file__).resolve().parent
E = lambda k, d: float(os.environ.get(k, d))  # noqa
PPM = 40
TIP, GAP, MW, MID, SMOOTH, CZ = E("TIP", 0.5), E("GAP", 0.9), E("MW", 8.0), E("MID", 0.51), E("SM", 0.25), E("CZ", 4.0)
CU, CB = E("CU", 4.5), E("CB", -12.27)
src, smp, dst = sys.argv[1], sys.argv[2], sys.argv[3]
z, V, F, L = r.load(src); C = V[F].mean(1); a, b, hh = r.abh(C)
SMf = np.load(smp) if os.path.exists(smp) else None
keep = (np.abs(a) < 22) & (b > -30) & (b < 8) & (hh > -12)
g = r.hmap.grid(V, F, keep, r.O, r.EU, r.EV, r.EN, ab=(0.0, -9.0), half=17.0, ppm=PPM)
fid = g["fid"]; ok = fid >= 0; A2, B2 = g["a"], g["b"]; Wp = g["W"]; fi = np.maximum(fid, 0)
Lim = np.where(ok, L[fi], -1)
Acol = np.nanmean(np.where(np.isfinite(A2), A2, np.nan), 0); Brow = np.nanmean(np.where(np.isfinite(B2), B2, np.nan), 1)
dA = float(np.median(np.diff(Acol))); A0 = float(Acol[0]); ppa = 1 / dA
px = lambda mm: max(1, int(round(mm * PPM)))  # noqa
mc = 0.5 * (np.array(r.MI["mouth"]["left_uv"]) + np.array(r.MI["mouth"]["right_uv"])) * r.SC
j0 = int(np.nanargmin(np.abs(Acol - mc[0]))); i0 = int(np.nanargmin(np.abs(Brow - (mc[1] - 1.0))))
lb, _ = ndi.label(Lim == r.SKIN); patch = lb == lb[i0, j0]
yy, xx = np.mgrid[:Wp, :Wp]
cols = np.flatnonzero(patch.any(0)); ca, cb = cols.min(), cols.max()
rca = np.flatnonzero(patch[:, ca]).mean(); rcb = np.flatnonzero(patch[:, cb]).mean()
cline = np.full(xx.shape, float(np.nanargmin(np.abs(Brow - CB))))   # mouth-corner row: r1e lip corners b -12.37 / -12.17
# (the r1g skin patch now runs into the cheek patches, so its extreme columns are not the mouth corners)
nose_b = float(Brow[i0]) + 5.2
box = ok & (B2 < nose_b) & (np.abs(A2) < 16.5) & np.isfinite(B2)
Bk = box & (Lim == r.BLACK)
jm = (MID - A0) * ppa; da = (xx - jm) / ppa
def mirror(M):
    jj = np.clip(np.round(2 * jm - xx).astype(int), 0, Wp - 1); out = M[yy, jj]
    out[(2 * jm - xx < 0) | (2 * jm - xx > Wp - 1)] = False; return out
mz = (np.abs(da) < MW) & (yy < cline + px(TIP))
M0 = Bk & mz & (da > 0)
lm, nm = ndi.label(M0); szm = ndi.sum(M0, lm, range(1, nm + 1)) / PPM ** 2; M0 = np.isin(lm, 1 + np.flatnonzero(szm >= 3.0))
M = M0 | mirror(M0)
M = (ndi.gaussian_filter(np.pad(M, 40).astype(float), SMOOTH * PPM)[40:-40, 40:-40] > 0.5) & box & ~patch
Bd = Bk & ~mz
Bd &= ndi.distance_transform_edt(~M) / PPM > GAP
D = M | Bd
lab, n = ndi.label(D); sz = ndi.sum(D, lab, range(1, n + 1)) / PPM ** 2; D = np.isin(lab, 1 + np.flatnonzero(sz >= 1.5))
D = (ndi.gaussian_filter(np.pad(D, 40).astype(float), 0.15 * PPM)[40:-40, 40:-40] > 0.5) & box & ~patch
corner = (np.abs(da) > CZ) & (yy > cline - px(CU)) & (yy < cline + px(3.5))
D = np.where(corner, D, Bk)                                               # change ONLY the corner areas
gapm = corner & Bk & ~D
# gap width per side: shortest distance moustache -> beard in each corner area
info = {"params": dict(TIP=TIP, GAP=GAP, MW=MW, MID=MID, SM=SMOOTH, CZ=CZ, CU=CU, CB=CB)}
labD, _ = ndi.label(D)
mlab = np.unique(labD[D & mz & (np.abs(da) > 2.0) & (np.abs(da) < 4.0) & (yy < cline - px(1.0))]); mlab = mlab[mlab > 0]
Mf = np.isin(labD, mlab); Bf = D & ~Mf                                   # the moustache = its own connected pieces
info["moustache_separate_from_beard"] = bool(not (Mf & ndi.binary_dilation(Bf)).any())
for s, sg in (("L", -1), ("R", 1)):
    mt = Mf & (sg * da > 4.0); bt = Bf & (sg * da > 3.0)
    dB = ndi.distance_transform_edt(~bt) / PPM
    if mt.any():
        k_ = np.argmin(np.where(mt, dB, 1e9)); ky, kx = np.unravel_index(k_, mt.shape)
        info.setdefault("closest_point_ab", {})[s] = [round(float(Acol[kx]), 2), round(float(Brow[ky]), 2)]
    info[s] = {"gap_min_mm": round(float(dB[mt].min()), 2) if mt.any() else None,
               "tip_end_da_mm": round(float(np.max(np.abs(da[mt]))), 2) if mt.any() else None,
               "tip_bottom_below_corner_mm": round(float(np.max(yy[mt] - cline[mt])) / PPM, 2) if mt.any() else None,
               "removed_2d_mm2": round(float((gapm & (sg * da > 0)).sum()) / PPM ** 2, 2)}
# debug image
Hh = np.where(ok, g["h"], np.nan); Hf = np.where(np.isfinite(Hh), Hh, np.nanmin(Hh))
gy_, gx_ = np.gradient(Hf * PPM); sh = np.clip(0.75 + 0.25 * (-gx_ - gy_) / np.sqrt(1 + gx_ ** 2 + gy_ ** 2), 0, 1)
img = np.stack([sh * 220] * 3, -1).astype(np.uint8); img[D] = (img[D] * 0.25).astype(np.uint8); img[gapm] = (255, 140, 0)
Image.fromarray(img[500:1100, 200:1250]).save(HF / "check/h1_design.png")
# cut (corner areas only)
zone = ndi.binary_dilation(gapm | (D ^ Bk), iterations=px(0.4)) & corner & box & ~patch
S = r.sdf(D, PPM)
vis = r.vis_faces(V, F, g, ZT=0.35, ndot=-0.2)
x, y = r.hmap.to_px(g, C); xi = np.clip(np.round(x).astype(int), 0, Wp - 1); yi = np.clip(np.round(y).astype(int), 0, Wp - 1)
inb = (x >= 0) & (y >= 0) & (x < Wp) & (y < Wp)
inz = inb & zone[yi, xi] & vis & np.isin(L, [r.SKIN, r.BLACK]) & (hh > -8)
vx = np.zeros(len(V), bool); vx[F[inz].ravel()] = True
par = np.arange(len(F))
z["_par"] = par
z, fm, inz2, ncut = r.design_cut(z, S, g, inz, vx)
V2 = z["v"].astype(float); F2 = z["f"].astype(np.int64); L2 = z["l"].astype(np.int64); Af = r.job.areas(V2, F2)
tob = inz2 & np.isfinite(fm) & (fm < 0) & (L2 == r.SKIN); tos = inz2 & np.isfinite(fm) & (fm > 0) & (L2 == r.BLACK)
L2[tob] = r.BLACK; L2[tos] = r.SKIN
# hidden faces just behind the front surface inside the gap -> skin
C2 = V2[F2].mean(1); _, _, h2 = r.abh(C2); x2, y2 = r.hmap.to_px(g, C2)
xi2 = np.clip(np.round(x2).astype(int), 0, Wp - 1); yi2 = np.clip(np.round(y2).astype(int), 0, Wp - 1)
inb2 = (x2 >= 0) & (y2 >= 0) & (x2 < Wp) & (y2 < Wp)
gz = ndi.binary_dilation(gapm, iterations=px(0.1))
hid = inb2 & gz[yi2, xi2] & (L2 == r.BLACK) & (h2 > Hf[yi2, xi2] - 1.5) & (h2 > -8)
L2[hid] = r.SKIN
z["l"] = L2.astype(np.uint8)
if "protect" in z:
    P = z["protect"].astype(bool); P[tob | tos | hid] = True; z["protect"] = P
pr = z.pop("_par")
info.update({"cut_faces": ncut, "faces": int(len(L2)), "skin_to_black_mm2": round(float(Af[tob].sum()), 3),
             "black_to_skin_mm2": round(float(Af[tos].sum() + Af[hid].sum()), 3), "hidden_to_skin_mm2": round(float(Af[hid].sum()), 3)})
if SMf is not None and len(pr) == len(L2):
    sm2 = SMf[np.clip(pr, 0, len(SMf) - 1)]
    info["strands_to_skin_mm2"] = round(float(Af[(tos | hid) & sm2].sum()), 3)
np.savez(dst, **z); json.dump(info, open(HF / "work/h1.json", "w"), indent=1); print(json.dumps(info))
