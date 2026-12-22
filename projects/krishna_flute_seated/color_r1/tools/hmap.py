"""face-frame height map (r1b): GPU id render (near-ortho, fov 1 deg) of a face set, per pixel the exact hit point on
the face's plane, its frame coords (a, b, h).  grid(...) returns dict(a, b, h, P, fid, cam, ppm)."""
import sys, math
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parent))
import rv, ffcam


def grid(V, F, keep, o, eu, ev, en, ab=(0.0, 0.0), half=8.0, ppm=80):
    W = int(round(2 * half * ppm))
    sub = np.flatnonzero(keep)
    lk = rv.Look(V, F[sub], np.zeros(len(sub), np.int16))
    cam = ffcam.cam(o, eu, ev, en, ab, half, W, fov_deg=1.0)
    ids = ffcam.ids(lk, cam)
    fid = np.where(ids >= 0, sub[np.clip(ids, 0, len(sub) - 1)], -1)
    # pixel rays
    jj, ii = np.meshgrid(np.arange(W), np.arange(W))
    t = math.tan(cam.fov / 2)
    nx = (jj + 0.5) / W * 2 - 1; ny = 1 - (ii + 0.5) / W * 2
    f, s, u, eye = (np.asarray(x, float) for x in (cam.f, cam.s, cam.u, cam.eye))
    d = f[None, None] + nx[..., None] * t * s + ny[..., None] * t * u
    P = np.full((W, W, 3), np.nan)
    ok = fid >= 0
    T = V[F[fid[ok]]].astype(float)
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    dd = d[ok]
    lam = ((T[:, 0] - eye) * n).sum(1) / np.where(np.abs((dd * n).sum(1)) < 1e-9, 1e-9, (dd * n).sum(1))
    P[ok] = eye + lam[:, None] * dd
    rel = P - o
    return dict(a=rel @ eu, b=rel @ ev, h=rel @ en, P=P, fid=fid, cam=cam, ppm=ppm, half=half, ab=ab, W=W)


def to_px(g, P):
    q = g["cam"].project(P)
    return q[:, 0], q[:, 1]


def sample(img, g, P, fill=np.nan):
    """bilinear sample of a (W, W) image at the projections of 3D points P."""
    x, y = to_px(g, P)
    W = img.shape[0]
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int)
    fx = x - x0; fy = y - y0
    out = np.full(len(P), fill, float)
    ok = (x0 >= 0) & (y0 >= 0) & (x0 < W - 1) & (y0 < W - 1)
    x0, y0, fx, fy = x0[ok], y0[ok], fx[ok], fy[ok]
    out[ok] = (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy)
               + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)
    return out
