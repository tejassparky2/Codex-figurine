"""r1c c2: brows tapered + goatee rounded + beard edge smoothed, on the r1b designs (color_r1b/work/d1_design.npz, face
grid centre (0,-3), half 15, 40 px/mm; row 0 = top, column = a).
BROWS: keep the pad from the inner end to TAPER0 of its length; beyond, a band round the pad's CREST line (per-column
  relief maximum, quadratic fit) whose width falls linearly from the pad's width to TAIL mm at the outer tip.
  Relabel with relaxed visibility (ZT 0.6, n.EN > -0.45) so crest / grazing faces (r1b ragged bits at +-35 and the
  dark fleck at the inner end) follow the design.
GOATEE: the central chin piece under the lower lip (r1b: a tuft blob with a neck) -> convex hull of that piece from its
  top row down to the jaw band, closed 0.8 mm and smoothed 0.3 mm: a rounded goatee joined to the jaw.
BEARD EDGE: closing + opening 0.6 mm and Gaussian 0.35 mm on the whole beard (cheek edges, edge near the ear).
in work/c1.npz -> work/c2.npz"""
import sys, os, json
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import numpy as np, r
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull
from matplotlib.path import Path as MPath
from PIL import Image
E = lambda k, d: float(os.environ.get(k, d))  # noqa
TAPER0, TAIL = E("TAPER0", 0.6), E("TAIL", 0.5)
PPM = 40
d1 = np.load(r.B1 / "d1_design.npz"); brow0 = d1["brow"]; beard0 = d1["beard"]
z, V, F, L = r.load(r.WB / "c1.npz")
c = V[F].mean(1); a, b, hh = r.abh(c)
keep = (np.abs(a) < 20) & (b > -22) & (b < 20) & (hh > -8)
rr = r.RL.relief(V, F, (0.0, -3.0), 15.0, PPM, rad=1.5, ball=8.0, keep=keep)
g = rr["g"]; fid = g["fid"]; ok = fid >= 0; A2, B2 = g["a"], g["b"]
rel = np.nan_to_num(rr["rel"], nan=0)
Lim = np.where(ok, L[np.maximum(fid, 0)], -1)
info = {}
yy, xx = np.mgrid[:brow0.shape[0], :brow0.shape[1]]
# ---------------- brows
brow = np.zeros_like(brow0)
lb, k = ndi.label(brow0)
for i in range(1, k + 1):
    m = lb == i
    cols = np.flatnonzero(m.any(0)); x0, x1 = cols.min(), cols.max()
    ac = float(A2[0, cols].mean()); inner_left = ac > 0          # brow right of centre: inner end = left (small a)
    f = (xx[0] - x0) / max(x1 - x0, 1); f = f if inner_left else 1 - f    # 0 inner -> 1 outer per column
    top = np.where(m.any(0), np.argmax(m, 0), -1); bot = np.where(m.any(0), m.shape[0] - 1 - np.argmax(m[::-1], 0), -1)
    crest = np.array([np.argmax(np.where(m[:, j], rel[:, j], -1e9)) if m[:, j].any() else -1 for j in range(m.shape[1])], float)
    w0 = (bot - top + 1).astype(float)
    sel = (f >= TAPER0 - 0.15) & (top >= 0)
    # r1c try 1 = crest line, TAPER0 0.5, TAIL 0.35: at yaw +35 / +60 the thin band crossed the pad's sculpted strands
    # (black streaks between skin-coloured strands = ragged).  try 2 (CENTRE=mid): the pad's mid line, milder taper.
    ln = crest if os.environ.get("CENTRE", "mid") == "crest" else 0.5 * (top + bot)
    p = np.polyfit(xx[0][sel], ln[sel], 2); cr = np.polyval(p, xx[0])
    # keep the crest inside the pad
    cr = np.clip(cr, top + 0.5 * TAIL * PPM, bot - 0.5 * TAIL * PPM)
    s = np.clip((f - TAPER0) / (1 - TAPER0), 0, 1)
    wn = w0 * (1 - s) + TAIL * PPM * s
    # outer part: band of width wn round the crest, joined smoothly to the full pad at TAPER0
    band = (np.abs(yy - cr[None, :]) <= wn[None, :] / 2) & (top[None, :] >= 0)
    newm = np.where((f < TAPER0)[None, :], m, band & ndi.binary_dilation(m, iterations=2))
    newm = ndi.gaussian_filter(newm.astype(float), 0.12 * PPM) > 0.5
    brow |= newm
    nm = "R" if ac < 0 else "L"
    info[f"brow_{nm}"] = {"r1b_mm2": round(float(m.sum()) / PPM ** 2, 2), "r1c_mm2": round(float(newm.sum()) / PPM ** 2, 2),
                          "len_mm": round(float(x1 - x0) / PPM, 2), "tip_width_mm": TAIL}
# ---------------- goatee + beard edge
bd = beard0.copy()
mc = 0.5 * (np.array(r.MI["mouth"]["left_uv"]) * r.SC + np.array(r.MI["mouth"]["right_uv"]) * r.SC)
box = (np.abs(A2 - mc[0]) < 3.4) & (B2 < mc[1] - 1.8) & (B2 > mc[1] - 6.5)
# the goatee = beard pixels in the box not connected to the moustache within the box
lbb, kb = ndi.label(bd & box)
moust_row = (B2 > mc[1] - 0.6)
gt = np.zeros_like(bd)
for i in range(1, kb + 1):
    pc = lbb == i
    if not (pc & moust_row).any(): gt |= pc
info["goatee_r1b_mm2"] = round(float(gt.sum()) / PPM ** 2, 2)
if gt.any():
    rows = np.flatnonzero(gt.any(1)); r0 = rows.min()
    # extend down to the jaw band: every beard pixel of the box at/below the goatee's widest row
    pts = np.argwhere(gt | (bd & box & (yy >= rows[len(rows) // 2])))
    hull = ConvexHull(pts[:, ::-1])
    poly = MPath(pts[hull.vertices][:, ::-1])
    inside = poly.contains_points(np.stack([xx.ravel(), yy.ravel()], 1)).reshape(bd.shape)
    gn = ndi.binary_closing(np.pad(inside, 40), structure=r.disk(0.8 * PPM))[40:-40, 40:-40]
    gn = ndi.gaussian_filter(gn.astype(float), 0.3 * PPM) > 0.5
    bd |= gn & (yy >= r0)
    info["goatee_r1c_mm2"] = round(float(gn.sum()) / PPM ** 2, 2)
bd = ndi.binary_closing(np.pad(bd, 40), structure=r.disk(0.6 * PPM))[40:-40, 40:-40]
bd = ndi.binary_opening(bd, structure=r.disk(0.6 * PPM))
bd = (ndi.gaussian_filter(bd.astype(float), 0.35 * PPM) > 0.5) & (B2 < -7.6)
info["beard_r1b_mm2"] = round(float(beard0.sum()) / PPM ** 2, 2); info["beard_r1c_mm2"] = round(float(bd.sum()) / PPM ** 2, 2)
# hair (big black pieces) stays
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import meshops
Af = r.job.areas(V, F); fa, fb, _ = meshops.face_adjacency(F, len(V))
bk = L == r.BLACK; s_ = bk[fa] & bk[fb]
nc, cp = connected_components(coo_matrix((np.ones(s_.sum()), (fa[s_], fb[s_])), shape=(len(F),) * 2), directed=False)
ca = np.bincount(cp, weights=Af * bk, minlength=nc); hairf = bk & (ca[cp] > 300)
hair_px = ok & hairf[np.maximum(fid, 0)]
target = brow | bd
zb = ndi.binary_dilation(brow | brow0, iterations=int(0.8 * PPM)) & (B2 > 1.6) & ~hair_px
zd = ndi.binary_dilation(bd | beard0, iterations=int(0.8 * PPM)) & (B2 < -7.6) & ~hair_px
np.savez_compressed(r.WB / "c2_design.npz", brow=brow, beard=bd, zb=zb, zd=zd)
pal = np.array([[230, 186, 168], [20, 20, 22], [244, 244, 244], [212, 175, 55], [255, 204, 51], [0, 181, 27]], np.uint8)
dbg = np.full(A2.shape + (3,), 255, np.uint8); dbg[ok] = pal[np.clip(Lim[ok], 0, 5)]
for msk, col in ((target, (255, 0, 0)), (brow0 | beard0, (0, 120, 255))):
    e = msk ^ ndi.binary_erosion(msk, iterations=2); dbg[e] = col
Image.fromarray(dbg).save(r.CK / "c2_design.png")
S = r.sdf(target, PPM)
vis_b = r.vis_faces(V, F, g, ZT=0.6, ndot=-0.45); vis_d = r.vis_faces(V, F, g, ZT=0.35, ndot=-0.2)
x, y = r.hmap.to_px(g, c); xi = np.clip(np.round(x).astype(int), 0, g["W"] - 1); yi = np.clip(np.round(y).astype(int), 0, g["W"] - 1)
inb = (x >= 0) & (y >= 0) & (x < g["W"]) & (y < g["W"])
inz = inb & ((zb[yi, xi] & vis_b) | (zd[yi, xi] & vis_d)) & np.isin(L, [r.SKIN, r.BLACK]) & ~hairf
vx = np.zeros(len(V), bool); vx[F[inz].ravel()] = True
z, fm, inz2, ncut = r.design_cut(z, S, g, inz, vx)
L2 = z["l"].astype(np.int64); V2 = z["v"].astype(float); F2 = z["f"].astype(np.int64); A2f = r.job.areas(V2, F2)
tob = inz2 & np.isfinite(fm) & (fm < 0) & (L2 == r.SKIN); tos = inz2 & np.isfinite(fm) & (fm > 0) & (L2 == r.BLACK)
L2[tob] = r.BLACK; L2[tos] = r.SKIN; z["l"] = L2.astype(np.uint8)
if "protect" in z:
    P = z["protect"].astype(bool); P[tob | tos] = True; z["protect"] = P
info.update({"cut_faces": ncut, "faces": int(len(F2)), "skin_to_black_mm2": round(float(A2f[tob].sum()), 2),
             "black_to_skin_mm2": round(float(A2f[tos].sum()), 2)})
np.savez(r.WB / "c2.npz", **z); json.dump(info, open(r.WB / "c2.json", "w"), indent=1); print(json.dumps(info))
