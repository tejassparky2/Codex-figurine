"""r1f F0: Taubin smoothing of the SERRATED sculpt triangles on her brow pads and upper lids only (Tripo sawtooth:
0.1-0.2 mm teeth along the pad top crease and the upper lid roll; any face-on colour cut on them reads as a broken,
spiky edge from the sides at 50 px/mm, work/sweep_f2).  Vertex positions only (topology unchanged = watertight,
labels unchanged).  Region = boxes in her face frame, weight 1 inside fading to 0 over FADE mm, front faces only.
Taubin lambda/mu keeps the volume (the pads stay pads).  Reports max / mean displacement.
usage: f0_smooth.py in.npz out.npz      (env ITERS, LAM, MU, FADE)"""
import sys, os, json, time
import numpy as np
from scipy.sparse import coo_matrix, diags
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, "..", "color_r1e"))
import r1e  # noqa
E = lambda k, d: float(os.environ.get(k, d))  # noqa
ITERS, LAM, MU, FADE = int(E("ITERS", 10)), E("LAM", 0.5), E("MU", -0.53), E("FADE", 0.3)
# boxes (|a| range, b range): brow pads, upper lid rolls (outer 3/4 of the lid, above the opening)
BOXES = [((1.6, 6.9), (0.9, 3.5)), ((1.9, 6.6), (0.38, 1.1))]
t0 = time.time()
z = r1e.load(sys.argv[1], "bride"); V = z["V"].copy(); F = z["f"].astype(np.int64)
o, eu, ev, en, _ = r1e.frame("bride")
q = V - o; a, b, h = np.abs(q @ eu), q @ ev, q @ en
w = np.zeros(len(V))
for (a0, a1), (b0, b1) in BOXES:
    d = np.maximum.reduce([a0 - a, a - a1, b0 - b, b - b1])     # < 0 inside
    w = np.maximum(w, np.clip(-d / FADE, 0, 1))
w[h < -3.0] = 0.0
# never move a vertex of the eye opening interior (eyeball) or anything far behind the face surface
idx = np.flatnonzero(w > 0)
e = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]
A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(V), len(V))).tocsr()
A = ((A + A.T) > 0).astype(float)
deg = np.asarray(A.sum(1)).ravel(); Dinv = diags(1 / np.maximum(deg, 1))
P = Dinv @ A
V0 = V.copy()
for it in range(ITERS):
    for f in (LAM, MU):
        Lp = P @ V - V
        V = V + (f * w)[:, None] * Lp
disp = np.linalg.norm(V - V0, axis=1)
info = {"iters": ITERS, "lam": LAM, "mu": MU, "verts_weighted": int(len(idx)),
        "disp_max_mm": round(float(disp.max()), 4), "disp_mean_mm": round(float(disp[idx].mean()), 4),
        "disp_p99_mm": round(float(np.percentile(disp[idx], 99)), 4), "seconds": round(time.time() - t0, 1)}
z["V"] = V
r1e.save(sys.argv[2], z, "bride")
json.dump(info, open(sys.argv[2] + ".json", "w"), indent=1); print(json.dumps(info))
