"""r1f f1 BEARD + MOUSTACHE TO THE ART (owner 2026-12-15 on r1e: "Please match krishna beard to art", "Beard like this not
full" (approved target color_r1e/renders/owner_beard_target_art.jpg), "Try to main both beard and mustache like art").
Head-frame grid (front), 40 px/mm.  Start: black = the SCULPTED strands (f0 strand map) inside the r1e beard, then each
piece is trimmed to the art's outline (art measured on the target: mouth width 330 px; moustache 50 px tall at the
sides, 35 px under the nose, parted ~18 px; goatee starts ~45 px under the lower lip; jaw band ~80 px):
  moustache = black from the upper-lip edge up to TM mm (art target: 45-55 px of a 350 px mouth = 1.6-1.95 mm; 2.0 = ~57 % of the 3.5 mm
              sculpt, 'reduce a little'), TM_C under the nose, parted PART mm under the nose (V gap), tips: down to TIP mm below the mouth corners
  goatee    = a GW mm strip (art) on the sculpted tuft's centre, GAP mm under the lower lip, down into the chin beard
              (flares FLARE mm at the join); the clay tuft is wider than the art: its sides turn skin
  chin/jaw  = strands within WJ (WJ_C at the chin centre) of the beard's OUTER edge (neck below / hair or the turned-away
              side beyond it), i.e. a band along the jaw up to the sideburns, kept GAPM mm from the moustache (the art's skin patch
              between each mouth corner and the jaw band); cheeks above it skin
  smooth    = Gaussian SM mm, pieces < MINA mm2 dropped, holes < MINA filled
cut = conforming cut along the design SDF (r.design_cut), skin <-> black both ways, only inside the beard zone; lips,
eyes, brows, hair outside the zone unchanged.
python f1_beard.py IN.npz STRANDMAP.npy OUT.npz   (env TM TM_C PART TIP GAP GW FLARE WJ WJ_C SM MINA HOLE)"""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
from pathlib import Path
import numpy as np, r
from scipy import ndimage as ndi
from PIL import Image
HF = Path(__file__).resolve().parent
E = lambda k, d: float(os.environ.get(k, d))  # noqa
PPM = 40
TM, TM_C, PART, TIP = E("TM", 2.0), E("TM_C", 1.5), E("PART", 0.7), E("TIP", 1.0)
GAP, GW, FLARE, WJ, WJ_C = E("GAP", 0.6), E("GW", 3.0), E("FLARE", 1.0), E("WJ", 3.0), E("WJ_C", 4.0)
HOLE, GAPM, JMIN = E("HOLE", 3.0), E("GAPM", 1.2), E("JMIN", 6.0)
SMOOTH, MINA = E("SM", 0.3), E("MINA", 0.3)
src, smp, dst = sys.argv[1], sys.argv[2], sys.argv[3]
z, V, F, L = r.load(src); SMf = np.load(smp)
assert len(SMf) == len(F)
C = V[F].mean(1); a, b, hh = r.abh(C)
keep = (np.abs(a) < 22) & (b > -30) & (b < 8) & (hh > -12)
g = r.hmap.grid(V, F, keep, r.O, r.EU, r.EV, r.EN, ab=(0.0, -9.0), half=17.0, ppm=PPM)
fid = g["fid"]; ok = fid >= 0; A2, B2 = g["a"], g["b"]; Wp = g["W"]
fi = np.maximum(fid, 0)
Lim = np.where(ok, L[fi], -1); SMi = ok & SMf[fi]
Acol = np.nanmean(np.where(np.isfinite(A2), A2, np.nan), 0); Brow = np.nanmean(np.where(np.isfinite(B2), B2, np.nan), 1)
px = lambda mm: max(1, int(round(mm * PPM)))  # noqa
mc = 0.5 * (np.array(r.MI["mouth"]["left_uv"]) + np.array(r.MI["mouth"]["right_uv"])) * r.SC
j0 = int(np.nanargmin(np.abs(Acol - mc[0]))); i0 = int(np.nanargmin(np.abs(Brow - (mc[1] - 1.0))))
lb, _ = ndi.label(Lim == r.SKIN); patch = lb == lb[i0, j0]          # lips (+ r1e band): stays skin
yy, xx = np.mgrid[:Wp, :Wp]
cols = np.flatnonzero(patch.any(0))
ca, cb = cols.min(), cols.max()                                        # mouth corner columns
ytop = np.full(Wp, -1); ybot = np.full(Wp, -1)
for j in cols:
    rr_ = np.flatnonzero(patch[:, j]); ytop[j] = rr_.min(); ybot[j] = rr_.max()
corner_row = int(np.mean([np.flatnonzero(patch[:, ca]).mean(), np.flatnonzero(patch[:, cb]).mean()]))
amid = float(Acol[int(np.argmin(ytop[ca:cb + 1] + 0)) + ca]) if False else float(mc[0])
jm = int(np.nanargmin(np.abs(Acol - amid)))
info = {"params": dict(TM=TM, TM_C=TM_C, PART=PART, TIP=TIP, GAP=GAP, GW=GW, FLARE=FLARE, WJ=WJ, WJ_C=WJ_C, SM=SMOOTH, MINA=MINA, HOLE=HOLE, GAPM=GAPM, JMIN=JMIN),
        "mouth_cols_mm": [round(float(Acol[ca]), 2), round(float(Acol[cb]), 2)], "mouth_mid_a": round(amid, 2)}
# r1e beard region (zone): black below the nose, inside the face box
nose_b = float(Brow[i0]) + 5.2
box = ok & (B2 < nose_b) & (np.abs(A2) < 16.5) & np.isfinite(B2)
beard = box & (Lim == r.BLACK)
lbB, nB = ndi.label(beard); szB = ndi.sum(beard, lbB, range(1, nB + 1))
beard = lbB == 1 + int(np.argmax(szB))                                  # the beard body (sideburn hair beyond the box)
bc = beard & SMi
bc = ndi.binary_closing(bc, structure=r.disk(px(0.3)), iterations=1) & beard
bc = ndi.binary_opening(bc, structure=r.disk(px(0.12)))
dl = ndi.distance_transform_edt(~patch) / PPM                         # distance to the lips (mm)
# ---- moustache: above the upper lip (rows above the lip top in the mouth columns, + the tips beside the corners)
above = np.zeros_like(bc)
for j in range(Wp):
    if ca <= j <= cb:
        above[:ytop[j], j] = True
side = ((xx < ca) | (xx > cb)) & (yy <= corner_row + px(TIP))
mzone = (above | side) & (dl <= TM + 0.6) & (yy < corner_row + px(TIP))
must = bc & mzone
da = np.abs(Acol[None, :] - amid) * np.ones((Wp, 1))
tmap = TM_C + (TM - TM_C) * np.clip((da - 0.5) / 2.0, 0, 1)            # thinner under the nose
moust = mzone & beard & (dl <= tmap)      # from the upper-lip edge (incl. the smooth upper-lip band under the sculpt)
part = (da < PART / 2 + 0.25 * np.clip(dl / TM, 0, 1)) & above          # V parting under the nose (wider at the top)
moust &= ~part
# ---- goatee tuft: strands under the lower lip near the middle
below = np.zeros_like(bc)
for j in range(Wp):
    if ca <= j <= cb:
        below[ybot[j] + 1:, j] = True
tz = below & (da < 3.2) & (dl > GAP) & (dl < 3.5)
tl, nt = ndi.label(bc & tz)
tuft = np.zeros_like(bc)
if nt:
    sz = ndi.sum(bc & tz, tl, range(1, nt + 1)); tuft = tl == 1 + int(np.argmax(sz))
# ---- chin + jaw band: distance from the beard's OUTER side
low = bc & ~mzone & ~tuft
colbot = np.where(beard.any(0), Wp - 1 - np.argmax(beard[::-1], 0), -1)
outer = np.zeros_like(bc)
for j in range(Wp):
    if colbot[j] >= 0:
        outer[colbot[j] + 1:, j] = True                                  # below the beard (neck, chest)
for i in range(Wp):
    rw = np.flatnonzero(beard[i])
    if len(rw):
        if Acol[rw.min()] < -9.0: outer[i, :rw.min()] = True            # beyond the beard on the turned sides
        if Acol[rw.max()] > 9.0: outer[i, rw.max() + 1:] = True
outer |= ~ok
do = ndi.distance_transform_edt(~outer) / PPM
wj = WJ + (WJ_C - WJ) * np.clip(1 - da / 5.0, 0, 1)
jaw = low & (do <= wj)
jaw &= ndi.distance_transform_edt(~moust) / PPM > GAPM     # skin patch between the moustache tip and the jaw band (art)
lj, nj = ndi.label(jaw); szj = ndi.sum(jaw, lj, range(1, nj + 1)) / PPM ** 2
jaw = np.isin(lj, 1 + np.flatnonzero(szj >= JMIN))                     # band crumbs cut off by the gap (hand side) -> skin
info["jaw_pieces_dropped_mm2"] = [round(float(x), 2) for x in szj[szj < JMIN]]
# goatee (art): a strip GW mm wide on the tuft centre, from GAP under the lower lip down into the chin beard, flaring
# by FLARE mm over its last 1.2 mm (the clay tuft is wider than the art's goatee: its sides turn skin)
tcen = amid
if tuft.any():
    tc = np.flatnonzero(tuft.any(0)); tcen = float(np.mean(Acol[tc]))
    info["tuft_clay"] = {"width_mm": round((tc.max() - tc.min()) / PPM, 2), "mm2": round(float(tuft.sum()) / PPM ** 2, 2), "centre_a": round(tcen, 2)}
dcen = np.abs(A2 - tcen)
jc = jaw & (dcen <= GW)
ctop = int(np.flatnonzero(jc.any(1)).min()) if jc.any() else Wp - 1          # chin beard top row near the centre
fl = np.clip(1 - (ctop - yy) / px(1.2), 0, 1)
strip = below & (dl > GAP) & (dcen <= GW / 2 + FLARE * fl) & (yy <= ctop + px(0.6)) & beard
tuft = np.zeros_like(bc)
info["goatee"] = {"GW": GW, "centre_a": round(tcen, 2), "chin_top_b": round(float(Brow[ctop]), 2)}
D = moust | tuft | strip | jaw
D = ndi.gaussian_filter(np.pad(D, 40).astype(float), SMOOTH * PPM)[40:-40, 40:-40] > 0.5
D &= box & ~patch
lbD, nD = ndi.label(D); szD = ndi.sum(D, lbD, range(1, nD + 1)) / PPM ** 2
D = np.isin(lbD, 1 + np.flatnonzero(szD >= MINA))
hl, nh = ndi.label(~D); szh = ndi.sum(~D, hl, range(1, nh + 1)) / PPM ** 2
D |= np.isin(hl, 1 + np.flatnonzero(szh < HOLE)) & box & ~patch
info["design_mm2_2d"] = {"moustache": round(float((D & mzone).sum()) / PPM ** 2, 2), "all": round(float(D.sum()) / PPM ** 2, 2),
                         "r1e_beard": round(float(beard.sum()) / PPM ** 2, 2), "strands_in_beard": round(float(bc.sum()) / PPM ** 2, 2)}
# ---- debug image: grey shading + strands cyan + design outline blue + r1e beard red
Hh = np.where(ok, g["h"], np.nan); Hf = np.where(np.isfinite(Hh), Hh, np.nanmin(Hh))
gy, gx = np.gradient(Hf * PPM); sh = np.clip(0.75 + 0.25 * (-gx - gy) / np.sqrt(1 + gx ** 2 + gy ** 2), 0, 1)
img = np.stack([sh * 200] * 3, -1).astype(np.uint8)
img[SMi] = (img[SMi] * np.array([0.55, 0.95, 0.95])).astype(np.uint8)
eD = D ^ ndi.binary_erosion(D, iterations=2); img[eD] = (20, 60, 230)
eB = beard ^ ndi.binary_erosion(beard, iterations=1); img[eB] = (230, 20, 20)
eP = patch ^ ndi.binary_erosion(patch, iterations=1); img[eP] = (255, 160, 0)
Image.fromarray(img[::-1, :] if False else img).save(HF / "check/f1_design.png")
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
# strand map carried to the new faces (cut children keep the parent's value through cut_split face arrays)
tob = inz2 & np.isfinite(fm) & (fm < 0) & (L2 == r.SKIN); tos = inz2 & np.isfinite(fm) & (fm > 0) & (L2 == r.BLACK)
L2[tob] = r.BLACK; L2[tos] = r.SKIN; z["l"] = L2.astype(np.uint8)
if "protect" in z:
    P = z["protect"].astype(bool); P[tob | tos] = True; z["protect"] = P
info.update({"cut_faces": ncut, "faces": int(len(L2)), "skin_to_black_mm2": round(float(Af[tob].sum()), 2),
             "black_to_skin_mm2": round(float(Af[tos].sum()), 2)})
np.savez(dst, **z); json.dump(info, open(HF / "work/f1.json", "w"), indent=1); print(json.dumps(info))
