"""READY-2 probe of the hem fold #4 (front-left, at the plate): rays up (+z) from below the plate per (x, y) -> height of
the first surface (0 = resting on the plate); rays from the front (+y) per (x, z) -> first-hit y.  Picture + numbers."""
import numpy as np
from embreex import rtcore_scene as rtcs
from embreex.mesh_construction import TriangleMesh
from PIL import Image
z = np.load("color_r1h/work/krishna_r1h.npz"); V, F, L = z["v"].astype(float), z["f"], z["l"]
C = V[F].mean(1); sel = np.flatnonzero((C[:, 0] < -30) & (C[:, 1] < -5) & (C[:, 2] < 12))
s = rtcs.EmbreeScene(); TriangleMesh(s, V.astype(np.float32)[F[sel]])
R = 0.1; xs = np.arange(-54, -34, R); ys = np.arange(-26, -8, R); X, Y = np.meshgrid(xs, ys); n = X.size
org = np.stack([X.ravel(), Y.ravel(), np.full(n, -1.0)], 1).astype(np.float32); d = np.tile(np.float32([0, 0, 1]), (n, 1))
res = s.run(org, d, output=1); zf = np.where(res["primID"] >= 0, -1 + res["tfar"], np.nan).reshape(X.shape)
np.save("ready2/hem_zfirst.npy", zf)
im = np.clip(np.nan_to_num(zf, nan=6) / 6 * 255, 0, 255).astype(np.uint8)[::-1]
Image.fromarray(im).resize((im.shape[1] * 3, im.shape[0] * 3), Image.NEAREST).save("ready2/hem_under.png")
for yy in np.arange(-23, -12, 1.0):
    i = int(round((yy + 26) / R)); print(f"y {yy:5.1f}", " ".join(f"{zf[i, int(round((xx + 54) / R))]:4.1f}" if np.isfinite(zf[i, int(round((xx + 54) / R))]) else "  . " for xx in np.arange(-52, -36, 1.0)))
print("x:     ", " ".join(f"{xx:4.0f}" for xx in np.arange(-52, -36, 1.0)))
