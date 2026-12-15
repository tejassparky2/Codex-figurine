"""GAP fix (face_features put the bride's near eye ~1 mm under the sculpted opening: paint on the lower lid, eyeball
skin).  Designed eye on the SCULPTED opening, seen straight on (camera yaw 45 at the eye, 80 px/mm):
  opening = smooth almond through the clay corners / lid margins read off e1near_probe.jpg (grey clay, px below)
  iris    = ellipse on the sculpted iris (centre + size from the clay), clipped by the opening -> black
  lash    = constant band LASH mm above the upper lid margin, outer corner -> 0.92 of the way in, square ends,
            + the sculpted lash spikes at the outer corner (clay relief, C2b) -> black
  lower lid: nothing black (RULES 4.10).  Old eye paint in the window that is not in the design -> skin.
Per visible face: majority of its pixels.  usage: e2_neareye.py IN.npz OUT.npz"""
import sys, math, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, rv
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
SK, BK, WH = 0, 1, 2
P = np.array([9.0, -10.8, 91.2]); YAW, ELEV, HALF, PPM = 45.0, 0.0, 4.0, 80
LASH = 0.45
# clay read-off (px in the 640x640 probe, 80 px/mm): outer corner -> upper margin -> inner corner -> lower margin
UPPER = [(95, 235), (150, 203), (210, 197), (300, 232), (400, 295), (452, 352)]
LOWER = [(452, 352), (400, 358), (300, 360), (200, 362), (135, 352), (95, 318), (88, 280), (95, 235)]
IRIS = (217, 268, 62, 78)            # cx, cy, rx, ry (sculpted iris outline 52 x 67 px, + ~18 % to C3 size)
SPIKES = (0, 150, 215, 215)          # x0, y0, x1, y1 box of the sculpted outer lashes
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float32); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
c = V[F].mean(1); m = np.linalg.norm(c - P, axis=1) < 9; fidx = np.flatnonzero(m)
rm = -np.ones(len(V), np.int64); vs = np.unique(F[m]); rm[vs] = np.arange(len(vs))
lk = rv.Look(V[vs], rm[F[m]], L[m]); W = int(2 * HALF * PPM)
ids, cam = lk.ids(P, HALF, YAW, ELEV, W)
a = math.radians(YAW); d = np.array([math.sin(a), math.cos(a), 0.0])
dep = np.full(ids.shape, np.nan); ok = ids >= 0; dep[ok] = c[fidx][ids[ok]] @ d
fill = np.where(ok, dep, np.nanmean(dep)); rel = fill - ndi.gaussian_filter(fill, 0.25 * PPM)
def poly_mask(pts):
    im = Image.new("L", (W, W), 0); ImageDraw.Draw(im).polygon(pts, fill=1); return np.asarray(im).astype(bool)
def smooth(mk, s=0.06):
    sd = ndi.distance_transform_edt(~mk) - ndi.distance_transform_edt(mk)
    return ndi.gaussian_filter(sd, s * PPM) < 0
# densify the upper margin with a spline-ish interpolation so the almond is smooth
def dens(pts, n=200):
    p = np.array(pts, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; s = np.linspace(0, t[-1], n)
    return np.c_[np.interp(s, t, p[:, 0]), np.interp(s, t, p[:, 1])]
up = dens(UPPER); lo = dens(LOWER)
opening = smooth(poly_mask([tuple(q) for q in np.r_[up, lo]]), 0.08)
yy, xx = np.mgrid[:W, :W]
cx, cy, rx, ry = IRIS
iris = (((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1) & opening
# lash band: pixels within LASH of the upper margin polyline, on its outer (upper) side, outer corner -> 0.92 of the length
seg = up[: int(len(up) * 0.92)]
tr = cKDTree(seg); dd, ii = tr.query(np.c_[xx.ravel(), yy.ravel()]); dd = dd.reshape(W, W); ii = ii.reshape(W, W)
nrm = np.gradient(seg, axis=0); nrm = np.c_[nrm[:, 1], -nrm[:, 0]]; nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)   # left normal = up in image
side = ((xx - seg[ii, 0]) * nrm[ii, 0] + (yy - seg[ii, 1]) * nrm[ii, 1])
lash = (dd <= LASH * PPM) & (side >= -1) & ~opening & (ii > 0) & (ii < len(seg) - 1)
x0, y0, x1, y1 = SPIKES
spk = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1) & (rel < -0.03) & ok
spk = ndi.binary_opening(spk, iterations=2)
lab_, n_ = ndi.label(spk | lash); keep = np.unique(lab_[lash & (lab_ > 0)]); spk = np.isin(lab_, keep) & spk
lash = smooth(lash | spk, 0.04) & ~opening
des = np.full((W, W), SK, np.int64); des[opening] = WH; des[iris] = BK; des[lash] = BK
win = poly_mask([(30, 140), (520, 140), (520, 430), (30, 430)])
# per visible face: majority label of its pixels inside the window
sel = ok & win; fi = fidx[ids[sel]]; dl = des[sel]
cnt = np.zeros((len(F), 3)); np.add.at(cnt, (fi, dl), 1)
vis = cnt.sum(1) > 0
newl = cnt.argmax(1)
L0 = L.copy()
changed = vis & (newl != L) & (np.isin(L, [SK, BK, WH]))
L[changed] = newl[changed]
# hidden old eye paint near the window -> skin (faces within 0.6 mm of a visible window face, not visible themselves)
vis_i = np.flatnonzero(vis); dh, _ = cKDTree(c[vis_i]).query(c[fidx], distance_upper_bound=0.6)
hid = fidx[np.isfinite(dh)]; hid = hid[~vis[hid] & np.isin(L[hid], [BK, WH])]
# keep hidden faces inside the eyeball (behind visible white/black): only those whose nearest visible face is skin
_, nn = cKDTree(c[vis_i]).query(c[hid]); hid = hid[L[vis_i[nn]] == SK]; L[hid] = SK
A = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
prot = z.get("protect", np.zeros(len(F), bool)).astype(bool) | (vis & np.isin(newl, [BK, WH]))
z["l"] = L.astype(np.asarray(z["l"]).dtype); z["protect"] = prot
np.savez_compressed(sys.argv[2], **z)
info = {"white_mm2": round(float(A[vis & (L == WH)].sum()), 3), "black_mm2_in_window": round(float(A[vis & (L == BK)].sum()), 3),
        "changed_mm2": round(float(A[L != L0].sum()), 3), "hidden_to_skin_mm2": round(float(A[hid].sum()), 3),
        "opening_w_mm": round(float(np.ptp(np.nonzero(opening)[1]) / PPM), 2), "opening_h_mm": round(float(np.ptp(np.nonzero(opening)[0]) / PPM), 2)}
json.dump(info, open(sys.argv[2] + ".json", "w"), indent=1); print(info)
rgb = np.array([[222, 164, 133], [20, 20, 22], [244, 244, 244]], np.uint8)[des]
Image.fromarray(rgb).save(sys.argv[2].replace(".npz", "_design.png"))
