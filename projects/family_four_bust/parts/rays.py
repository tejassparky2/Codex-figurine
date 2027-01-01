"""rays.py : all crossings of straight lines (direction d, horizontal) through the closed model on a grid, with the person each crossing belongs to."""
import numpy as np, numba as nb
@nb.njit(cache=True)
def _count(T, nx, ny, cnt):
    for k in range(len(T)):
        x0, y0, _, x1, y1, _, x2, y2, _ = T[k]; det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-12: continue
        for i in range(max(0, int(np.ceil(min(x0, x1, x2)))), min(nx - 1, int(np.floor(max(x0, x1, x2)))) + 1):
            for j in range(max(0, int(np.ceil(min(y0, y1, y2)))), min(ny - 1, int(np.floor(max(y0, y1, y2)))) + 1):
                b = ((i - x0) * (y2 - y0) - (x2 - x0) * (j - y0)) / det; c = ((x1 - x0) * (j - y0) - (i - x0) * (y1 - y0)) / det
                if b >= 0 and c >= 0 and b + c < 1: cnt[i, j] += 1
@nb.njit(cache=True)
def _fill(T, g, nx, ny, M, n, t, who, sg):
    for k in range(len(T)):
        x0, y0, z0, x1, y1, z1, x2, y2, z2 = T[k]; det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-12: continue
        for i in range(max(0, int(np.ceil(min(x0, x1, x2)))), min(nx - 1, int(np.floor(max(x0, x1, x2)))) + 1):
            for j in range(max(0, int(np.ceil(min(y0, y1, y2)))), min(ny - 1, int(np.floor(max(y0, y1, y2)))) + 1):
                b = ((i - x0) * (y2 - y0) - (x2 - x0) * (j - y0)) / det; c = ((x1 - x0) * (j - y0) - (i - x0) * (y1 - y0)) / det
                if b >= 0 and c >= 0 and b + c < 1:
                    q = n[i, j]
                    if q < M: t[i, j, q] = z0 + b * (z1 - z0) + c * (z2 - z0); who[i, j, q] = g[k]; sg[i, j, q] = 1 if det > 0 else -1; n[i, j] += 1
def frame(d):
    d = np.array([d[0], d[1], 0.]) / np.hypot(d[0], d[1]); return np.stack([np.cross(d, [0, 0, 1.]), [0, 0, 1.], d])          # rows: u (across), w (up), t (the way in)
def cross(v, f, g, d, h=.2, pad=2.):
    """-> t, who, n (sorted along d), u0, w0"""
    R = frame(d); q = v @ R.T; u0, w0 = q[:, 0].min() - pad + .00137, -pad + .00071; nx, ny = int((q[:, 0].max() - u0 + pad) / h) + 1, int((q[:, 1].max() - w0 + pad) / h) + 1
    q = np.stack([(q[:, 0] - u0) / h, (q[:, 1] - w0) / h, q[:, 2]], 1); T = q[f].reshape(-1, 9); n = np.zeros((nx, ny), np.int32); _count(T, nx, ny, n); M = int(n.max()); t = np.full((nx, ny, M), np.inf, np.float32); who = np.full((nx, ny, M), -1, np.int8); sg = np.zeros((nx, ny, M), np.int8); n[:] = 0; _fill(T, g.astype(np.int8), nx, ny, M, n, t, who, sg)
    o = np.argsort(t, 2, kind='stable'); return np.take_along_axis(t, o, 2), np.take_along_axis(who, o, 2), np.take_along_axis(sg, o, 2), n, u0, w0, R
