import sys, pickle
from pathlib import Path
import numpy as np, scipy.ndimage as ndi
from PIL import Image
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
import eye_opening as EO
d = pickle.load(open(sys.argv[1], "rb")); tiles = []
for k, t in d["tr"].items():
    ppm = t["ppm"]; ok = t["ok"]; O = t["O"]; hm = np.where(ok, t["hm"], np.nanmedian(t["hm"][ok])).astype(float)
    img = EO.debug_image(t, d["L"])
    g = ndi.gaussian_filter(hm, 0.03 * ppm); lap = ndi.laplace(g) * ppm * ppm
    lo = ndi.gaussian_filter(hm, 0.35 * ppm); res = g - lo
    oc = np.flatnonzero(O.any(0)); orow = np.flatnonzero(O.any(1))
    x0, x1, y0, y1 = oc.min() - 120, oc.max() + 120, orow.min() - 120, orow.max() + 120
    def norm(a, s):
        return np.clip(127 + a / s * 127, 0, 255).astype(np.uint8)
    A = np.stack([norm(lap, 6)] * 3, -1); B = np.stack([norm(res, 0.08)] * 3, -1)
    edge = O & ~ndi.binary_erosion(O, iterations=2); A[edge] = (0, 220, 255); B[edge] = (0, 220, 255)
    W = img.shape[1] // 2
    row = np.concatenate([img[y0:y1, x0:x1], img[y0:y1, W + x0:W + x1], A[y0:y1, x0:x1], B[y0:y1, x0:x1]], 1)
    tiles.append(row); print(k, x0, x1, y0, y1, ppm)
h = max(t.shape[0] for t in tiles); w = max(t.shape[1] for t in tiles)
Image.fromarray(np.concatenate([np.pad(t, ((0, h - t.shape[0]), (0, w - t.shape[1]), (0, 0))) for t in tiles], 0)).save(sys.argv[2])
