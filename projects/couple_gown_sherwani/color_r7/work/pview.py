"""projected label view in a frame: pview.py part.npz out.jpg X,Y,Z NX,NY,NZ HALF [PPM]
panels: height shading + label boundaries | flat labels | crease"""
import sys, numpy as np, cv2
sys.path.insert(0, '.')
import r6, hmap
d = r6.load(sys.argv[1]); out = sys.argv[2]
C = np.array([float(x) for x in sys.argv[3].split(',')]); N = np.array([float(x) for x in sys.argv[4].split(',')]); N /= np.linalg.norm(N)
half = float(sys.argv[5]); ppm = float(sys.argv[6]) if len(sys.argv) > 6 else 100
V, F, L = d['v'], d['f'], d['l']; cen = V[F].mean(1)
R = float(sys.argv[7]) if len(sys.argv) > 7 else half * 1.8
sel = r6.ball(V, F, C, R, cen)
pr = hmap.Proj(V, F, C, N, [0, 0, 1], half, ppm, sel)
ok = pr.ids >= 0; fid = np.maximum(pr.ids, 0); lab = np.where(ok, L[fid], -1)
PAL = {0: (168, 186, 230), 1: (20, 20, 20), 2: (250, 250, 250), 3: (51, 204, 255), 4: (131, 76, 133), -1: (60, 60, 60)}
fl = np.zeros(lab.shape + (3,), np.uint8)
for k, c in PAL.items(): fl[lab == k] = c
fl[ok & d['protect'][fid]] = (fl[ok & d['protect'][fid]] * 0.6 + np.array([0, 160, 0]) * 0.4).astype(np.uint8)
g = hmap.vis(pr.H)
e = (np.diff(lab, axis=0, prepend=lab[:1]) != 0) | (np.diff(lab, axis=1, prepend=lab[:, :1]) != 0)
g[e] = (0, 0, 255)
cr = hmap.crease(pr.H, ppm, 0.03); cr = cv2.GaussianBlur(np.clip(np.nan_to_num(cr), 0, 20).astype(np.float32), (0, 0), 1.0)
cv = hmap.vis(cr, 0, 10); cv[e] = (0, 0, 255)
cv2.imwrite(out, np.concatenate([g, fl, cv], 1))
print('wrote', out, pr.W)
