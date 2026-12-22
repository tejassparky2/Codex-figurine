"""eyeball sphere + opening per eye in the face frame (r1b).  eye(g, seed_ab) -> dict(c, r, res, O)"""
import numpy as np
from scipy import ndimage as ndi


def fit_sphere(P, w=None):
    w = np.ones(len(P)) if w is None else w
    A = np.c_[2 * P, np.ones(len(P))] * w[:, None]; b = (P ** 2).sum(1) * w
    x = np.linalg.lstsq(A, b, rcond=None)[0]; c = x[:3]; return c, float(np.sqrt(max(x[3] + c @ c, 1e-9)))


def eye(g, seed_ab, r0=1.0, iters=8, tol=0.10):
    a, b, Pm = g["a"], g["b"], g["P"]
    ok = np.isfinite(a)
    d2 = np.hypot(a - seed_ab[0], b - seed_ab[1])
    m = ok & (d2 < r0)
    Pp = Pm[m]; w = np.ones(len(Pp))
    for _ in range(iters):
        c, r = fit_sphere(Pp, w)
        res = np.linalg.norm(Pp - c, axis=1) - r
        s = max(np.median(np.abs(res)) * 1.5, 0.01)
        w = 1.0 / (1.0 + (res / s) ** 2)
    res = np.full(a.shape, np.nan)
    res[ok] = np.linalg.norm(Pm[ok] - c, axis=1) - r
    near = ok & (np.abs(res) < tol)
    lab, n = ndi.label(near)
    iy, ix = np.unravel_index(np.nanargmin(np.where(ok, d2, np.inf)), a.shape)
    O = lab == lab[iy, ix] if lab[iy, ix] > 0 else np.zeros_like(near)
    return dict(c=c, r=r, res=res, O=O, seed_px=(ix, iy))
