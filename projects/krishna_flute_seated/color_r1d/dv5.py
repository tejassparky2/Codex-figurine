"""r1d: where did the bump fix change paint?  clusters of changed faces (2 mm grid), biggest first; renders
before | after at 60 px/mm (half 5 mm, 600 px) looking from the face-normal side.  python dv5.py BEFORE AFTER OUT N"""
import sys
sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 2)[0] + "/color_r1c")
import numpy as np, r, rv, json
from scipy import ndimage as ndi
z0 = np.load(sys.argv[1]); z1 = np.load(sys.argv[2]); N = int(sys.argv[4])
V = z0["v"].astype(float); F = z0["f"].astype(np.int64); L0 = z0["l"].astype(np.int16); L1 = z1["l"].astype(np.int16)
ch = L0 != L1; c = V[F].mean(1); A = r.job.areas(V, F)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
key = np.floor(c[ch] / 6.0).astype(int)
u, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
ar = np.bincount(inv, A[ch]); order = np.argsort(-ar)[:N]
lk0 = rv.Look(V, F, L0); lk1 = rv.Look(V, F, L1)
tiles = []; spots = []
for k in order:
    m = inv == k; p = (c[ch][m] * A[ch][m, None]).sum(0) / A[ch][m].sum()
    nn = n[ch][m].sum(0); nn /= np.linalg.norm(nn) + 1e-9
    yaw = float(np.degrees(np.arctan2(-nn[0], -nn[1]))); el = float(np.clip(np.degrees(np.arcsin(np.clip(-nn[2], -1, 1))), -60, 60))
    spots.append(dict(at=p.round(2).tolist(), mm2=round(float(ar[k]), 2), yaw=round(yaw), el=round(-el)))
    for lk, t in ((lk0, "before"), (lk1, "after")):
        tiles.append(rv.label(lk.shot(p, 5.0, yaw, -el, 600, mode="lit")[0], f"{t} {ar[k]:.1f} mm2 at {np.round(p, 1).tolist()}"))
rv.grid(tiles, 4).convert("RGB").save(sys.argv[3], quality=90)
print(json.dumps(spots)); print("changed mm2", round(float(A[ch].sum()), 2), "by from-label", {int(l): round(float(A[ch & (L0 == l)].sum()), 2) for l in np.unique(L0[ch])})
