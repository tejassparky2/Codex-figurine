import sys; sys.path.insert(0, '.')
import numpy as np, cv2
import r6, hmap
d = r6.load(sys.argv[1] + '/groom.npz'); V, F, L = d['v'], d['f'], d['l']; cen = V[F].mean(1)
m = np.load('work/g7_map.npz'); c, n = m['c'], m['n']
col = np.array([[168,186,230],[16,14,14],[255,255,255],[51,204,255],[131,76,133]], np.uint8)
outs = []
for tilt in [0, 40, -40]:
    # rotate the view direction about the frame's up (z) axis by tilt degrees
    t = np.radians(tilt); up = np.array([0, 0, 1.0])
    nn = n * np.cos(t) + np.cross(up, n) * np.sin(t) + up * (up @ n) * (1 - np.cos(t))
    sel = r6.ball(V, F, c, 7, cen)
    pr = hmap.Proj(V, F, c, nn, [0, 0, 1], 3.2, 100, sel)
    ok = pr.ids >= 0; lb = np.where(ok[..., None], col[L[np.maximum(pr.ids, 0)]], 255)
    sh = hmap.vis(pr.H)
    outs.append(np.concatenate([lb, (sh * 0.5 + lb * 0.5).astype(np.uint8)], 0))
cv2.imwrite(sys.argv[2], np.concatenate(outs, 1))
