"""r1e e2 BEARD (owner 2026-12-15 on r1d: "make beard like art", two circles on the skin lobes beside the goatee under
the moustache corners: in the art those areas are BEARD).  Copy of color_r1d/d1_beard.py with the lobe rule replaced:
  new skin = lips + a NARROW band of BAND mm under the fitted lower-lip bottom (constant width along the lip curve,
  art proportion), everything else in the old skin patch -> black (lobes gone, goatee joins the chin beard), Gaussian
  SMOOTH mm; skin -> black only (never black -> skin), lips whole.
r1d text:
r1d d1 BEARD round the mouth (fix row 1).  Finding (check/r1c_chin_clay.jpg): the r1c skin|beard edge already sits on
the clay's strand boundary; the skin lobes beside the goatee are SMOOTH clay (no beard sculpt), so the clay gives no
edge inside them.  The art has beard nearer the lips (lobes shallower, goatee a broad triangle).  So the lobes shrink
by a designed shape ("reduce a little, not literal": keep FRAC of the lobe depth), the lips stay skin:
  grid  = r1c c2 face grid (centre (0,-3), half 15, 40 px/mm, head frame)
  lips  = skin-patch pixels above the lower-lip bottom (lower lip = high-pass relief > 0, 1 mm Gaussian, its bottom
          row per column, quadratic fit) + 0.25 mm
  lobes = the rest of the skin patch round the mouth
  new skin lobe = lobe pixels with D_lip / (D_lip + D_beard) < FRAC  (one smooth iso-line between the lip and the
          beard, so the goatee widens and the lobes get shallower), Gaussian 0.35 mm
  cut   = conforming cut along the design SDF (r.design_cut) for faces in the lobe zone; skin -> black only there.
in work/d0.npz -> work/d1.npz"""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r
from scipy import ndimage as ndi
from PIL import Image
BAND = float(os.environ.get("BAND", "0.45")); SMOOTH = float(os.environ.get("SMOOTH", "0.30")); FRAC = None; PPM = 40
src, dst = sys.argv[1], sys.argv[2]
z, V, F, L = r.load(src)
c = V[F].mean(1); a, b, hh = r.abh(c)
keep = (np.abs(a) < 20) & (b > -22) & (b < 20) & (hh > -8)
rr = r.RL.relief(V, F, (0.0, -3.0), 15.0, PPM, rad=1.5, ball=8.0, keep=keep)
g = rr["g"]; fid = g["fid"]; ok = fid >= 0; A2, B2 = g["a"], g["b"]
rel = np.nan_to_num(rr["rel"], nan=0); hp = rel - ndi.gaussian_filter(rel, 1.0 * PPM)
Lim = np.where(ok, L[np.maximum(fid, 0)], -1)
mc = 0.5 * (np.array(r.MI["mouth"]["left_uv"]) + np.array(r.MI["mouth"]["right_uv"])) * r.SC
Bf = np.where(np.isfinite(B2), B2, 1e9)
j0 = int(np.nanargmin(np.abs(np.nanmean(np.where(ok, A2, np.nan), 0) - mc[0]))); i0 = int(np.argmin(np.abs(Bf[:, j0] - (mc[1] - 1.0))))
lb, _ = ndi.label(Lim == r.SKIN); patch = lb == lb[i0, j0]
yy, xx = np.mgrid[:patch.shape[0], :patch.shape[1]]
# lower lip: raised band in the patch below the mouth line; per column its bottom row
lipm = patch & (hp > 0.0) & (yy > i0 - int(1.5 * PPM))
lab, k = ndi.label(lipm); sz = ndi.sum(lipm, lab, range(1, k + 1)); lipm = lab == (1 + int(np.argmax(sz)))
cols = np.flatnonzero(lipm.any(0)); bot = np.array([np.flatnonzero(lipm[:, j]).max() for j in cols])
p = np.polyfit(cols, bot, 2)
pc = np.flatnonzero(patch.any(0)); lipbot = np.polyval(p, xx[0]) + 0.25 * PPM
lips = patch & (yy <= lipbot[None, :])
lobes = patch & ~lips
dl = ndi.distance_transform_edt(~lips); db = ndi.distance_transform_edt(patch)  # distance to the beard (outside patch)
keep_skin = lobes & (yy <= lipbot[None, :] + BAND * PPM)
skin_new = lips | keep_skin
skin_new = ndi.gaussian_filter(np.pad(skin_new, 40).astype(float), SMOOTH * PPM)[40:-40, 40:-40] > 0.5
skin_new &= patch          # never paint skin over old beard
skin_new |= lips           # lips stay whole
black_new = (Lim == r.BLACK) | (patch & ~skin_new)
info = {"BAND": BAND, "SMOOTH": SMOOTH, "patch_mm2": round(patch.sum() / PPM ** 2, 2), "lips_mm2": round(lips.sum() / PPM ** 2, 2),
        "lobes_mm2": round(lobes.sum() / PPM ** 2, 2), "lobes_new_mm2": round((skin_new & lobes).sum() / PPM ** 2, 2)}
zone = ndi.binary_dilation(lobes, iterations=int(0.5 * PPM)) & ~ndi.binary_erosion(lips, iterations=2)
pal = np.array([[230, 186, 168], [20, 20, 22], [244, 244, 244], [212, 175, 55], [255, 204, 51], [0, 181, 27]], np.uint8)
dbg = np.full(A2.shape + (3,), 255, np.uint8); dbg[ok] = pal[np.clip(Lim[ok], 0, 5)]
e = black_new ^ ndi.binary_erosion(black_new, iterations=2); dbg[e & zone] = (255, 0, 0)
e2 = lips ^ ndi.binary_erosion(lips, iterations=1); dbg[e2] = (0, 120, 255)
Image.fromarray(dbg[i0 - 280:i0 + 240, j0 - 330:j0 + 330]).save(os.environ.get("DES", "check/e2_design.png"))
S = r.sdf(black_new, PPM)
vis = r.vis_faces(V, F, g, ZT=0.35, ndot=-0.2)
x, y = r.hmap.to_px(g, c); xi = np.clip(np.round(x).astype(int), 0, g["W"] - 1); yi = np.clip(np.round(y).astype(int), 0, g["W"] - 1)
inb = (x >= 0) & (y >= 0) & (x < g["W"]) & (y < g["W"])
inz = inb & zone[yi, xi] & vis & np.isin(L, [r.SKIN, r.BLACK]) & (hh > -6)
vx = np.zeros(len(V), bool); vx[F[inz].ravel()] = True
z, fm, inz2, ncut = r.design_cut(z, S, g, inz, vx)
L2 = z["l"].astype(np.int64); A2f = r.job.areas(z["v"].astype(float), z["f"].astype(np.int64))
tob = inz2 & np.isfinite(fm) & (fm < 0) & (L2 == r.SKIN); tos = np.zeros_like(tob)          # r1e: skin -> black only
L2[tob] = r.BLACK; L2[tos] = r.SKIN; z["l"] = L2.astype(np.uint8)
if "protect" in z:
    P = z["protect"].astype(bool); P[tob | tos] = True; z["protect"] = P
info.update({"cut_faces": ncut, "faces": int(len(L2)), "skin_to_black_mm2": round(float(A2f[tob].sum()), 2),
             "black_to_skin_mm2": round(float(A2f[tos].sum()), 2)})
np.savez(dst, **z); json.dump(info, open(os.environ.get("JS", "work/e2.json"), "w"), indent=1); print(json.dumps(info))
