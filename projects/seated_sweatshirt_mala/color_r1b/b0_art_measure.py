"""r1b step 0: measure the art brows / moustache / eyes in px (v5 art), ratios to the eye width / mouth width.
Dark = Lab L < THR inside hand boxes (art px, 1254 px art). Width = perpendicular extent per 1 px bin along the PCA axis."""
import json, numpy as np
from PIL import Image
from skimage.color import rgb2lab
from scipy import ndimage as ndi
from pathlib import Path
H = Path(__file__).resolve().parent
im = np.asarray(Image.open(H.parent / "art/bust_v2_matte_beige_v5.png").convert("RGB")).astype(float) / 255
lab = rgb2lab(im)
def band(box, thr):
    x0, y0, x1, y1 = box
    sub = lab[y0:y1, x0:x1, 0]
    m = sub < thr
    lb, n = ndi.label(m); m = lb == 1 + int(np.argmax(ndi.sum(np.ones_like(lb), lb, range(1, n + 1))))
    ys, xs = np.nonzero(m); P = np.c_[xs, ys].astype(float); mu = P.mean(0)
    U = np.linalg.svd(P - mu, full_matrices=False)[2]
    t = (P - mu) @ U[0]; p = (P - mu) @ U[1]
    bins = np.round(t - t.min()).astype(int); nb = bins.max() + 1
    lo = np.full(nb, np.inf); hi = np.full(nb, -np.inf)
    np.minimum.at(lo, bins, p); np.maximum.at(hi, bins, p)
    w = hi - lo + 1
    prof = [round(float(np.median(w[int(i * nb / 10):int((i + 1) * nb / 10)])), 1) for i in range(10)]
    return {"length_px": int(nb), "width_med_px": round(float(np.median(w)), 1), "width_max_px": round(float(w.max()), 1),
            "width_p90_px": round(float(np.percentile(w, 90)), 1), "profile10_px": prof, "area_px": int(m.sum())}
out = {}
# boxes in art px (crop origin 600,280; the sheet was 3x)
for nm, box, thr in (("brow_imgL", (620, 320, 735, 370), 45), ("brow_imgR", (770, 360, 870, 400), 45),
                     ("moustache", (635, 490, 790, 545), 45)):
    for t in (thr - 5, thr, thr + 5):
        out[f"{nm}_L{t}"] = band(box, t)
# eye widths: dark+white almond hard; use the art eye corners read from the sheet (3x crop): left eye x 130-300,
# right eye x 520-715  -> px
out["eye_w_px"] = {"imgL": round((300 - 130) / 3, 1), "imgR": round((715 - 520) / 3, 1)}
out["mouth_w_px"] = round((520 - 175) / 3, 1)
json.dump(out, open(H / "work/art_measure.json", "w"), indent=1)
print(json.dumps(out, indent=1))
