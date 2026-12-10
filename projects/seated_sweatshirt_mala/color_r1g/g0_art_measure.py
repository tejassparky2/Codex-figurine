"""r1g g0: art brow + moustache proportions (art px -> eye widths).  Eye corners picked on work/g0_artcrop.png
(3x crop of art/bust_v2_matte_beige_v5.png at x 600.., y 300..).  Dark mask = luminance < THR in each box.
out: work/g0_art.json"""
import json, numpy as np
from pathlib import Path
from PIL import Image
from scipy import ndimage as ndi
HG = Path(__file__).resolve().parent
im = np.asarray(Image.open(HG.parent / "art/bust_v2_matte_beige_v5.png").convert("L"), float)
EYE = {"img_left": ((705, 393), (633, 368)), "img_right": ((765, 403), (840, 420))}   # (inner, outer) art px
MOUTH = ((660, 530), (767, 553))
ew = np.mean([np.hypot(*np.subtract(i, o)) for i, o in EYE.values()])
out = {"eye_width_px": round(float(ew), 1), "mouth_width_px": round(float(np.hypot(*np.subtract(*MOUTH))), 1)}
for nm, (x0, y0, x1, y1), thr in (("brow_img_left", (620, 320, 735, 370), 120), ("brow_img_right", (770, 360, 875, 400), 120),
                                  ("moustache", (630, 490, 800, 575), 110)):
    sub = im[y0:y1, x0:x1]; m = sub < thr
    m = ndi.binary_opening(m, iterations=1)
    lb, n = ndi.label(m)
    if n:
        sz = ndi.sum(m, lb, range(1, n + 1)); m = np.isin(lb, 1 + np.flatnonzero(sz >= 0.15 * sz.max()))
    cols = np.flatnonzero(m.any(0)); th = m.sum(0)[cols]
    ys = [np.flatnonzero(m[:, c]) for c in cols]
    q = len(cols)
    out[nm] = {"x_range_px": [int(x0 + cols[0]), int(x0 + cols[-1])], "length_px": int(cols[-1] - cols[0] + 1),
               "length_EW": round(float((cols[-1] - cols[0] + 1) / ew), 3),
               "thick_max_EW": round(float(np.percentile(th, 95) / ew), 3), "thick_median_EW": round(float(np.median(th) / ew), 3),
               "thick_by_fifth_EW": [round(float(np.median(th[k * q // 5:(k + 1) * q // 5]) / ew), 3) for k in range(5)],
               "area_EW2": round(float(m.sum() / ew ** 2), 3),
               "bottom_y_by_fifth_px": [int(y0 + np.median([y.max() for y in ys[k * q // 5:(k + 1) * q // 5]])) for k in range(5)]}
    Image.fromarray((m * 255).astype(np.uint8)).resize((m.shape[1] * 4, m.shape[0] * 4)).save(HG / f"work/g0_{nm}.png")
json.dump(out, open(HG / "work/g0_art.json", "w"), indent=1)
print(json.dumps(out, indent=1))
