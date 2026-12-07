"""r1c face-on measurement of a flagged colour region (for a declaration, BRIEF step 3b): around a part-frame point,
the faces of colour `lab` within R mm; local width = 2 x the largest distance (surface faces, 3D) from one of them to
the nearest face of another colour; area of the connected piece; mean |normal . view| for the gate views.
usage: c6_measure.py part.npz X Y Z LAB [R=1.0]"""
import sys, json, math
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import c4_spot as S  # noqa: F401  (paths)
import r6

a = sys.argv
z = np.load(a[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"]
p = np.array([float(a[2]), float(a[3]), float(a[4])]); lab = int(a[5]); R = float(a[6]) if len(a) > 6 else 1.0
cen = V[F].mean(1); nrm, A = r6.normals(V, F)
near = np.linalg.norm(cen - p, axis=1) < R + 3
idx = np.flatnonzero(near)
mine = idx[L[idx] == lab]; oth = idx[L[idx] != lab]
d, _ = cKDTree(cen[oth]).query(cen[mine])
inR = np.linalg.norm(cen[mine] - p, axis=1) < R
w = 2 * float(d[inR].max()) if inR.any() else 0.0
comp, n = r6.label_components(F, L, near)
k = np.linalg.norm(cen[mine] - p, axis=1).argmin(); c = comp[mine[k]]
piece = near & (comp == c)
out = {"at": p.tolist(), "label": lab, "local_width_mm": round(w, 3), "piece_mm2_in_ball": round(float(A[piece].sum()), 2),
       "piece_touches_ball_rim": bool(np.linalg.norm(cen[piece] - p, axis=1).max() > R + 2.5)}
vv = {}
for ang in (0, -40, 40, -90, 90, 180):
    t = math.radians(ang); dv = np.array([math.sin(t), math.cos(t), 0])
    m = mine[inR]
    vv[f"a{ang:+d}"] = round(float(np.median(np.abs(nrm[m] @ dv))), 2) if len(m) else None
out["median_cos_per_view"] = vv
print(json.dumps(out))
