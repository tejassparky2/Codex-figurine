"""Horizontal sections of the figure (upright frame): area of each connected region per height.
Usage: a22_neck.py Figure.npz z0 z1 step  -> prints regions near the body axis."""
import sys, numpy as np
from scipy import ndimage
f = np.load(sys.argv[1]); V = f["v"].astype(np.float64); F = f["f"]
z0, z1, st = map(float, sys.argv[2:5]); px = 0.1
T = V[F]
def section(z):
    zt = T[:, :, 2]; m = (zt.min(1) < z) & (zt.max(1) > z); t = T[m]
    segs = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        pa, pb = t[:, a], t[:, b]; s = (pa[:, 2] - z) * (pb[:, 2] - z) < 0
        w = (z - pa[s, 2]) / (pb[s, 2] - pa[s, 2]); segs.append((s, pa[s, :2] + (pb[s, :2] - pa[s, :2]) * w[:, None]))
    P = np.full((len(t), 2, 2), np.nan); k = np.zeros(len(t), int)
    for s, p in segs:
        idx = np.where(s)[0]; P[idx, k[idx]] = p; k[idx] += 1
    P = P[k == 2]
    xmin, ymin = P[..., 0].min() - 1, P[..., 1].min() - 1
    nx = int((P[..., 0].max() + 1 - xmin) / px) + 1; ny = int((P[..., 1].max() + 1 - ymin) / px) + 1
    ys = ymin + (np.arange(ny) + 0.5) * px; img = np.zeros((ny, nx), bool)
    a, b = P[:, 0], P[:, 1]
    lo, hi = np.minimum(a[:, 1], b[:, 1]), np.maximum(a[:, 1], b[:, 1])
    for j, y in enumerate(ys):
        s = (lo <= y) & (hi > y)
        if not s.any(): continue
        w = (y - a[s, 1]) / (b[s, 1] - a[s, 1]); xs = np.sort(a[s, 0] + (b[s, 0] - a[s, 0]) * w)
        for x0, x1 in zip(xs[0::2], xs[1::2]):
            img[j, int((x0 - xmin) / px):int((x1 - xmin) / px) + 1] = True
    lab, n = ndimage.label(img); out = []
    for i in range(1, n + 1):
        yy, xx = np.nonzero(lab == i); A = len(yy) * px * px
        if A < 1: continue
        cx, cy = xmin + xx.mean() * px, ymin + yy.mean() * px
        # thinnest width: 2 x max distance-to-edge (inscribed circle)
        d = ndimage.distance_transform_edt(lab == i) * px
        out.append((A, cx, cy, 2 * d.max(), np.ptp(xx) * px, np.ptp(yy) * px))
    return sorted(out, reverse=True)
for z in np.arange(z0, z1 + 1e-6, st):
    r = section(z)
    print(f"z {z:6.1f}: " + "; ".join(f"{A:6.1f} mm2 at ({cx:5.1f},{cy:5.1f}) w {wx:4.1f}x{wy:4.1f} core {c:4.1f}" for A, cx, cy, c, wx, wy in r[:4]))
