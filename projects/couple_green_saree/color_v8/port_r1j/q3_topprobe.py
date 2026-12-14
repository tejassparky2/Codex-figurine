"""q3 probe of the forehead hairline / parting: height | crease | labels (+ flag green) along the bride normal tilted
ELEV deg up, centred at the front-most face near (U0, V0).  usage: q3_topprobe.py IN.npz OUT.png U0 V0 ELEV HALF"""
import sys
import numpy as np, cv2
from scipy import ndimage as ndi
import j_common as jc
from j_common import hmap
IN, OUT = sys.argv[1], sys.argv[2]; U0, V0, EL, HALF = map(float, sys.argv[3:7]); P = 50
z = np.load(IN); V = z["v"].astype(float); F = z["f"].astype(np.int64); L = z["l"].astype(np.int64); per = z["person"]
o, R, U, N, _ = jc._frame("bride")
c = V[F].mean(1); q = c - o; u, v = q @ R, q @ U
th = np.radians(EL); nd = np.cos(th) * N + np.sin(th) * U; nd /= np.linalg.norm(nd)
up = -np.sin(th) * N + np.cos(th) * U
k = (per == 1) & (np.abs(u - U0) < 0.6) & (np.abs(v - V0) < 0.6)
at = c[k][np.argmax(c[k] @ nd)]
sel = (per == 1) & (np.linalg.norm(c - at, axis=1) < HALF * 2.2)
pr = hmap.Proj(V, F, at, nd, up, HALF, P, sel)
ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0)
cr = np.clip(np.nan_to_num(hmap.crease(pr.H, P, 0.04)), 0, 10)
cr = cv2.GaussianBlur(cr.astype(np.float32), (0, 0), 1.5)
Lim = np.where(ok, L[fid], -1)
COL = {0: (168, 186, 230), 1: (30, 30, 30), 2: (250, 250, 250), 3: (51, 204, 255), 4: (60, 140, 40), 5: (40, 40, 200)}
lab = np.zeros(Lim.shape + (3,), np.uint8)
for kk, cc in COL.items(): lab[Lim == kk] = cc
im = [hmap.vis(pr.H), hmap.vis(cr, 0, 4), lab]
for x in im: hmap.contour(x, Lim == 1, (255, 0, 255))
cv2.imwrite(OUT, np.concatenate(im, 1)); print("ok", np.round(at, 2))
