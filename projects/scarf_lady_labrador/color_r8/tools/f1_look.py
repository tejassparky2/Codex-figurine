"""f1_look.py IN.npz OUT.jpg a0,a1,b0,b1 PPM : clay | paint in her face frame (frame_r8.json) with a 0.5 mm grid (a = right, b = up)."""
import sys
import numpy as np, cv2
sys.path.insert(0, __import__("os").path.dirname(__file__))
import fgrid
PAL = [(230, 186, 168), (28, 28, 32), (244, 244, 242), (1, 56, 123), (255, 204, 51), (140, 151, 157), (215, 202, 171), (241, 179, 192)]
z = np.load(sys.argv[1]); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(int)
o, eu, ev, en = fgrid.frame(); a0, a1, b0, b1 = map(float, sys.argv[3].split(",")); ppm = float(sys.argv[4])
C = V[F].mean(1); keep = np.linalg.norm(C - o, axis=1) < 16
g = fgrid.grid(V, F, keep, o, eu, ev, en, a0, a1, b0, b1, ppm)
im = np.hstack([fgrid.gridlines(fgrid.shade(V, F, g), g), fgrid.gridlines(fgrid.shade(V, F, g, L, PAL), g)])
cv2.imwrite(sys.argv[2], im[..., ::-1], [1, 92]); np.save(sys.argv[2].rsplit(".", 1)[0] + "_h.npy", g["h"]); print(sys.argv[2], im.shape)
