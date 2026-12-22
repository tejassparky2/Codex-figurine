"""Front view (near-orthographic, like front_grid.py) of a region coloured by the Tripo texture (printable.npz rgb via
'parent') next to the labels. usage: tex_view.py r5.npz(scaled) out.png X0 X1 Z0 Z1 [K=30]"""
import math, sys, numpy as np, cv2
import geo, rt
from pipeline.camera import Camera
from pipeline import model as Mo
from pipeline.render import Renderer
z = np.load(sys.argv[1]); V = z["v"].astype(float) * geo.SC; F = z["f"]; par = z["parent"]
X0, X1, Z0, Z1 = map(float, sys.argv[3:7]); K = float(sys.argv[7]) if len(sys.argv) > 7 else 30
rgb = np.load(geo.C / "printable.npz")["rgb"][par]
# quantise the texture to 256 colours so the renderer's palette path can draw it
q = (rgb // 8).astype(np.int64); key = q[:, 0] * 1024 + q[:, 1] * 32 + q[:, 2]; u, inv = np.unique(key, return_inverse=True)
pal = ["#%02X%02X%02X" % tuple(int(c) for c in rgb[np.flatnonzero(inv == i)[0]]) for i in range(len(u))]
W, H = int((X1 - X0) * K), int((Z1 - Z0) * K); cx, cz = (X0 + X1) / 2, (Z0 + Z1) / 2; dist = 3000.0
d = np.array([0, 1.0, 0]); up = np.array([0, 0, 1.0]); r = np.cross(d, up)
cam = Camera([cx, -dist, cz], d.tolist(), r.tolist(), up.tolist(), 2 * math.atan((Z1 - Z0) / 2 / dist), W, H, near=dist - 100, far=dist + 100)
tiles = []
for L, P in ((inv, pal), (z["l"], rt.HEX)):
    m = Mo.Model(V.astype(np.float32), np.asarray(F, np.int32), np.asarray(L).astype(np.int16), P)
    tiles.append(cv2.cvtColor(Renderer(m, P).colour(cam, lit=False), cv2.COLOR_RGB2BGR))
cv2.imwrite(sys.argv[2], np.concatenate(tiles, 1))
