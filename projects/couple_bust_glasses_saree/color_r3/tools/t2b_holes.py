"""r3: white pixel holes inside black (a 1-face 'catchlight' in a semi-real iris) seen in the eye_rules raster -> black.
usage: t2b_holes.py IN.npz FRAMES WHO OUT.npz [--exclude mask.npy]"""
import sys, json, numpy as np
from pathlib import Path
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
from face_trace import _ortho_raster  # noqa
fr = json.load(open(sys.argv[2]))[sys.argv[3]]
o, R, U, N = (np.asarray(fr[k], float) for k in ("origin", "right", "up", "normal")); D = fr["interocular_mm"]
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64)
C = V[F].mean(1); keep = np.ones(len(F), bool)
if "--exclude" in sys.argv: keep &= ~np.load(sys.argv[sys.argv.index("--exclude") + 1]).astype(bool)
tot = 0
for k in "lr":
    e = np.asarray(fr["eye_%s_3d" % k]); sel = keep & (np.linalg.norm(C - e, axis=1) < 0.9 * D) & ((C - e) @ N < 1.8)
    fids = np.flatnonzero(sel); hm, ids = _ortho_raster(V, F[fids], e, R, U, N, 0.55 * D, 0.32 * D, 80)
    lab = np.where(ids >= 0, L[fids[np.maximum(ids, 0)]], -1)
    bl, n = ndi.label(lab == 1)
    for q in range(1, n + 1):
        b = bl == q; h = ndi.binary_fill_holes(b) & ~b & (lab == 2)
        if h.any() and h.sum() < 200:
            fs = np.unique(fids[ids[h]]); L[fs] = 1; tot += len(fs)
z["l"] = L.astype(z["l"].dtype); np.savez(sys.argv[4], **z); print("white holes in black -> black faces", tot)
