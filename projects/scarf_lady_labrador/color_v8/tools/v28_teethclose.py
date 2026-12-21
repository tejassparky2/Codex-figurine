"""v28_teethclose.py IN OUT yaw cx,cy,cz hw,hh ppm r_mm : skin pockets between / on top of the teeth: in that view a closing (r) of
the white teeth; skin pixels it covers become white (faces by majority of their pixels).  Run from two yaws for both corners."""
import sys
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
z = dict(np.load(sys.argv[1])); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"].astype(np.int16)
yaw = float(sys.argv[3]); c = np.array([float(t) for t in sys.argv[4].split(",")]); hw, hh = [float(t) for t in sys.argv[5].split(",")]; ppm = float(sys.argv[6]); r = float(sys.argv[7])
E = RD.EmbreeIds(V, F); ids, fr = RD.ortho(E, None, RD.view_dir(yaw, 0), c, hw, hh, ppm); ok = ids >= 0; lab = np.where(ok, L[np.clip(ids, 0, None)], -1)
wt = (lab == 2).astype(np.uint8); k = 2 * int(r * ppm) + 1
cl = cv2.morphologyEx(wt, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(bool)
add = cl & (lab == 0)
cnt = np.bincount(ids[add], minlength=len(F)); tot = np.bincount(ids[ok], minlength=len(F))
fs = np.flatnonzero((cnt > 0) & (cnt >= 0.5 * tot) & (L == 0)); L[fs] = 2
A = np.linalg.norm(np.cross(V[F[fs, 1]] - V[F[fs, 0]], V[F[fs, 2]] - V[F[fs, 0]]), axis=1).sum() / 2
print("teeth pockets skin -> white:", len(fs), "faces", round(float(A), 3), "mm2")
z["l"] = L; np.savez(sys.argv[2], **z)
