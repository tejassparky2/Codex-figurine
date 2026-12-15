"""r3 item 3: smooth a jagged two-colour edge (saree folds) WITHOUT moving it onto another crease: in a face-on raster of
the spot (camera yaw/elev as rv.py: yaw 0 looks along +y), the signed distance of label A vs label B is Gaussian-smoothed
(SIG mm) and re-thresholded: teeth narrower than ~2 SIG go, bands wider than ~1 mm stay (they cannot vanish at SIG 0.12).
Only visible faces that are A or B change, by the majority of their pixels.
usage: t5_edge_smooth.py IN.npz OUT.npz CX CY CZ HALF YAW A,B [--sig 0.12] [--keep mask.npy]"""
import sys, math, json, argparse
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
from face_trace import _ortho_raster  # noqa: E402
ap = argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("c", nargs=3, type=float)
ap.add_argument("half", type=float); ap.add_argument("yaw", type=float); ap.add_argument("ab")
ap.add_argument("--sig", type=float, default=0.12); ap.add_argument("--ppm", type=float, default=60); ap.add_argument("--keep")
a_ = ap.parse_args()
A_, B_ = (int(t) for t in a_.ab.split(","))
z = dict(np.load(a_.inp)); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64).copy()
C = V[F].mean(1); c = np.array(a_.c); y = math.radians(a_.yaw)
N = np.array([-math.sin(y), -math.cos(y), 0.0]); R = np.array([math.cos(y), -math.sin(y), 0.0]); U = np.array([0.0, 0.0, 1.0])
sel = np.linalg.norm(C - c, axis=1) < 1.8 * a_.half; fids = np.flatnonzero(sel)
hm, ids = _ortho_raster(V, F[fids], c, R, U, N, a_.half, a_.half, a_.ppm)
ok = ids >= 0; lab = np.where(ok, L[fids[np.maximum(ids, 0)]], -1)
ab = ok & np.isin(lab, [A_, B_])
sd = ndi.distance_transform_edt(lab != A_) - ndi.distance_transform_edt(lab == A_)        # > 0 outside A
sd = ndi.gaussian_filter(sd.astype(np.float64), a_.sig * a_.ppm)
new = np.where(sd <= 0, A_, B_)
win = ab & ndi.binary_erosion(ab, iterations=2)          # only inside the A|B area, off its outer border
fi = fids[ids[win]]; nv = new[win]
uf, inv = np.unique(fi, return_inverse=True)
cntA = np.bincount(inv.ravel(), (nv == A_).ravel(), len(uf)); tot = np.bincount(inv.ravel(), None, len(uf))
tgt = np.where(cntA / tot > 0.5, A_, B_)
m = np.isin(L[uf], [A_, B_]) & (L[uf] != tgt)
if a_.keep:
    m &= ~np.load(a_.keep)[uf].astype(bool)
Ar = 0.5 * np.linalg.norm(np.cross(V[F[uf[m], 1]] - V[F[uf[m], 0]], V[F[uf[m], 2]] - V[F[uf[m], 0]]), axis=1)
info = {"to_A_mm2": round(float(Ar[tgt[m] == A_].sum()), 3), "to_B_mm2": round(float(Ar[tgt[m] == B_].sum()), 3), "faces": int(m.sum())}
L[uf[m]] = tgt[m]; z["l"] = L.astype(z["l"].dtype); np.savez(a_.out, **z); print(json.dumps(info))
