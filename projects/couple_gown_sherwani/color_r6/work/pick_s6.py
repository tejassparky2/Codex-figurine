"""Re-pick r5.S6 (watch rim, colour gold >= 95 %, r 0.15, view_dir [-0.5, 0.866, 0]) at the middle of the gold rim's
width: candidates = visible gold faces within 1.6 mm of the current point; score = the judged 0.15 mm disc is 100 %
gold, then the largest distance from the candidate to the nearest non-gold judged-facing face (margin), then the
nearest to the old point.  usage: pick_s6.py groom.npz [X,Y,Z]"""
import sys
import numpy as np
from scipy.spatial import cKDTree

z = np.load(sys.argv[1]); V, F, L = z["v"], z["f"], z["l"]
p0 = np.array([float(x) for x in sys.argv[2].split(",")]) if len(sys.argv) > 2 else np.array([36.34, -19.826, 52.614])
vd = np.array([-0.5, 0.866, 0.0]); R = 0.15; GOLD = 3
cen = V[F].mean(1)
box = np.flatnonzero(np.linalg.norm(cen - p0, axis=1) < 3.0)
T = V[F[box]]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = 0.5 * np.linalg.norm(n, axis=1)
n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
facing = (n @ vd) < 0.2
c = cen[box]; gold = L[box] == GOLD
cand = np.flatnonzero(gold & ((n @ vd) < -0.3) & (np.linalg.norm(c - p0, axis=1) < 1.6))
tree = cKDTree(c)
ng = np.flatnonzero(facing & ~gold); tng = cKDTree(c[ng])
rows = []
for i in cand:
    j = np.array(tree.query_ball_point(c[i], R), int); j = j[facing[j]]
    share = A[j][gold[j]].sum() / A[j].sum()
    margin = tng.query(c[i])[0]
    rows.append((share, margin, -np.linalg.norm(c[i] - p0), i))
rows.sort(reverse=True)
print(f"{len(cand)} candidates; old point share:", end=" ")
j = np.array(tree.query_ball_point(p0, R), int); j = j[facing[j]]
print(f"{A[j][gold[j]].sum() / A[j].sum() * 100:.1f} %")
for share, margin, nd, i in rows[:8]:
    print(f"share {share * 100:6.1f} %  margin {margin:.3f} mm  from old {-nd:.3f} mm  at {np.round(c[i], 3).tolist()}")
