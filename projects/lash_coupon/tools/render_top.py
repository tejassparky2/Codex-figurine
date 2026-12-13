"""Top-down flat-colour render of coupon.npz in the viewer frame (u = -x right, v = -y up = print up). usage: npz out.png [ppm]"""
import sys
import numpy as np
from PIL import Image, ImageDraw
z = np.load(sys.argv[1]); V, F, L = z["v"], z["f"], z["l"]; ppm = float(sys.argv[3]) if len(sys.argv) > 3 else 24
col = np.array([[0xE6, 0xBA, 0xA8], [0x0E, 0x0E, 0x10], [0xFF, 0xFF, 0xFF]], float)
P = V[F]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
keep = n[:, 2] > 0.02
lt = np.array([0.35, -0.45, 0.82]); lt /= np.linalg.norm(lt)
sh = 0.72 + 0.28 * np.clip(n @ lt, 0, 1)
c = np.clip(col[L] * sh[:, None], 0, 255).astype(np.uint8)
u, v = -P[..., 0], -P[..., 1]
u0, v1 = u.min(), v.max()
W, H = int((u.max() - u0) * ppm) + 2, int((v1 - v.min()) * ppm) + 2
img = Image.new("RGB", (W, H), (245, 245, 245)); d = ImageDraw.Draw(img)
order = np.argsort(P[:, :, 2].mean(1))
for k in order:
    if not keep[k]: continue
    d.polygon([((u[k, i] - u0) * ppm, (v1 - v[k, i]) * ppm) for i in range(3)], fill=tuple(c[k]))
img.save(sys.argv[2]); print("wrote", sys.argv[2], img.size)
