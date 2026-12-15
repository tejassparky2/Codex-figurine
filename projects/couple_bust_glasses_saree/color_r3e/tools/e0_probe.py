"""probe: groom eye opening by the lid-margin RIDGES on the clay (small-scale DoG of the front heightmap), glasses hidden"""
import sys, json
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT / "scripts"))
from face_trace import _ortho_raster  # noqa
z = np.load(sys.argv[1]); gl = np.load(sys.argv[2]); fr = json.load(open(sys.argv[3]))["groom"]
V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]; C = V[F].mean(1)
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal")); D = fr["interocular_mm"]
PPM = 100; rows = []
for k in ("l", "r"):
    e = np.asarray(fr[f"eye_{k}_3d"]); sel = ~gl & (np.linalg.norm(C - e, axis=1) < 0.6 * D) & ((C - e) @ N < 1.8)
    fids = np.flatnonzero(sel); hu, hv = 3.4, 2.4
    hm, ids = _ortho_raster(V, F[fids], e, R, U, N, hu, hv, PPM); ok = ids >= 0
    hmf = np.where(ok, hm, np.nanmedian(hm[ok]))
    out = []
    for s1, s2 in ((0.05, 0.25), (0.08, 0.4)):
        dog = ndi.gaussian_filter(hmf, s1 * PPM) - ndi.gaussian_filter(hmf, s2 * PPM)
        out.append(dog)
    lab = np.where(ok, L[fids[np.maximum(ids, 0)]], -1)
    def norm(a):
        a = (a - np.percentile(a, 2)) / (np.percentile(a, 98) - np.percentile(a, 2) + 1e-9); return (np.clip(a, 0, 1) * 255).astype(np.uint8)
    vis = np.full(lab.shape + (3,), 200, np.uint8); vis[lab == 0] = (230, 186, 168); vis[lab == 1] = (25, 25, 25); vis[lab == 2] = (250, 250, 250)
    gx, gy = np.gradient(hmf); sh = norm(-gx - gy)
    rows.append(np.concatenate([vis, np.stack([sh] * 3, -1)] + [np.stack([norm(d)] * 3, -1) for d in out], 1))
    np.save(sys.argv[4] + f"_{k}_hm.npy", hmf); np.save(sys.argv[4] + f"_{k}_ids.npy", np.where(ok, fids[np.maximum(ids, 0)], -1))
Image.fromarray(np.concatenate(rows, 0)).save(sys.argv[4] + ".png")
