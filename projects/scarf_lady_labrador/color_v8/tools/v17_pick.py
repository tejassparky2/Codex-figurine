"""v17_pick.py MESH.npz OUT_PREFIX yaw cx,cy,cz halfw,halfh [ppm=60] : flat ortho label picture (palette colours, light shade) with a
10-px grid + the face-id map (OUT_ids.npy) so regions seen in the picture can be turned into exact face lists."""
import sys
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[4]; sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from qa_az import render as RD
PAL = ["#E6BAA8", "#1C1C20", "#F4F4F2", "#01387B", "#FFCC33", "#8C979D", "#D7CAAB", "#F1B3C0"]
z = np.load(sys.argv[1]); V = z["v"].astype(np.float64); F = z["f"].astype(np.int64); L = z["l"]
yaw = float(sys.argv[3]); c = np.array([float(t) for t in sys.argv[4].split(",")]); hw, hh = [float(t) for t in sys.argv[5].split(",")]
ppm = float(sys.argv[6]) if len(sys.argv) > 6 else 60
E = RD.EmbreeIds(V, F); d = RD.view_dir(yaw, 0); ids, fr = RD.ortho(E, None, d, c, hw, hh, ppm)
n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
pal = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in PAL], float)
ok = ids >= 0; f = np.clip(ids, 0, None); sh = 0.55 + 0.45 * np.abs(n[f] @ d)
im = np.full(ids.shape + (3,), 255.0); im[ok] = pal[L[f[ok]]] * sh[ok, None]
im = im.astype(np.uint8); H, W = ids.shape
for x in range(0, W, 50): im[:, x] = (im[:, x] * 0.6).astype(np.uint8)
for y in range(0, H, 50): im[y, :] = (im[y, :] * 0.6).astype(np.uint8)
cv2.imwrite(sys.argv[2] + ".png", im[..., ::-1]); np.save(sys.argv[2] + "_ids.npy", ids); print("size", W, H, "grid every 50 px")
