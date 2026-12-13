"""color_v8 g1: his viewer-left brow (face_trace eye_l SKIPPED: the frame bar covers the pad) = the designed eye_r brow
MIRRORED across his face midline in the head frame (RULES 4.3 symmetric design), smoothed (Gaussian, threshold 0.5),
cut conformingly (face_trace.cut_split on the signed distance, projected along his face normal) and painted black;
texture strokes left in that brow box (black, not his frame) -> skin.  view_sawtooth (check/saw) flagged 6 skin|black
slivers there.  His frame (s4 thickness mask) never changes.
usage: g1_brow_mirror.py in.npz out.npz   -> work/g1.json + renders/g1_masks.png"""
import sys, json
from pathlib import Path
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np, v8, cv2
from scipy import ndimage as ndi
from scipy.ndimage import map_coordinates
from face_trace import cut_split
from scipy.spatial import cKDTree

PPM, SIG = 50, 0.12
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
per = z["person"].astype(np.int64); prot = z["protect"].astype(bool)
# his frame mask: from s4 (glasses.npz face order) mapped by nearest centroid
g = np.load(H / "work/glasses.npz"); Gm = np.load(H / "work/glasses_glasses.npy")
gc = g["v"][g["f"]].mean(1)
c = V[F].mean(1)
d, j = cKDTree(gc[Gm]).query(c, k=1)
GL = (d < 0.03) & (L == v8.BLACK)
o, R, U, N, D = v8.frame("groom")
rel = c - o; u, v, n = rel @ R, rel @ U, rel @ N
UM = 0.0                                   # his frame origin = eye midpoint (MediaPipe irises) = face midline
box = (per == 0) & (np.abs(u) > 0.25) & (np.abs(u) < 0.98 * D) & (v > 0.12 * D) & (v < 0.66 * D) & (n > -0.5 * D)
src = box & (u > 0) & (L == v8.BLACK) & ~GL
A2 = lambda uu, vv: (np.round((vv_top - vv) * PPM).astype(int), np.round((uu + HU) * PPM).astype(int))
HU, vv_top, vv_bot = 1.0 * D, 0.7 * D, 0.08 * D
Wp, Hp = int(2 * HU * PPM), int((vv_top - vv_bot) * PPM)
img = np.zeros((Hp, Wp), np.uint8)
for f in np.flatnonzero(src):
    P = V[F[f]] - o
    pts = np.stack([((P @ R) + HU) * PPM, (vv_top - P @ U) * PPM], 1)
    cv2.fillPoly(img, [np.round(pts * 8).astype(np.int32)], 1, shift=3)
img = ndi.binary_closing(img, iterations=3)
lab_, nl = ndi.label(img)
if nl:
    sz = ndi.sum(np.ones_like(lab_), lab_, range(1, nl + 1)); img = lab_ == (1 + int(np.argmax(sz)))
mir = img[:, ::-1].copy()                  # u -> -u (UM = 0)
sm = ndi.gaussian_filter(mir.astype(float), SIG * PPM) > 0.5
sdf = (ndi.distance_transform_edt(~sm) - ndi.distance_transform_edt(sm)) / PPM
tgt = box & (u < 0)
vs = np.unique(F[tgt]); q = V[vs] - o
s = np.full(len(V), np.nan)
s[vs] = map_coordinates(sdf, [(vv_top - q @ U) * PPM, (q @ R + HU) * PPM], order=1, mode="nearest")
V, F, outa, ncut = cut_split(V, F, s, [L, per, prot, GL] + ([z["parent"].astype(np.int64)] if "parent" in z else []))
L, per, prot, GL = outa[0], outa[1].astype(np.int64), outa[2].astype(bool), outa[3].astype(bool)
if "parent" in z:
    z["parent"] = outa[4]
s = np.concatenate([s, np.zeros(len(V) - len(s))])
sf = np.where(np.isfinite(s[F]).all(1), s[F].mean(1), np.nan)
c = V[F].mean(1); rel = c - o; u, v, n = rel @ R, rel @ U, rel @ N
box = (per == 0) & (np.abs(u) > 0.25) & (np.abs(u) < 0.98 * D) & (v > 0.12 * D) & (v < 0.66 * D) & (n > -0.5 * D)
tgt = box & (u < 0) & np.isfinite(sf) & ~GL
ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2
newb = tgt & (sf < 0) & (L != v8.WHITE) & ~(prot & (v < 0.15 * D))
# r2 (04:50): never erase designed (protected) black = his lash top, and never erase black within 0.2 mm of the frame
# (GL misses some frame faces after the s2 contour split: erasing them notched the bridge corner).  r1 erased 0.158 mm2
# of lash top + notched the bridge: view_sawtooth 12 spots / 0.1487 mm2 (pre-g1) -> 19 / 0.2471 mm2.
from scipy.spatial import cKDTree as _T
_dgl = _T(c[GL]).query(c, distance_upper_bound=0.25)[0] if GL.any() else np.full(len(F), np.inf)
toskin = tgt & (sf >= 0) & (L == v8.BLACK) & ~prot & (_dgl > 0.2)
before = float(ar[tgt & (L == v8.BLACK)].sum())
L[toskin] = v8.SKIN; L[newb] = v8.BLACK; prot[newb] = True
# step 2: skin slivers SANDWICHED between his frame bar (below, <= 0.3 mm) and black above (brow/hair, <= 0.3 mm),
# narrower than 2 x RC (disc closing of the black map) -> black.  Corridor: |u| < 0.98 D, v 0.05..0.66 D, front faces.
RC, K = 0.15, int(0.30 * PPM)
strip = (per == 0) & (np.abs(u) < 0.98 * D) & (v > 0.05 * D) & (v < 0.66 * D) & (n > -0.5 * D)
def rast(mask):
    im = np.zeros((Hp, Wp), np.uint8)
    for f in np.flatnonzero(mask):
        P = V[F[f]] - o
        pts = np.stack([((P @ R) + HU) * PPM, (vv_top - P @ U) * PPM], 1)
        cv2.fillPoly(im, [np.round(pts * 8).astype(np.int32)], 1, shift=3)
    return im.astype(bool)
blk = rast(strip & (L == v8.BLACK)); glm = rast(strip & GL)
rr = int(RC * PPM); yy, xx = np.ogrid[-rr:rr + 1, -rr:rr + 1]; disk = xx * xx + yy * yy <= rr * rr
clo = ndi.binary_closing(blk, structure=disk)
below = np.zeros_like(glm); above = np.zeros_like(blk)
for t in range(1, K + 1):
    below[:-t] |= glm[t:]; above[t:] |= blk[:-t]
fillpx = clo & ~blk & below & above
fc = c[strip]; ii = np.round((vv_top - (fc - o) @ U) * PPM).astype(int); jj = np.round(((fc - o) @ R + HU) * PPM).astype(int)
okp = (ii >= 0) & (ii < Hp) & (jj >= 0) & (jj < Wp)
hit = np.zeros(strip.sum(), bool); hit[okp] = fillpx[ii[okp], jj[okp]]
fs = np.flatnonzero(strip)[hit]
fs = fs[(L[fs] == v8.SKIN) & ~(prot[fs] & (v[fs] < 0.15 * D))]
L[fs] = v8.BLACK
slv = float(ar[fs].sum()); print(f"sandwiched skin slivers -> black: {len(fs)} faces, {slv:.3f} mm2")
# step 3: the frame bar's top carries Tripo clay TEETH (grey close-up renders/g1_zoom_grey.png) that s4's thickness
# mask missed; skin on them reads as notches.  Skin faces within TEETH mm of his frame and ABOVE it (toward the brow)
# -> black.  Corridor = the same strip.
TEETH = float(__import__("os").environ.get("G1_TEETH", "0"))   # r2: 0.22 painted the teeth black -> serrated bar top (renders/g1_groom_top_teeth.png); off
glc = c[GL & strip]
if len(glc) and TEETH > 0:
    dd, jj2 = cKDTree(glc).query(c[strip], k=1)
    up = ((c[strip] - glc[jj2]) @ U) > -0.02
    ft = np.flatnonzero(strip)[(dd < TEETH) & up]
    ft = ft[(L[ft] == v8.SKIN) & ~(prot[ft] & (v[ft] < 0.15 * D))]
    L[ft] = v8.BLACK
else:
    ft = np.array([], int)
tth = float(ar[ft].sum()); print(f"skin on the frame-top teeth -> black: {len(ft)} faces, {tth:.3f} mm2")
rep = {"teeth_to_black_mm2": round(tth, 3), "slivers_to_black_mm2": round(slv, 3), "slivers_faces": int(len(fs)), "source_brow_2d_mm2": round(float(img.sum()) / PPM ** 2, 3), "mirrored_mm2_2d": round(float(sm.sum()) / PPM ** 2, 3),
       "cut_faces": int(ncut), "black_before_mm2": round(before, 3), "new_black_mm2": round(float(ar[newb].sum()), 3),
       "to_skin_mm2": round(float(ar[toskin].sum()), 3)}
print(rep)
vis = np.zeros((Hp, Wp, 3), np.uint8); vis[img] = (0, 0, 255); vis[sm] = vis[sm] // 2 + np.array([127, 127, 0], np.uint8)
cv2.imwrite(str(H / "renders/g1_masks.png"), vis)
z.update(v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), person=per.astype(np.int8), protect=prot)
np.savez(sys.argv[2], **z)
json.dump(rep, open(H / "work/g1.json", "w"), indent=1)
