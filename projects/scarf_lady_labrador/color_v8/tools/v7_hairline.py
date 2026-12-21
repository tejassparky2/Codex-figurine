"""v7_hairline.py IN.npz OUT.npz [--dbg DIR] : hairline = the foot of the sculpted hair mass (FACE_LESSONS: hairline = the outer edge of the
strands; clay decides every edge).  The texture painted black far down onto smooth forehead clay.  Front view (yaw 0), 80 px/mm:
forehead = flood from a forehead seed over smooth clay (|relief| < SMOOTH_T, relief = depth minus a 0.25 mm blur), holes filled, closed
0.3 mm so the thin carved strand lines on the forehead stay skin (solid hair, no wisps: RULES 3.3).  Black faces in the flood -> skin;
skin faces above the brows that are NOT in the flood and sit on raised hair clay (relief(1 mm blur) > 0.05) -> black."""
import sys, argparse, json
from pathlib import Path
import numpy as np, cv2
from scipy import ndimage as ndi
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--dbg")
ap.add_argument("--smooth_t", type=float, default=0.035); ap.add_argument("--seed", default="-33,129.5")
ap.add_argument("--box", default="-44,-20,124.5,141")
a = ap.parse_args()
z = np.load(a.inp); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16).copy()
E = RD.EmbreeIds(V, F)
PPM = 80
def px(mm): return max(1, int(round(mm * PPM)))
def disk(r): k = 2 * r + 1; return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
x0, x1, z0, z1 = map(float, a.box.split(",")); c = np.array([(x0 + x1) / 2, -45, (z0 + z1) / 2]); hw, hh = (x1 - x0) / 2, (z1 - z0) / 2
ids, fr = RD.ortho(E, None, RD.view_dir(0, 0), c, hw, hh, PPM)
ok = ids >= 0; f = np.clip(ids, 0, None); H, W = ids.shape
xs = (np.arange(W) + 0.5) / PPM - hw; ys = hh - (np.arange(H) + 0.5) / PPM; gx, gy = np.meshgrid(xs, ys)
P = c + gx[..., None] * fr["s"] + gy[..., None] * fr["u"]
T0 = V[F[f, 0]]; nf = np.cross(V[F[f, 1]] - T0, V[F[f, 2]] - T0); den = nf @ fr["d"]; den = np.where(np.abs(den) < 1e-12, 1e-12, den)
dd = np.where(ok, ((T0 - P) * nf).sum(-1) / den, np.nan); dd = np.nan_to_num(dd, nan=np.nanmax(dd))
relS = -(dd - ndi.gaussian_filter(dd, 0.25 * PPM)); relB = -(dd - ndi.gaussian_filter(dd, 1.0 * PPM))
sx, sz = map(float, a.seed.split(",")); si = int(round((hh - (sz - c[2])) * PPM)); sj = int(round((sx - c[0] + hw) * PPM))
lab_im = L[f]
smooth = (np.abs(relS) < a.smooth_t) & ok & (lab_im != 2)           # never flood into eye whites
lab, _ = ndi.label(smooth); fore = lab == lab[si, sj]
fore = cv2.morphologyEx(fore.astype(np.uint8), cv2.MORPH_CLOSE, disk(px(0.3))).astype(bool)
fore = ndi.binary_fill_holes(fore)
# hair clay that is painted skin: above the brows (z > 128), not forehead, raised
zz = P[..., 2]
hairclay = ok & ~fore & (relB > 0.05) & (zz > 128.0)
# only pieces that touch the painted hair mass (black, z > 131): no new blobs beside the brows
hb = cv2.dilate(((lab_im == 1) & ok & (zz > 131.0)).astype(np.uint8), disk(px(0.1))).astype(bool)
lab3, n3 = ndi.label(hairclay); keep = np.unique(lab3[hb & hairclay]); hairclay = np.isin(lab3, keep[keep > 0])
lab_px = np.full(ids.shape, -1, np.int16); lab_px[fore] = 0; lab_px[hairclay] = 1
sel = ok & (lab_px >= 0); cnt = np.zeros((len(F), 2), np.int32); np.add.at(cnt, (ids[sel], lab_px[sel]), 1)
hit = cnt.sum(1) > 0; new = cnt.argmax(1)
b2s = hit & (L == 1) & (new == 0); s2b = hit & (L == 0) & (new == 1)
L[b2s] = 0; L[s2b] = 1
print(json.dumps(dict(black_to_skin=int(b2s.sum()), skin_to_black=int(s2b.sum()), forehead_mm2=round(fore.sum() / PPM / PPM, 1))))
if a.dbg:
    im = cv2.applyColorMap(np.clip((relS + 0.12) / 0.24 * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_JET)[..., ::-1].astype(float)
    ov = im.copy(); ov[fore] = 0.4 * ov[fore] + 0.6 * np.array([230, 186, 168]); ov[hairclay] = [20, 20, 20]
    cv2.imwrite(str(Path(a.dbg) / "v7_hair.jpg"), np.concatenate([im, ov], 1)[..., ::-1].astype(np.uint8))
np.savez(a.out, **{k: z[k] for k in z.files if k != "l"}, l=L)
