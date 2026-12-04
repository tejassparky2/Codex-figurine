"""Near-orthographic straight-front render of a whole-frame npz with a 5 mm grid (x across, z up), to pin owner circles
to model coordinates. usage: front_grid.py model.npz out.png X0 X1 Z0 Z1 [PX_PER_MM=20]"""
import math, sys, numpy as np, cv2
import rt
from pipeline.camera import Camera
z = np.load(sys.argv[1]); X0, X1, Z0, Z1 = map(float, sys.argv[3:7]); K = float(sys.argv[7]) if len(sys.argv) > 7 else 20
sc = rt.Scene(V=z["v"].astype(float), F=z["f"], L=z["l"])
W, H = int((X1 - X0) * K), int((Z1 - Z0) * K); cx, cz = (X0 + X1) / 2, (Z0 + Z1) / 2; dist = 3000.0
d = np.array([0, 1.0, 0]); up = np.array([0, 0, 1.0]); r = np.cross(d, up)
fovy = 2 * math.atan((Z1 - Z0) / 2 / dist)
cam = Camera([cx, -dist, cz], d.tolist(), r.tolist(), up.tolist(), fovy, W, H, near=dist - 100, far=dist + 100)
img = cv2.cvtColor(sc.R.colour(cam, lit=True), cv2.COLOR_RGB2BGR)
for x in range(int(math.ceil(X0 / 5) * 5), int(X1) + 1, 5):
    px = int((x - X0) * K); cv2.line(img, (px, 0), (px, 8), (0, 0, 255), 1); cv2.putText(img, str(x), (px + 2, 20), 0, 0.4, (0, 0, 255), 1)
for zz in range(int(math.ceil(Z0 / 5) * 5), int(Z1) + 1, 5):
    py = int((Z1 - zz) * K); cv2.line(img, (0, py), (8, py), (0, 0, 255), 1); cv2.putText(img, str(zz), (10, py + 4), 0, 0.4, (0, 0, 255), 1)
cv2.imwrite(sys.argv[2], img)
