"""check_print.py plate_1.gcode : (1) nothing starts in the air, layer by layer (geometry slices); (2) colours seen from the front = design, against printed_view of the G-code."""
import sys, subprocess, numpy as np, cv2, manifold3d as m3
S = 8; X0, X1, Y0, Y1 = 36, 240, 26, 230; W, H = (X1 - X0) * S, (Y1 - Y0) * S
def load(n): z = np.load(f"one/p_{n}.npz"); return m3.Manifold(m3.Mesh(z["v"].astype(np.float32), z["f"].astype(np.uint32)))
B = [("clock_white", 0), ("clock_black", 1), ("clock_red", 2)]; M = [(load(n), c) for n, c in B]
def mask(x, z):
    im = np.zeros((H, W), np.uint8); P = [np.round(np.c_[(q[:, 0] + 128 - X0) * S, (Y1 - 128 - q[:, 1]) * S] * 16).astype(np.int32) for q in x.slice(z).to_polygons()]
    if P: cv2.fillPoly(im, P, 1, cv2.LINE_8, 4)
    return im
TOPZ = max(x.bounding_box()[5] for x, _ in M); prev = None; top = np.full((H, W), 9, np.uint8); air = []; over = []
for k in range(int(round((TOPZ - .2) / .16)) + 1):
    z = .1 if k == 0 else .2 + .16 * k - .08; L = [(mask(x, z), c) for x, c in M]; u = np.clip(sum(a for a, _ in L), 0, 1).astype(np.uint8)
    for a, c in L: top[a > 0] = c
    if prev is not None and u.any():
        n, lab, st, _ = cv2.connectedComponentsWithStats(u, connectivity=8); on = np.bincount(lab[prev > 0], minlength=n)
        air += [(round(z, 2), st[i, 4] / S**2) for i in range(1, n) if on[i] == 0 and st[i, 4] > 3]
        far = cv2.dilate(prev, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * 3 + 1,) * 2)); o = (u & (1 - far)).sum() / S**2
        if o > .5: over.append((round(z, 2), round(o, 1)))
    prev = u
print("pieces that start in the air:", air or "none"); print("steps wider than 0.35 mm out over the layer below (z, mm2):", over or "none")
subprocess.run([sys.executable, "../../../scripts/qa/printed_view.py", sys.argv[1], "pics/_seen.png", f"{X0},{X1},{Y0},{Y1}", str(S)], check=True, capture_output=True); im = cv2.imread("pics/_seen.png").astype(int)
r, b = im[..., 2], im[..., 0]; seen = np.where((r > 120) & (b > 120), 0, np.where(r > 120, 2, np.where(r < 60, 1, 9))); inside = cv2.erode((top < 9).astype(np.uint8), np.ones((5, 5))) > 0; bad = (seen != top) & inside
edge = np.zeros_like(bad); 
for c in range(3): edge |= cv2.morphologyEx((top == c).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((7, 7))) > 0
print(f"colour from the front: {100 * (1 - bad[inside].mean()):.2f} % as designed; wrong away from the edges {(bad & ~edge).sum() / S**2:.1f} mm2 of {inside.sum() / S**2:.0f}")
