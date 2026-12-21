"""v12_vclean.py IN.npz OUT.npz [yaw ...] : last clean pass IN THE OWNER'S VIEWS (front, +-35): what he circles is what these views
show.  Per view (ortho, 60 px/mm, face box): the black mask of skin/black pixels is opened then closed by R mm (thin spikes, flecks,
skin slivers and skin wedges between black pieces go; shapes wider than 2R stay), white (eye whites, teeth) and every other colour
fixed; the cleaned edge is cut into the triangles (signed distance, blur 0.05 mm) in a 0.3 mm band round it; faces seen in the band
take the cleaned label (skin <-> black only).  Same tools as v12_paint (face_trace.cut_split)."""
import sys
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
import face_trace as FT
inp, out = sys.argv[1], sys.argv[2]
# the owner's pictures (quick_render) look from 7 deg above: clean in those views first, then the level front
VIEWS = [tuple(map(float, v.split(":"))) for v in sys.argv[3:]] or [(0.0, 7.0), (-35.0, 7.0), (35.0, 7.0), (-60.0, 7.0), (60.0, 7.0), (0.0, 0.0), (0.0, -15.0)]
R = 0.12; PPM = 60; BOX = (-56.0, -12.0, 100.0, 146.0)
z = dict(np.load(inp)); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
extra = {k: z[k] for k in z if k not in ("v", "f", "l")}; fa_keys = [k for k in extra if len(extra[k]) == len(F)]
SK, BK = 0, 1
# eyeballs (white + iris inside the traced opening) never change here
WD = Path(inp).parent; Cc0 = V[F].mean(1); eyeb = L == 2
for nm in ("R", "L"):
    m = np.load(WD / f"eyemask_{nm}.npz"); ppm_ = float(m["ppm"]); hw_ = float(m["hw"]); c_, s0, u0, d0 = m["c"], m["s"], m["u"], m["d"]; op = m["op"]
    rel = Cc0 - c_; x = (rel @ s0 + hw_) * ppm_ - 0.5; y = (hw_ - rel @ u0) * ppm_ - 0.5; t = rel @ d0
    inw = (x >= 0) & (x < op.shape[1] - 1) & (y >= 0) & (y < op.shape[0] - 1) & (np.linalg.norm(rel, axis=1) < 3.5); idx = np.flatnonzero(inw)
    eyeb[idx[op[np.round(y[idx]).astype(int), np.round(x[idx]).astype(int)]]] = True
extra["_eyeb"] = eyeb; fa_keys.append("_eyeb")
def disk(mm): r = max(1, int(round(mm * PPM))); return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
def sample(img, x, y):
    H, Wd = img.shape; x = np.clip(x, 0, Wd - 1.001); y = np.clip(y, 0, H - 1.001); x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx, fy = x - x0, y - y0
    return img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy
for yaw, elev in VIEWS:
    d = RD.view_dir(yaw, elev); dd_, s_, u_ = RD.basis(d)
    cen = np.array([(BOX[0] + BOX[1]) / 2, -35.0, (BOX[2] + BOX[3]) / 2]); hw = 26.0; hh = (BOX[3] - BOX[2]) / 2
    ids, fr = RD.ortho(RD.EmbreeIds(V, F), None, d, cen, hw, hh, PPM); ok = ids >= 0; f = np.clip(ids, 0, None); H, W = ids.shape
    xs = (np.arange(W) + 0.5) / PPM - hw; ys = hh - (np.arange(H) + 0.5) / PPM; gx, gy = np.meshgrid(xs, ys); P = cen + gx[..., None] * fr["s"] + gy[..., None] * fr["u"]
    T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0); den = nf @ fr["d"]; den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    dd = np.where(ok, ((T0 - P) * nf).sum(-1) / den, np.nan); dd = np.nan_to_num(dd, nan=np.nanmax(dd))
    lab = np.where(ok, L[f], -1); sb = np.isin(lab, [SK, BK]) & ~extra["_eyeb"][f]; B = lab == BK
    # the face only: hit points inside the box
    hit = P + dd[..., None] * fr["d"]; inb = (hit[..., 0] > BOX[0]) & (hit[..., 0] < BOX[1]) & (hit[..., 2] > BOX[2]) & (hit[..., 2] < BOX[3]) & ok
    B2 = cv2.morphologyEx(B.astype(np.uint8), cv2.MORPH_OPEN, disk(R)).astype(bool)
    B2 = cv2.morphologyEx(B2.astype(np.uint8), cv2.MORPH_CLOSE, disk(R)).astype(bool)
    B2 = np.where(sb & inb, B2, B)                                   # only skin/black pixels change
    edge = cv2.dilate(B2.astype(np.uint8), disk(0.3)).astype(bool) & cv2.dilate((~B2).astype(np.uint8), disk(0.3)).astype(bool)
    zone = edge & sb & inb
    fld_img = ndi.gaussian_filter((ndi.distance_transform_edt(~B2) - ndi.distance_transform_edt(B2)) / PPM, 0.05 * PPM)
    rel = V - cen; x = (rel @ fr["s"] + hw) * PPM - 0.5; y = (hh - rel @ fr["u"]) * PPM - 0.5; t = rel @ fr["d"]
    inw = (x >= 0) & (x < W - 1) & (y >= 0) & (y < H - 1); vis = np.zeros(len(V), bool)
    vis[inw] = (np.abs(t[inw] - sample(dd, x[inw], y[inw])) < 0.05) & (sample(zone.astype(float), x[inw], y[inw]) > 0.5)
    fld = np.full(len(V), np.nan); fld[vis] = sample(fld_img, x[vis], y[vis]); n0 = len(F)
    arrs = [L] + [extra[k] for k in fa_keys]; V, F, arrs, n = FT.cut_split(V, F, fld, arrs); L = arrs[0]; [extra.__setitem__(k, a_) for k, a_ in zip(fa_keys, arrs[1:])]
    Cc = V[F].mean(1); rel = Cc - cen; x = (rel @ fr["s"] + hw) * PPM - 0.5; y = (hh - rel @ fr["u"]) * PPM - 0.5; t = rel @ fr["d"]
    inw = (x >= 0) & (x < W - 1) & (y >= 0) & (y < H - 1); idx = np.flatnonzero(inw); xi, yi = np.round(x[idx]).astype(int), np.round(y[idx]).astype(int)
    seen = (np.abs(t[idx] - dd[yi, xi]) < 0.05) & zone[yi, xi] & np.isin(L[idx], [SK, BK]) & ~extra["_eyeb"][idx]; idx = idx[seen]
    new = np.where(sample(fld_img, x[idx], y[idx]) < 0, BK, SK).astype(np.int16); chg = new != L[idx]; L[idx] = new
    # depth twins: faces lying ON the seen surface outside the band (collapsed membrane blades, Tripo double skins) take the seen
    # cleaned label too, else the renderer / slicer shows whichever twin wins (black strokes at the lid crease)
    idx2 = np.flatnonzero(inw); xi, yi = np.round(x[idx2]).astype(int), np.round(y[idx2]).astype(int)
    on = (np.abs(t[idx2] - dd[yi, xi]) < 0.04) & sb[yi, xi] & inb[yi, xi] & ~zone[yi, xi] & np.isin(L[idx2], [SK, BK]) & ~extra["_eyeb"][idx2]
    idx2, xi, yi = idx2[on], xi[on], yi[on]; tw = np.where(B2[yi, xi], BK, SK).astype(np.int16); ntw = int((tw != L[idx2]).sum()); L[idx2] = tw
    print(f"yaw {yaw:+.0f} elev {elev:+.0f}: changed pixels {int((B2 != B).sum())} ({(B2 != B).sum() / PPM ** 2:.2f} mm2), cut {n} ({n0} -> {len(F)}), faces relabelled {int(chg.sum())}, depth twins {ntw}", flush=True)
extra.pop("_eyeb"); np.savez(out, v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), **extra)
