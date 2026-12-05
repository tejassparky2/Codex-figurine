"""Axis of a surface of revolution (bangles, a wrist, a watch case) from the face normals: every normal line of a
surface of revolution meets its axis.  Line-complex fit (Pottmann & Wallner): the axis (d, m = a x d) minimises
sum w (d.(p x n) + n.m)^2 with |d| = 1, solved by eliminating m (6x6 -> 3x3 eigenproblem), robustly reweighted
(faces of a hand / a finger next to the bangle are outliers).
fit(P, N, w) -> (a point on the axis, unit direction, inlier weights)"""
import numpy as np


def fit(P, N, w=None, iters=8, sigma=0.15):
    P = np.asarray(P, float); N = np.asarray(N, float)
    w0 = np.ones(len(P)) if w is None else np.asarray(w, float)
    ctr = np.average(P, axis=0, weights=w0); Q = P - ctr
    Fm = np.c_[np.cross(Q, N), N]
    wt = w0.copy()
    for it in range(iters):
        M = (Fm * wt[:, None]).T @ Fm
        A, B, C = M[:3, :3], M[:3, 3:], M[3:, 3:]
        Ci = np.linalg.pinv(C)
        S = A - B @ Ci @ B.T
        ev, evec = np.linalg.eigh(S)
        d = evec[:, 0]
        m = -Ci @ B.T @ d
        res = np.abs(Fm @ np.r_[d, m]) / np.maximum(np.linalg.norm(np.cross(N, d), axis=1), 0.2)
        wt = w0 / (1 + (res / sigma) ** 2)
    a = np.cross(d, m) + ctr
    return a, d / np.linalg.norm(d), wt / w0, res


def first_hit(t, th, r, dt=0.1, dth=np.radians(4), tol=0.2):
    """faces nearest the axis in their (t, theta) bin (within tol mm of the bin's minimum radius): the surface seen
    from inside the limb; a gown or a hand behind it is dropped."""
    key = np.floor(t / dt).astype(np.int64) * 10000 + np.floor((th + np.pi) / dth).astype(np.int64)
    u, inv = np.unique(key, return_inverse=True)
    rmin = np.full(len(u), np.inf); np.minimum.at(rmin, inv, r)
    return r <= rmin[inv] + tol


def fit_limb(cen, N, A, at, free, R0=2.5, band_t=1.5, iters=8, log=None):
    """axis of a limb / bangle stack near a surface point `at`: line-complex fit in a ball, then repeated on the
    band |t - t(at)| < band_t, 0.6..1.4 x radius, first-hit faces only; keeps the best-scoring solution.
    -> (a, d, radius, info)"""
    sel = np.flatnonzero((np.linalg.norm(cen - np.asarray(at, float), axis=1) < R0) & free)
    a, d, wt, res = fit(cen[sel], N[sel], A[sel])
    W = cen[sel] - a; t = W @ d; r = np.linalg.norm(W - np.outer(t, d), axis=1)
    rr = float(np.median(r[wt > 0.5])) if (wt > 0.5).any() else float(np.median(r))
    best = (float(np.mean(wt > 0.5)), a, d, rr)
    for it in range(iters):
        t0 = (np.asarray(at, float) - a) @ d
        W = cen - a; t = W @ d; Rv = W - np.outer(t, d); r = np.linalg.norm(Rv, axis=1)
        e1 = np.cross(d, [0, 0, 1.0] if abs(d[2]) < 0.9 else [1.0, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
        th = np.arctan2(Rv @ e2, Rv @ e1)
        band = (np.abs(t - t0) < band_t) & (r < 1.4 * rr) & (r > 0.6 * rr) & free
        sel = np.flatnonzero(band)
        if len(sel) < 50:
            break
        sel = sel[first_hit(t[sel], th[sel], r[sel])]
        a2, d2, wt, res = fit(cen[sel], N[sel], A[sel])
        if d2 @ d < 0:
            d2 = -d2
        W = cen[sel] - a2; tt = W @ d2; rv = np.linalg.norm(W - np.outer(tt, d2), axis=1)
        inl = wt > 0.5
        score = float(np.mean(inl))
        rr2 = float(np.median(rv[inl])) if inl.any() else rr
        ang = float(np.degrees(np.arccos(np.clip(abs(d2 @ d), -1, 1))))
        if log:
            log(f"    limb axis it{it}: dir {d2.round(3)} r {rr2:.2f} faces {len(sel)} inliers {score:.2f} turn {ang:.1f} deg")
        if score >= best[0] * 0.9:
            a, d, rr = a2, d2, rr2
            if score > best[0]:
                best = (score, a, d, rr)
        else:
            break
        if ang < 0.3:
            break
    return best[1], best[2], best[3], {"inliers": round(best[0], 2)}
