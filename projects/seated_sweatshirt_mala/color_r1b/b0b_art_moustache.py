"""r1b step 0b: the art moustache as a band along its own PCA axis (art px), saved for the design (b1 moustache).
mask = Lab L < 47 and a* < 15 inside the box under the nose (lip line is reddish: excluded), closing 2 px, parts > 30 px.
Per 1 px bin along the axis: lower / upper edge (p up = image up).  out: work/art_moustache.json + overlay png."""
import json, numpy as np
from PIL import Image
from skimage.color import rgb2lab
from scipy import ndimage as ndi
from pathlib import Path
H = Path(__file__).resolve().parent
rgb = np.asarray(Image.open(H.parent / "art/bust_v2_matte_beige_v5.png").convert("RGB"))
lab = rgb2lab(rgb.astype(float) / 255)
x0, y0, x1, y1 = 628, 494, 800, 560
L_, a_ = lab[y0:y1, x0:x1, 0], lab[y0:y1, x0:x1, 1]
m = (L_ < 47) & (a_ < 15)
m = ndi.binary_closing(m, structure=np.ones((5, 5)))
lb, n = ndi.label(m); sz = ndi.sum(np.ones_like(lb), lb, range(1, n + 1))
m = np.isin(lb, 1 + np.flatnonzero(sz > 30)); m = ndi.binary_fill_holes(m)
ys, xs = np.nonzero(m); P = np.c_[xs + x0, ys + y0].astype(float); mu = P.mean(0)
U = np.linalg.svd(P - mu, full_matrices=False)[2]
if U[0][0] < 0: U[0] = -U[0]
if U[1][1] > 0: U[1] = -U[1]          # p up (image y decreasing)
t = (P - mu) @ U[0]; p = (P - mu) @ U[1]
b = np.round(t - t.min()).astype(int); nb = b.max() + 1
lo = np.full(nb, np.inf); hi = np.full(nb, -np.inf)
np.minimum.at(lo, b, p); np.maximum.at(hi, b, p)
ok = np.isfinite(lo); tt = np.arange(nb) + t.min()
lo = np.interp(tt, tt[ok], lo[ok]); hi = np.interp(tt, tt[ok], hi[ok])
out = {"mouth_w_px": 115.0, "box": [x0, y0, x1, y1], "mu": mu.tolist(), "U": U.tolist(), "t": tt.tolist(),
       "lo": lo.tolist(), "hi": hi.tolist(), "area_px": int(m.sum()), "length_px": int(nb),
       "width_med_px": float(np.median(hi - lo + 1)), "width_max_px": float((hi - lo + 1).max()),
       "angle_deg": float(np.degrees(np.arctan2(-U[0][1], U[0][0])))}
json.dump(out, open(H / "work/art_moustache.json", "w"))
ov = rgb[y0 - 20:y1 + 20, x0 - 20:x1 + 20].copy(); mm = np.zeros(ov.shape[:2], bool); mm[20:-20, 20:-20] = m
e = mm & ~ndi.binary_erosion(mm); ov[e] = [0, 255, 0]
Image.fromarray(ov).resize((ov.shape[1] * 4, ov.shape[0] * 4), Image.NEAREST).save(H / "work/art_moustache_mask.png")
print({k: out[k] for k in ("area_px", "length_px", "width_med_px", "width_max_px", "angle_deg")})
