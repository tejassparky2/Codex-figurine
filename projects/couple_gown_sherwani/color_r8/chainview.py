"""Draw the boundary chains a clean_boundary fixture judges, coloured by local wiggle (green < 0.12 rad/mm < red),
on a flat render of the part, protected faces tinted.  usage: chainview.py part.npz FIXTURE_PREFIX out.jpg [yaw]"""
import sys, json
from pathlib import Path
import numpy as np, cv2
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from pipeline import boundary as B
from pipeline import fixtures as FX
from look import Look

NAMES = {"skin": 0, "black": 1, "white": 2, "gold": 3, "purple": 4}
z = np.load(sys.argv[1]); V, F, L = z["v"].astype(np.float64), z["f"].astype(np.int64), z["l"].astype(np.int64)
circ = json.load(open(Path(__file__).resolve().parents[1] / "circles.json"))
fx = [f for f in circ["fixtures"] if f["id"].startswith(sys.argv[2])][0]
yaw = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
class M: pass
m = M(); m.V, m.F, m.L = V, F, L
ids = FX._judged(m, fx); topo = B.Topo(V, F, ids); Ls = L[ids]
cols = fx["expect"]["colours"]; eid = B.pair_edges(topo, Ls, NAMES[cols[0]], NAMES[cols[1]])
L2 = L.copy(); L2[z["protect"] & (L == 0)] = 3; L2[z["protect"] & (L == 1)] = 4
lk = Look(z["v"], z["f"], L2); p = fx["at"]; half = fx["radius"] * 1.3
img, cam = lk.shot(p, half, yaw, 0, 700, "flat")
for ch in B._chains(topo.ev[eid], topo.V):
    P = topo.V[ch]
    if len(P) < 3: continue
    Q, ln = B._resample(P, False)
    if ln < B.MIN_CHAIN: continue
    W = gaussian_filter1d(Q, B.SIGMA_WIG / B.STEP, axis=0, mode="nearest")
    d = np.diff(W, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
    ang = np.arccos(np.clip((d[:-1] * d[1:]).sum(1), -1, 1))
    loc = gaussian_filter1d(ang, 0.5 / B.STEP) / B.STEP          # rad/mm over ~1 mm
    q = cam.project(Q[1:-1]).reshape(-1, 3)
    for (x, y, _), w in zip(q, loc):
        c = (0, 200, 0) if w < 0.6 else ((0, 200, 255) if w < 1.5 else (0, 0, 255))
        cv2.circle(img, (int(x), int(y)), 2, c, -1)
cv2.imwrite(sys.argv[3], img)
