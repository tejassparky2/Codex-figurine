"""Cylindrical height maps round a limb axis (wrist, forearm): the surface seen FROM THE AXIS outward, unwrapped.

    ax = fit_axis(V, F, at, R)            # tube axis near a point: normals (least-present direction) + circle fit,
                                          # refined on the faces that face away from the axis at ~ the tube radius
    cp = CylProj(V, F, ax, t0, t1, ppm)   # per pixel (t, theta) the face nearest the axis (first hit from inside)
    cp.R (radius, nan = none), cp.ids, cp.pix(X) -> (u, v, r)
The map's u = theta * r_ref * ppm (arc length at the reference radius), v = (t1 - t) * ppm.  Theta wraps."""
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import least_squares
import r6


class Axis:
    def __init__(self, a, d, r):
        self.a = np.asarray(a, float); self.d = np.asarray(d, float) / np.linalg.norm(d); self.r = float(r)
        e1 = np.cross(self.d, [0, 0, 1.0] if abs(self.d[2]) < 0.9 else [1.0, 0, 0]); e1 /= np.linalg.norm(e1)
        self.e1 = e1; self.e2 = np.cross(self.d, e1)

    def coords(self, X):
        W = np.asarray(X, float) - self.a
        t = W @ self.d; x = W @ self.e1; y = W @ self.e2
        return t, np.arctan2(y, x), np.hypot(x, y)

    def radial(self, X):
        W = np.asarray(X, float) - self.a; t = W @ self.d
        R = W - np.outer(t, self.d); n = np.linalg.norm(R, axis=1, keepdims=True)
        return R / np.maximum(n, 1e-12)


def _circle(u, w=None):
    w = np.ones(len(u)) if w is None else w
    c0 = np.average(u, axis=0, weights=w)
    q = least_squares(lambda q: (np.hypot(u[:, 0] - q[0], u[:, 1] - q[1]) - q[2]) * np.sqrt(w),
                      [c0[0], c0[1], np.average(np.hypot(*(u - c0).T), weights=w)], loss="soft_l1", f_scale=0.15).x
    return q


def fit_axis(V, F, at, R=3.0, iters=4, log=None, cen=None, sel_extra=None):
    """tube axis near `at`.  Start: the least-present normal direction of the faces in a ball (a tube's normals are
    all perpendicular to its axis) and a circle fit across it; then iterate on the faces whose normal points away
    from the axis (dot > 0.6) at a radius within 35 % of the fit (drops fingers, the gown, other bodies)."""
    cen = V[F].mean(1) if cen is None else cen
    N, A = r6.normals(V, F)
    sel = r6.ball(V, F, at, R, cen)
    if sel_extra is not None:
        sel &= sel_extra
    idx = np.flatnonzero(sel)
    C = (N[idx] * A[idx, None]).T @ N[idx]; w_, V_ = np.linalg.eigh(C); d = V_[:, 0]
    ax = Axis(cen[idx].mean(0), d, 1.0)
    keep = idx
    for it in range(iters):
        P = cen[keep] - ax.a
        u = np.c_[P @ ax.e1, P @ ax.e2]
        q = _circle(u, A[keep])
        a = ax.a + q[0] * ax.e1 + q[1] * ax.e2
        ax = Axis(a, ax.d, abs(q[2]))
        t, th, r = ax.coords(cen[idx])
        rad = ax.radial(cen[idx])
        good = ((N[idx] * rad).sum(1) > 0.6) & (np.abs(r - ax.r) < 0.35 * ax.r)
        keep = idx[good]
        if len(keep) < 30:
            break
        # axis direction again from the kept faces' normals
        C = (N[keep] * A[keep, None]).T @ N[keep]; w_, V_ = np.linalg.eigh(C); dn = V_[:, 0]
        if dn @ ax.d < 0:
            dn = -dn
        ax = Axis(ax.a, dn, ax.r)
        if log:
            log(f"    axis it{it}: a {ax.a.round(2)} d {ax.d.round(3)} r {ax.r:.2f} kept {len(keep)}/{len(idx)}")
    ax.kept = keep
    return ax


class CylProj:
    """per pixel (u = theta, v = t) the face nearest the axis (triangles rasterised, nearest drawn last)."""
    def __init__(self, V, F, ax, t0, t1, ppm=40.0, rmax=None, sel=None, cen=None):
        import cv2
        self.ax, self.t0, self.t1, self.ppm = ax, t0, t1, ppm
        self.rref = ax.r
        cen = V[F].mean(1) if cen is None else cen
        rmax = rmax or 2.5 * ax.r
        idx = np.flatnonzero(sel) if sel is not None else np.arange(len(F))
        t, th, r = ax.coords(cen[idx])
        m = (t > t0 - 0.5) & (t < t1 + 0.5) & (r < rmax)
        idx, t, th, r = idx[m], t[m], th[m], r[m]
        self.Wu = int(np.ceil(2 * np.pi * self.rref * ppm)); self.Hv = int(np.ceil((t1 - t0) * ppm)) + 1
        Fi = F[idx]
        tv, thv, rv = ax.coords(V[Fi.ravel()])
        tv = tv.reshape(-1, 3); thv = thv.reshape(-1, 3)
        thv = th[:, None] + np.angle(np.exp(1j * (thv - th[:, None])))          # unwrap round the centroid
        U = np.mod(th, 2 * np.pi)[:, None] + (thv - th[:, None])
        U = U * self.rref * ppm; Vv = (t1 - tv) * ppm
        order = np.argsort(-r)                                                  # far first, nearest last
        ids = np.full((self.Hv, self.Wu + 2 * 64), -1, np.int32)
        S = 8                                                                   # sub-pixel bits
        for k in order:
            pts = np.stack([U[k] + 64, Vv[k]], 1)
            if np.ptp(pts[:, 0]) > self.Wu / 2:
                continue
            p = np.round(pts * (1 << S)).astype(np.int32)
            cv2.fillConvexPoly(ids, p, int(k), lineType=cv2.LINE_8, shift=S)
        # wrap the margins
        core = ids[:, 64:64 + self.Wu].copy()
        left = ids[:, :64]; right = ids[:, 64 + self.Wu:]
        m1 = (left >= 0) & (core[:, self.Wu - 64:] < 0); core[:, self.Wu - 64:][m1] = left[m1]
        m2 = (right >= 0) & (core[:, :right.shape[1]] < 0); core[:, :right.shape[1]][m2] = right[m2]
        loc = core
        self.ids = np.where(loc >= 0, idx[np.maximum(loc, 0)], -1)
        self.R = np.where(loc >= 0, r[np.maximum(loc, 0)], np.nan)
        self.T = np.where(loc >= 0, t[np.maximum(loc, 0)], np.nan)

    def pix(self, X):
        t, th, r = self.ax.coords(X)
        return np.mod(th, 2 * np.pi) * self.rref * self.ppm, (self.t1 - t) * self.ppm, r

    def sample(self, img, X, order=1):
        u, v, _ = self.pix(X)
        pad = 4
        P = np.concatenate([img[:, -pad:], img, img[:, :pad]], 1)
        return ndi.map_coordinates(P, [v, u + pad], order=order, mode="nearest")


def wrap_filter(fn, img, pad, *a, **k):
    """apply an image filter with theta (columns) wrapping."""
    P = np.concatenate([img[:, -pad:], img, img[:, :pad]], 1)
    return fn(P, *a, **k)[:, pad:-pad]
