"""r5.S6 at the middle of the visible gold rim: render the groom from the fixture's camera (forward [-0.5, 0.866, 0]
= Look yaw -30), gold mask, distance to the nearest non-gold pixel (= half the rim width there); pick the visible gold
face with the largest in-view margin within 1.2 mm of the coordinator's point, and confirm the fixture's own 0.15 mm
disc is 100 % gold.  usage: pick_s6b.py groom.npz"""
import sys; sys.path.insert(0, ".")
import numpy as np, cv2
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from look import Look, label

z = np.load(sys.argv[1]); V, F, L = z["v"], z["f"], z["l"]
p0 = np.array([36.34, -19.826, 52.614]); half = 2.5; W = 1000; ppm = W / (2 * half)
lk = Look(V, F, L)
ids, cam = lk.ids(p0, half, -30, 0, W)
ok = ids >= 0; lab = np.where(ok, L[np.maximum(ids, 0)], -1)
gold = lab == 3
dist = ndi.distance_transform_edt(gold) / ppm                     # mm to the nearest non-gold pixel
cen = V[F].mean(1)
vd = np.array([-0.5, 0.866, 0.0])
T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = 0.5 * np.linalg.norm(n, axis=1)
n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
box = np.flatnonzero(np.linalg.norm(cen - p0, axis=1) < 3.0)
tree = cKDTree(cen[box]); fac = (n[box] @ vd) < 0.2


def share(p):
    j = np.array(tree.query_ball_point(p, 0.15), int); j = j[fac[j]]
    return A[box][j][L[box][j] == 3].sum() / A[box][j].sum()


best = []
ys, xs = np.nonzero(gold & (dist > 0.05))
for y, x in zip(ys[::7], xs[::7]):
    f = ids[y, x]; c = cen[f]
    if np.linalg.norm(c - p0) > 1.2:
        continue
    best.append((dist[y, x], -np.linalg.norm(c - p0), x, y, f))
best.sort(reverse=True)
print("rim half-width at the old point (in view):", end=" ")
oy, ox = W // 2, W // 2
print(f"{dist[oy, ox]:.3f} mm" if gold[oy, ox] else "not gold in view")
img = label(lk.shot(p0, half, -30, 0, W, "flat")[0], "S6 candidates (yaw -30 = fixture camera)")
for k, (dd, nd, x, y, f) in enumerate(best[:5]):
    print(f"in-view margin {dd:.3f} mm  share {share(cen[f]) * 100:.1f} %  from old {-nd:.3f} mm  at {np.round(cen[f], 3).tolist()}")
    cv2.circle(img, (int(x), int(y)), int(0.15 * ppm), (255, 0, 255) if k == 0 else (0, 255, 0), 2)
cv2.circle(img, (ox, oy), int(0.15 * ppm), (0, 0, 255), 2)
cv2.imwrite("work/ac/s6_pick_b.jpg", img[150:850, 150:850])
