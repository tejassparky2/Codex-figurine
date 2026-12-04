"""Several near-orthographic front close-ups of one whole-frame npz (one renderer), each with a 1 mm tick grid.
usage: multi_front.py model.npz out.jpg views.json   (views: [[name, X0, X1, Z0, Z1], ...], K = 400 px / view width)"""
import json, math, sys, numpy as np, cv2
import rt
from pipeline.camera import Camera
z = np.load(sys.argv[1]); sc = rt.Scene(V=z["v"].astype(float), F=z["f"], L=z["l"]); tiles = []
for name, X0, X1, Z0, Z1 in json.load(open(sys.argv[3])):
    K = 400 / (X1 - X0); W, H = 400, int((Z1 - Z0) * K); dist = 3000.0
    d = np.array([0, 1.0, 0]); up = np.array([0, 0, 1.0]); r = np.cross(d, up)
    cam = Camera([(X0 + X1) / 2, -dist, (Z0 + Z1) / 2], d.tolist(), r.tolist(), up.tolist(), 2 * math.atan((Z1 - Z0) / 2 / dist), W, H, near=dist - 100, far=dist + 100)
    img = cv2.cvtColor(sc.R.colour(cam, lit=True), cv2.COLOR_RGB2BGR)
    for x in range(int(math.ceil(X0)), int(X1) + 1):
        px = int((x - X0) * K); cv2.line(img, (px, 0), (px, 6 if x % 5 else 14), (0, 0, 255), 1)
        if x % 2 == 0: cv2.putText(img, str(x), (px + 1, 26), 0, 0.35, (0, 0, 255), 1)
    for zz in range(int(math.ceil(Z0)), int(Z1) + 1):
        py = int((Z1 - zz) * K); cv2.line(img, (0, py), (6 if zz % 5 else 14, py), (0, 0, 255), 1)
        if zz % 2 == 0: cv2.putText(img, str(zz), (16, py + 4), 0, 0.35, (0, 0, 255), 1)
    import os
    if os.environ.get("GRID"):
        g = float(os.environ["GRID"])
        for x in np.arange(math.ceil(X0 / g) * g, X1, g):
            px = int((x - X0) * K); cv2.line(img, (px, 0), (px, H), (0, 0, 255) if abs(x - round(x)) < 1e-6 else (120, 120, 255), 1)
        for zz in np.arange(math.ceil(Z0 / g) * g, Z1, g):
            py = int((Z1 - zz) * K); cv2.line(img, (0, py), (W, py), (0, 0, 255) if abs(zz - round(zz)) < 1e-6 else (120, 120, 255), 1)
    img = cv2.resize(img, (400, 400)) if H != 400 else img
    tiles.append(rt.label(img, name))
cv2.imwrite(sys.argv[2], rt.grid(tiles, 4), [cv2.IMWRITE_JPEG_QUALITY, 92])
