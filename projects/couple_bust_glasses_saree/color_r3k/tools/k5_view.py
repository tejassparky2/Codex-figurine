"""k5_view.py IN.npz SPEC.json OUT.png [zoom]: labels in the spec camera with a 0.5 mm grid (no design lines)."""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
import beard_outline as BO
z = np.load(sys.argv[1]); spec = json.load(open(sys.argv[2])); Z = float(sys.argv[4]) if len(sys.argv) > 4 else 2.0
cam, window, ppm = spec["camera"], spec["window"], spec["ppm"]
o, R, U, N = (np.asarray(cam[k], float) for k in ("origin", "right", "up", "normal"))
V = z["v"].astype(float); F = z["f"].astype(np.int64); C = V[F].mean(1); u = (C - o) @ R; v = (C - o) @ U
sel = np.flatnonzero((u > window[0] - 1) & (u < window[1] + 1) & (v > window[2] - 1) & (v < window[3] + 1) & ((C - o) @ N > -6))
hm, ids = BO.raster(V, F[sel], cam, window, ppm); ok = ids >= 0
pal = np.array([(230, 186, 168), (25, 25, 25), (250, 250, 250), (141, 73, 49), (133, 76, 131), (214, 120, 66), (239, 193, 58), (187, 29, 17)], np.uint8)
img = np.full(ids.shape + (3,), 200, np.uint8); img[ok] = pal[z["l"][sel[ids[ok]]]]
im = Image.fromarray(img).resize((int(img.shape[1] * Z), int(img.shape[0] * Z)), Image.NEAREST); dr = ImageDraw.Draw(im)
for xm in np.arange(np.ceil(window[0] * 2) / 2, window[1], 0.5):
    j = (xm - window[0]) * ppm * Z; dr.line([j, 0, j, 12], fill=(255, 0, 0)); dr.text((j + 2, 12), "%.1f" % xm, fill=(255, 0, 0))
for ym in np.arange(np.ceil(window[2] * 2) / 2, window[3], 0.5):
    i = (window[3] - ym) * ppm * Z; dr.line([0, i, 12, i], fill=(0, 120, 255)); dr.text((14, i - 5), "%.1f" % ym, fill=(0, 120, 255))
im.save(sys.argv[3]); print(im.size)
