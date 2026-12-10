"""A2b wall diagnosis: for socket-boundary points inside the fist, the nearest outer surface (kind != 6): its kind,
label, distance and angle from the flat."""
import json, sys, numpy as np
from scipy.spatial import cKDTree
fn = sys.argv[1] if len(sys.argv) > 1 else "figure_a2b.npz"
G = json.load(open("a2b_frame.json")); m, d, U, B = (np.array(G[k]) for k in ("m", "d", "U", "B"))
z = np.load(fn); V = z["v"].astype(float); F = z["f"]; K = z["kind"]; L = z["l"]
c = V[F].mean(1); P = c - m; t = P @ d; x = P @ U; y = P @ B; r = np.hypot(x, y)
near = (r < 9) & (t > -12) & (t < 30)
outer = near & (K != 6); sockf = near & (K == 6) & (r < G["socket_r"] + 0.05)
kd = cKDTree(c[outer]); io = np.where(outer)[0]
for nm, (a, b) in (("lower", (-10.3, -0.3)), ("upper", (13.7, 28.3))):
    s = np.where(sockf & (t > a + 0.5) & (t < b - 0.5))[0]
    dd, j = kd.query(c[s]); jj = io[j]
    ang = np.degrees(np.arctan2(y[s], x[s]))
    print(nm, "socket faces", len(s), "wall to the nearest outer face: p5 %.2f median %.2f, <1.0 mm %.0f %%" % (np.percentile(dd, 5), np.median(dd), (dd < 1).mean() * 100))
    for k in np.unique(K[jj]):
        q = K[jj] == k; print("   nearest kind %d: %d (%.0f %%), median wall %.2f, labels %s" % (k, q.sum(), q.mean() * 100, np.median(dd[q]), np.unique(L[jj[q]], return_counts=True)))
    h = np.histogram(ang[dd < 1.0], bins=12, range=(-180, 180))[0]; print("   thin by angle from the flat (30 deg bins from -180):", h.tolist())
