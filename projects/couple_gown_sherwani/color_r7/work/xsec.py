"""horizontal cross-section image: xsec.py part.npz Z out.png [x0,x1,y0,y1] [ppm]"""
import sys, numpy as np, cv2
sys.path.insert(0, '.')
import r6
d = r6.load(sys.argv[1]); Z = float(sys.argv[2]); out = sys.argv[3]
box = [float(t) for t in sys.argv[4].split(',')] if len(sys.argv) > 4 else None
ppm = float(sys.argv[5]) if len(sys.argv) > 5 else 40
V, F, L = d['v'], d['f'], d['l']
T = V[F]; zmin = T[:, :, 2].min(1); zmax = T[:, :, 2].max(1)
m = (zmin <= Z) & (zmax >= Z)
PAL = {0: (168, 186, 230), 1: (20, 20, 20), 2: (200, 200, 200), 3: (0, 190, 255), 4: (131, 76, 133)}
x0, x1, y0, y1 = box
W = int((x1 - x0) * ppm); H = int((y1 - y0) * ppm)
img = np.full((H, W, 3), 255, np.uint8)
for f in np.flatnonzero(m):
    t = T[f]; pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        za, zb = t[a, 2], t[b, 2]
        if (za - Z) * (zb - Z) <= 0 and za != zb:
            u = (Z - za) / (zb - za); pts.append(t[a] + u * (t[b] - t[a]))
    if len(pts) >= 2:
        p = [(int((q[0] - x0) * ppm), int((q[1] - y0) * ppm)) for q in pts[:2]]
        cv2.line(img, p[0], p[1], PAL[int(L[f])], 2)
for gx in np.arange(np.ceil(x0), x1, 1.0):
    cv2.line(img, (int((gx - x0) * ppm), 0), (int((gx - x0) * ppm), 6), (0, 0, 0), 1)
for gy in np.arange(np.ceil(y0), y1, 1.0):
    cv2.line(img, (0, int((gy - y0) * ppm)), (6, int((gy - y0) * ppm)), (0, 0, 0), 1)
cv2.putText(img, f"z={Z} x[{x0},{x1}] y[{y0},{y1}] (y down = back)", (10, H - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
cv2.imwrite(out, img); print('wrote', out)
