"""A person's OWN sculpted hand laid flat on another body's back (owner 2026-12-22: "Why mom has only 3 fingers and there are color leaks").
The back of the hand faces the viewer behind them (all 4 fingers + thumb show), it is seated so that its height over the cloth is even, and everything
under it is filled straight down: the web Tripo left between the fingers and the leg (a skin-coloured skirt round the fingertips) is trimmed off."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.ndimage import maximum_filter
import arm_pieces as A; nd = A.nd; G = A.G
def rot(ax, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])
class Hand:
    """donor(V, F, faces of the arm, box, view = yaw from which the back of the hand is seen, mirror)  fingers of the donor point down (-z)"""
    def __init__(s, V, F, arm, near, box, view, mirror, c0):
        s.dg = A.Grid(box); P = s.dg.pts(); o = s.dg.inside(V, F); C = V[F].mean(1); od = np.zeros_like(o); od[o] = arm[near][cKDTree(C[near]).query(P[o], workers=-1)[1]]
        lab, n = nd.label(od); s.od = lab == 1 + np.argmax(nd.sum(od, lab, range(1, n + 1))); s.ds = nd.gaussian_filter(A.exact(A.sdf(s.od), P, V, F, arm & near), 2.); s.c0 = np.array(c0, float)
        t = np.radians(view); nb = np.array([-np.sin(t), -np.cos(t), 0]); right = np.array([np.cos(t), -np.sin(t), 0]); sg = 1 if mirror else -1                # right = the thumb side in that view
        s.R0 = np.stack([-sg * np.array([0, 0, 1.]), nb, right]); f = F[arm & near]; N = np.cross(V[f[:, 1]] - V[f[:, 0]], V[f[:, 2]] - V[f[:, 0]]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12; k = N @ nb > .55; s.top = V[f].mean(1)[k]
        s.sg = sg
    def seat(s, E, tilt, back, height, rng):
        """turn it (yaw round z, twist round the fingers) and set its depth so that the height over the cloth follows height(donor z)"""
        P = s.top[(s.top[:, 2] > rng[0]) & (s.top[:, 2] < rng[1])]; P = P[np.random.default_rng(0).permutation(len(P))[:4000]]; tg = np.interp(P[:, 2], *height)
        def fwd(p): R = rot('z', p[0]) @ rot('x', p[1]) @ rot('y', tilt) @ s.R0; return R, np.array([E[0], p[2], E[1]])
        def res(p): R, e = fwd(p); T = (P - s.c0) @ R.T + e; return T[:, 1] - back(T[:, 0], T[:, 2]) - tg
        r = least_squares(res, [0, 0, 18.], loss='soft_l1', f_scale=.5, bounds=([-35, -35, 8], [35, 35, 32])); s.R, s.E = fwd(r.x); d = res(r.x); print('seated: yaw %.0f twist %.0f y %.1f, height error %.2f mm (90 %% %.2f)' % (*r.x, np.abs(d).mean(), np.percentile(np.abs(d), 90)))
    def field(s, Q, ys, hmin, frac=.6, rnd=.65, edge=1.2, tipz=None):
        """hand field on the target grid + donor height of every voxel; ys = cloth height per (x, z) column"""
        q = (Q - s.E.astype('f4')) @ s.R.astype('f4') + s.c0.astype('f4'); H = nd.map_coordinates(s.ds, [(q[..., i] - s.dg.ax[i][0]) / G for i in range(3)], order=1, mode='nearest'); out = np.zeros(H.shape, bool)
        for i in range(3): out |= (q[..., i] < s.dg.ax[i][0]) | (q[..., i] > s.dg.ax[i][-1])
        H[out] = np.maximum(H[out], 1.); zd = q[..., 2]; y = Q[..., 1]; low = y < (ys + hmin)[:, None, :]; sil = np.where(low, 9., H).min(1)
        in_ = (H < 0) & ~low; top = np.where(in_.any(1), y.max() - np.argmax(np.flip(in_, 1), 1) * G - ys, 0.); near_ = maximum_filter(nd.gaussian_filter(top, 2.), size=int(2.4 / G)); web = (top > 0) & (top < frac * near_)     # low scraps beside a finger = web
        keep = nd.gaussian_filter(((sil < 0) & ~web).astype('f4'), 3.) > .5; d2 = lambda m: nd.distance_transform_edt(m) * G; core = d2(keep) > rnd; tip = np.ones(keep.shape, bool) if tipz is None else zd[:, zd.shape[1] // 2, :] < tipz; keep = np.where(tip, d2(~core) < rnd, keep)          # opening: round finger ends only (it ate the thumb)
        sil = nd.gaussian_filter((d2(~keep) - d2(keep)).astype('f4'), 2.); fill = np.flip(np.minimum.accumulate(np.flip(H, 1), 1), 1); return A.smax(fill, np.broadcast_to(sil[:, None, :], fill.shape), (.45 + (edge - .45) * nd.gaussian_filter(tip.astype('f4'), 5.))[:, None, :]), zd
    def at(s, h):
        k = int((h - s.dg.ax[2][0]) / G); i, j = np.nonzero(s.od[:, :, k]); c = np.array([s.dg.ax[0][i].mean(), s.dg.ax[1][j].mean(), h]); return tuple(s.R @ (c - s.c0) + s.E), np.sqrt(len(i) * G * G / np.pi)
def cloth(g, V, F):
    """height map (largest y) of the body the hand rests on"""
    o = g.inside(V, F); any_ = o.any(1); ys = np.where(any_, g.ax[1][o.shape[1] - 1 - np.argmax(np.flip(o, 1), 1)], g.ax[1][0]).astype('f4'); from scipy.interpolate import RegularGridInterpolator as I
    ys = nd.gaussian_filter(ys, 4.); f = I((g.ax[0], g.ax[2]), ys, bounds_error=False, fill_value=None); return o, ys, lambda x, z: f(np.c_[x, z])
def thumb(D, Q, a, b, back, k=1.0):
    """full round thumb (a, b = (x, z, radius, height of its middle over the cloth)), filled down to the cloth and blended in: Tripo's own thumb was half sunk in the leg, only a thorn came out"""
    p, q = (np.array([v[0], float(back(np.array([v[0]]), np.array([v[1]]))[0]) + v[3], v[1]], 'f4') for v in (a, b)); u = q - p; w = np.clip((Q - p) @ u / float(u @ u), 0, 1); t = np.linalg.norm(Q - p - w[..., None] * u, axis=-1) - (a[2] + (b[2] - a[2]) * w)
    t = np.flip(np.minimum.accumulate(np.flip(t, 1), 1), 1).astype(D.dtype); return -A.smax(-D, -t, k)
