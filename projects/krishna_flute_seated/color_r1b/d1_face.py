"""r1b d1: brows + beard/moustache by CLAY shape on color_r1/work/krishna_r1.npz -> work/d1.npz.
Face grid: head frame, centre (0,-3), half 15, 40 px/mm (hmap via tools/relief.py).
BROWS (r1 returned 0 mm2: s4 removed every BLACK pixel as "hair", and the s1 texture brows were already black):
  pad = relief (grey opening r 1.5 mm, ball 8) > BREL in the brow box, components touching the r1 brow paint;
  closing CL, fill holes, opening OP, largest per side, Gaussian SIG -> SDF.
BEARD + MOUSTACHE (C11): clay strand roughness R = gauss(|H - gauss(H,0.12)|, 0.22) > TR  OR r1 black, in the
  beard box (below the nose base, not the hand: depth > 1.5 mm in front of the mirrored face); closing, fill holes
  < HOLE mm2 (strand grooves) but keep the smooth chin/lip skin (clay: smooth), opening, components >= 3 mm2,
  Gaussian -> SDF.  Conforming cut (face_trace.cut_split, tmin 0.06) on visible faces; skin <-> black only."""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
from scipy import ndimage as ndi
from PIL import Image
E = lambda k, d: float(os.environ.get(k, d))  # noqa
BREL, CL, OP, SIG = E("BREL", 0.10), E("CL", 0.3), E("OP", 0.25), E("SIG", 0.15)
TR, BCL, BOP, BSIG, HOLE = E("TR", 0.035), E("BCL", 0.4), E("BOP", 0.35), E("BSIG", 0.3), E("HOLE", 1.5)
PPM = 40
z, V, F, L = r.load(r.R1 / "work/krishna_r1.npz")
c = V[F].mean(1); a, b, hh = r.abh(c)
keep = (np.abs(a) < 20) & (b > -22) & (b < 20) & (hh > -8)
rr = r.RL.relief(V, F, (0.0, -3.0), 15.0, PPM, rad=1.5, ball=8.0, keep=keep)
g = rr["g"]; fid = g["fid"]; ok = fid >= 0; A2, B2 = g["a"], g["b"]
rel = np.nan_to_num(rr["rel"], nan=0)
Lim = np.where(ok, L[np.maximum(fid, 0)], -1)
mr = dict(np.load(r.WB / "masks_raw.npz")); R = mr["R"]; hand = mr["hand"]
info = {}
# black components: hair = big black components (> 300 mm2)
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, str(r.R1 / "tools")); import meshops  # noqa
Af = r.job.areas(V, F); fa, fb, _ = meshops.face_adjacency(F, len(V))
bk = L == r.BLACK; s_ = bk[fa] & bk[fb]
nc, cp = connected_components(coo_matrix((np.ones(s_.sum()), (fa[s_], fb[s_])), shape=(len(F),) * 2), directed=False)
ca = np.bincount(cp, weights=Af * bk, minlength=nc)
hairf = bk & (ca[cp] > 300)
hair_px = ok & hairf[np.maximum(fid, 0)]
# ---------------- brows
targets = []
brow_t = np.zeros(A2.shape, bool)
for side, sg in (("R", -1), ("L", 1)):
    box = ok & (sg * A2 > 0.6) & (sg * A2 < 12.8) & (B2 > 1.8) & (B2 < 6.5) & ~hair_px
    paint = box & (Lim == r.BLACK)
    pad = box & (rel > BREL)
    lb, k = ndi.label(pad)
    hit = np.unique(lb[paint]); hit = hit[hit > 0]
    m = np.isin(lb, hit) | paint
    m = ndi.binary_closing(np.pad(m, 30), structure=r.disk(CL * PPM))[30:-30, 30:-30]
    m = ndi.binary_fill_holes(m)
    m = ndi.binary_opening(m, structure=r.disk(OP * PPM))
    lb, k = ndi.label(m)
    if k > 1:
        m = lb == 1 + int(np.argmax(ndi.sum(m, lb, range(1, k + 1))))
    m &= box | ndi.binary_dilation(paint, iterations=4)
    sm = ndi.gaussian_filter(m.astype(float), SIG * PPM) > 0.5
    brow_t |= sm
    info[f"brow_{side}_mm2"] = round(float(sm.sum()) / PPM ** 2, 2)
    info[f"brow_{side}_r1_mm2"] = round(float(paint.sum()) / PPM ** 2, 2)
browzone = ndi.binary_dilation(brow_t, iterations=int(0.8 * PPM)) & (B2 > 1.6) & ~hair_px
# ---------------- beard + moustache
mL = np.array(r.MI["mouth"]["left_uv"]) * r.SC; mR = np.array(r.MI["mouth"]["right_uv"]) * r.SC
bbox = ok & (B2 < -7.6) & ~hand
rough = R > TR
bt = bbox & (rough | (Lim == r.BLACK))
bt = ndi.binary_closing(np.pad(bt, 40), structure=r.disk(BCL * PPM))[40:-40, 40:-40]
# fill only SMALL holes (strand grooves); the smooth chin / lip skin stays
inv = bbox & ~bt; lb, k = ndi.label(inv)
if k:
    sz = ndi.sum(np.ones_like(lb), lb, range(1, k + 1)) / PPM ** 2
    small = np.zeros(k + 1, bool); small[1:] = sz < HOLE
    bt |= small[lb]
bt = ndi.binary_opening(bt, structure=r.disk(BOP * PPM))
lb, k = ndi.label(bt)
if k:
    sz = ndi.sum(np.ones_like(lb), lb, range(1, k + 1)) / PPM ** 2
    big = np.zeros(k + 1, bool); big[1:] = sz >= 3.0
    bt = big[lb]
beard_t = (ndi.gaussian_filter(bt.astype(float), BSIG * PPM) > 0.5) & bbox
info["beard_mm2"] = round(float(beard_t.sum()) / PPM ** 2, 2)
info["beard_r1_mm2"] = round(float((bbox & (Lim == r.BLACK)).sum()) / PPM ** 2, 2)
beardzone = ndi.binary_dilation(beard_t, iterations=int(0.8 * PPM)) & bbox & ~hair_px
target = brow_t | beard_t
zone = browzone | beardzone
S = r.sdf(target, PPM)
np.savez_compressed(r.WB / "d1_design.npz", target=target, zone=zone, brow=brow_t, beard=beard_t)
# debug image: r1 labels with the new outline
pal = np.array([[230, 186, 168], [20, 20, 22], [244, 244, 244], [212, 175, 55], [255, 204, 51], [0, 181, 27]], np.uint8)
dbg = np.full(A2.shape + (3,), 255, np.uint8); dbg[ok] = pal[np.clip(Lim[ok], 0, 5)]
edge = target ^ ndi.binary_erosion(target, iterations=2); dbg[edge] = (255, 0, 0)
ze = zone ^ ndi.binary_erosion(zone, iterations=2); dbg[ze] = (0, 120, 255)
Image.fromarray(dbg).save(r.CK / "d1_design.png")
# ---------------- cut + relabel
vis = r.vis_faces(V, F, g, ZT=0.35, ndot=-0.2)
x, y = r.hmap.to_px(g, c); xi = np.clip(np.round(x).astype(int), 0, g["W"] - 1); yi = np.clip(np.round(y).astype(int), 0, g["W"] - 1)
inz = zone[yi, xi] & vis & np.isin(L, [r.SKIN, r.BLACK]) & ~hairf
vx = np.zeros(len(V), bool); vx[F[inz].ravel()] = True
z, fm, inz2, ncut = r.design_cut(z, S, g, inz, vx)
L2 = z["l"].astype(np.int64)
V2 = z["v"].astype(float); F2 = z["f"].astype(np.int64); A2f = r.job.areas(V2, F2)
tob = inz2 & np.isfinite(fm) & (fm < 0) & (L2 == r.SKIN)
tos = inz2 & np.isfinite(fm) & (fm > 0) & (L2 == r.BLACK)
L2[tob] = r.BLACK; L2[tos] = r.SKIN
z["l"] = L2.astype(np.uint8)
if "protect" in z:
    P = z["protect"].astype(bool); P[tob | tos] = True; z["protect"] = P
info.update({"cut_faces": ncut, "faces": int(len(F2)), "skin_to_black_mm2": round(float(A2f[tob].sum()), 2),
             "black_to_skin_mm2": round(float(A2f[tos].sum()), 2)})
np.savez(r.WB / "d1.npz", **z)
json.dump(info, open(r.WB / "d1.json", "w"), indent=1); print(info)
