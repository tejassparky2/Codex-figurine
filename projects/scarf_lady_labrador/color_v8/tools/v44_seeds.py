"""back hair curls whose ends were painted sweater blue (found by v43_meshflat, 2026-12-22): automatic seeds from the paint itself.
black = hair paint more than 0.8 mm from any blue; blue = sweater / scarf paint facing UP (curl ends face down), more than 2 mm from any black.  The contest then decides by the clay grooves."""
import sys, numpy as np
from scipy.spatial import cKDTree
SK, BK, WH, BL, YE, GR, CR, PK = range(8); VIEWS = {}; z = np.load(sys.argv[1]); V, F, L = z["v"].astype(float), z["f"], z["l"]; C = V[F].mean(1); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
def far(box, lab, other, d, step=0.8, up=-2):
    b = np.array(box, float); k = ((C >= b[::2]) & (C <= b[1::2])).all(1); p = C[k & (L == lab) & (N[:, 2] > up)]; q = C[(L == other) & (C >= b[::2] - d).all(1) & (C <= b[1::2] + d).all(1)]
    p = p[cKDTree(q).query(p)[0] > d]; return p[np.unique(np.floor(p / step).astype(int), axis=0, return_index=True)[1]].tolist()
H = (-68, -10, -14, 26, 96, 118)
REG = [dict(name="hairback", box=H, only=[(BL, BK), (BK, BL)], frozen=(SK, WH, YE, GR), smooth=4, seeds={BK: dict(xyz=far(H, BK, BL, 0.35, step=0.5)), BL: dict(xyz=far(H, BL, BK, 2.0, up=0.45))})]
print({k: len(v["xyz"]) for k, v in REG[0]["seeds"].items()})
