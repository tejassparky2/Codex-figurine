"""r3g: hero-camera face ids (r2_renders camera: both parts, cen = bbox centre, half = 1.3 x half height, 1400 px).
usage: g2_heroids.py GROOM.npz BRIDE.npz OUT.npy  -> int64 [1400,1400] = groom face id, or -1 (bride / background) """
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "color_r1" / "tools"))
import numpy as np, rv  # noqa: E402,E401
zg, zb = np.load(sys.argv[1]), np.load(sys.argv[2])
V = np.vstack([zg["v"], zb["v"]]).astype(np.float32); F = np.vstack([zg["f"], zb["f"] + len(zg["v"])]).astype(np.int64)
L = np.r_[zg["l"], zb["l"]].astype(np.int16)
lk = rv.Look(V, F, L); lo, hi = V.min(0), V.max(0); cen = (lo + hi) / 2; half = float((hi[2] - lo[2]) / 2 * 1.30)
ids, cam = lk.ids(cen, half, 0, 0, 1400, Hh=1400)
ids = np.asarray(ids).astype(np.int64); ng = len(zg["f"])
ids = np.where((ids >= 0) & (ids < ng), ids, -1)
np.save(sys.argv[3], ids); print(ids.shape, (ids >= 0).sum())
