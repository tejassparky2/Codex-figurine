"""clay_smooth.py : owner rule 2026-12-18 "if any painted to match art out of clay then clay must be smoothed".
smooth_along(V, F, pts, r, feather, wave) flattens leftover clay (old brow ridge, hair line) along a 3D polyline that lies on the surface:
height field in the local tangent frame, biharmonic smoothing with a weak data term (ripples shorter than `wave` mm go, the form stays), full strength within r mm of the line,
faded to nothing over `feather` mm.  Vertices only move along the local normal; faces, labels and watertightness are untouched.
CLI: clay_smooth.py IN.npz OUT.npz --line x,y,z x,y,z ... [--r 1.1 --feather .9 --wave 3.2]   (repeat --line for more ridges; all other arrays are copied)"""
import argparse, numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import spsolve; from scipy.interpolate import LinearNDInterpolator; from scipy.ndimage import map_coordinates

def smooth_along(V, F, pts, r=1.1, feather=.9, wave=3.2, h=.05, log=print):
    V = V.copy(); P = np.array(pts, float); R0 = r + feather + .6; C = V[F].mean(1)
    def seg(X, Q):                                   # distance to the polyline
        d = np.full(len(X), np.inf)
        for a, b in zip(Q[:-1], Q[1:]):
            t = np.clip(((X - a) @ (b - a)) / max((b - a) @ (b - a), 1e-12), 0, 1); d = np.minimum(d, np.linalg.norm(X - a - t[:, None] * (b - a), axis=1))
        return d
    q = np.flatnonzero(seg(C, P) < R0 + 1.5); N = np.cross(V[F[q, 1]] - V[F[q, 0]], V[F[q, 2]] - V[F[q, 0]]); vn = np.zeros_like(V)
    for j in range(3): np.add.at(vn, F[q, j], N)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12); s0 = seg(C[q], P) < r; n = N[s0].sum(0); n /= np.linalg.norm(n)
    c = P.mean(0); u = P[-1] - P[0]; u -= (u @ n) * n; u /= np.linalg.norm(u); R = np.array([u, np.cross(n, u), n]); L2 = ((P - c) @ R.T)[:, :2]
    i = np.unique(F[q]); i = i[vn[i] @ n > .2]; Q = (V[i] - c) @ R.T; lo, hi = L2.min(0) - R0, L2.max(0) + R0
    gx, gy = np.arange(lo[0], hi[0], h), np.arange(lo[1], hi[1], h); G = np.stack(np.meshgrid(gx, gy, indexing="ij"), -1); D = LinearNDInterpolator(Q[:, :2], Q[:, 2])(G)
    W = np.clip((r + feather - seg(G.reshape(-1, 2), L2).reshape(G.shape[:2])) / feather, 0, 1); W = W * W * (3 - 2 * W); W[~np.isfinite(D)] = 0; un = W > 0; un[:3] = un[-3:] = False; un[:, :3] = un[:, -3:] = False
    nx, ny = un.shape; d1 = lambda k: sp.diags([1., -2., 1.], [-1, 0, 1], (k, k)) / h**2; Lp = (sp.kron(d1(nx), sp.eye(ny)) + sp.kron(sp.eye(nx), d1(ny))).tocsr()
    Df = np.where(np.isfinite(D), D, 0).ravel(); U = un.ravel(); B = Lp[np.asarray((abs(Lp) @ U.astype(float)) > 0).ravel()]; mu = (2 * np.pi / wave)**4
    S = Df.copy(); S[U] = spsolve((B[:, U].T @ B[:, U] + mu * sp.eye(U.sum())).tocsc(), mu * Df[U] - B[:, U].T @ (B[:, ~U] @ Df[~U]))
    ij = [(Q[:, 0] - gx[0]) / h, (Q[:, 1] - gy[0]) / h]; near = np.abs(Q[:, 2] - map_coordinates(Df.reshape(un.shape), ij, order=1, cval=1e9)) < .3
    mv = np.where(near, map_coordinates(np.where(un, W, 0), ij, order=1) * (map_coordinates(S.reshape(un.shape), ij, order=1) - Q[:, 2]), 0); V[i] += mv[:, None] * n
    log(f"  clay_smooth: {(np.abs(mv) > 1e-4).sum()} vertices, max move {np.abs(mv).max():.3f} mm"); return V

if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument("src"); a.add_argument("dst"); a.add_argument("--line", nargs="+", action="append", required=True)
    a.add_argument("--r", type=float, default=1.1); a.add_argument("--feather", type=float, default=.9); a.add_argument("--wave", type=float, default=3.2); a = a.parse_args(); z = np.load(a.src); o = {k: z[k] for k in z.files}; V = z["v"].astype(float)
    for l in a.line: V = smooth_along(V, z["f"].astype(np.int64), [[float(x) for x in p.split(",")] for p in l], a.r, a.feather, a.wave)
    o["v"] = V.astype(z["v"].dtype); np.savez(a.dst, **o)
