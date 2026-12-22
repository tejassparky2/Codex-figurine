"""A whole hand that Tripo sculpted lying on a BODY (beach couple: his right hand on her waist), unrolled from that round waist and laid on another
person's back (owner 2026-12-22: "it's no more looks like human palm it looks like frog").  Every sculpted finger, nail and the thumb stay as they are:
only the curve of the body under the hand is exchanged.   python wrap_hand.py   -> donor_beach_hand.npz (once)"""
import sys, numpy as np, scipy.sparse as sp
from pathlib import Path
import arm_pieces as A; nd = A.nd; G = A.G; N = A.O / 'donor_beach_hand.npz'; GLB = A.R / 'projects/beach_couple_wave/models/couple_textured.glb'
AX = np.array([-9.1, -9.6]); Z0, HM, KF = 58., 1.8, 3                    # axis of her waist in the donor frame (150 mm tall, front = -y), height zero, mean finger height
theta = lambda x, y: np.mod(np.arctan2(y - AX[1], x - AX[0]), 2 * np.pi)
def basis(t, z): u = (z - Z0) / 8; T = [np.ones_like(t)] + [g(k * t) for k in range(1, KF + 1) for g in (np.cos, np.sin)]; return np.stack([q * u ** p for q in T for p in range(3)], -1)
def arc(co): T = np.linspace(0, 2 * np.pi, 1441); r = basis(T, np.full(len(T), Z0)) @ co + HM; a = np.r_[0, np.cumsum(r[:-1] * np.diff(T))]; return T, a - np.interp(np.radians(235), T, a)
def make():
    import glbread; from scipy.sparse.csgraph import connected_components as cc; from scipy.spatial import cKDTree
    r = glbread.load_colored(str(GLB)); v = np.asarray(r[0], float); f0 = np.asarray(r[1], int); c = np.asarray(r[2], float)[:, :3]; c = c * 255 if c.max() <= 1.01 else c
    v = np.c_[v[:, 0], -v[:, 2], v[:, 1]]; v -= [v[:, 0].mean(), v[:, 1].mean(), v[:, 2].min()]; v *= 150 / np.ptp(v[:, 2]); V, i = np.unique(np.round(v, 5), axis=0, return_inverse=True); F = i.ravel()[f0]; k = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F = F[k]; c = c[f0[k]].mean(1); C = V[F].mean(1)
    s = (c[:, 0] > 110) & (c[:, 2] < .55 * c[:, 0]) & (C[:, 0] > -30) & (C[:, 0] < -1) & (C[:, 2] > 50) & (C[:, 2] < 82); g = F[s]; e = np.r_[g[:, [0, 1]], g[:, [1, 2]]]; lab = cc(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(V),) * 2), directed=False)[1]
    j = np.argmin(np.linalg.norm(C[s] - [-20, -12, 56], axis=1)); arm = np.zeros(len(F), bool); arm[np.flatnonzero(s)] = lab[g[:, 0]] == lab[g[j, 0]]
    rr = np.hypot(*(C[:, :2] - AX).T); k = (c.max(1) < 75) & (C[:, 2] > 49) & (C[:, 2] < 65) & (C[:, 0] < 4) & (C[:, 1] < 1.5) & (rr < 13.5); i = np.flatnonzero(k)[::3]; w = np.ones(len(i)); M = basis(theta(C[i, 0], C[i, 1]), C[i, 2])
    for _ in range(12): co = np.linalg.lstsq(M * w[:, None], rr[i] * w, rcond=None)[0]; e = rr[i] - M @ co; w = 1 / np.maximum(np.abs(e), .15) ** .5 * (e < .8)
    g = A.Grid((-25, -4, -20, 9, 50, 74)); Q = g.pts(); o = g.inside(V, F); near = ((C > [-28, -23, 47]) & (C < [0, 12, 78])).all(1); od = np.zeros_like(o); od[o] = arm[near][cKDTree(C[near]).query(Q[o], workers=-1)[1]]; lab, n = nd.label(od); od = lab == 1 + np.argmax(nd.sum(od, lab, range(1, n + 1)))
    # outline of the visible skin on the unrolled cloth (the volume just under the cloth beside the hand is hers, not his)
    n_ = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n_ /= np.linalg.norm(n_, axis=1)[:, None] + 1e-12; T, Sx = arc(co); q = np.flatnonzero(arm); t = theta(C[q, 0], C[q, 1]); rad = np.c_[np.cos(t), np.sin(t)]; h = np.hypot(*(C[q, :2] - AX).T) - basis(t, C[q, 2]) @ co; ok = ((n_[q, :2] * rad).sum(1) > .3) & (h > np.interp(np.interp(t, T, Sx), [-9, -6], [1.0, .25]))
    fu, fz = np.arange(-30, 4, G), np.arange(48, 76, G); m = np.zeros((len(fu), len(fz)), bool); m[np.clip(((np.interp(t[ok], T, Sx) - fu[0]) / G + .5).astype(int), 0, len(fu) - 1), np.clip(((C[q[ok], 2] - fz[0]) / G + .5).astype(int), 0, len(fz) - 1)] = True
    from scipy.ndimage import binary_closing, binary_fill_holes, label; m = binary_fill_holes(binary_closing(m, iterations=2)); l_, n = label(m); m = l_ == 1 + np.argmax(np.bincount(l_.ravel())[1:]); foot = A.sdf(m)
    D = A.exact(A.sdf(od), Q, V, F, arm & near); tq = theta(Q[..., 0], Q[..., 1]); cut = nd.map_coordinates(foot, [((np.interp(tq, T, Sx) - fu[0]) / G).astype('f4'), ((Q[..., 2] - fz[0]) / G).astype('f4')], order=1, mode='nearest'); D = np.maximum(D, cut + .15)     # nothing beside the visible skin (a lock of her hair stuck to the thumb side)
    np.savez_compressed(N, foot=foot, fu=fu, fz=fz, D=D.astype('f2'), a0=g.ax[0], a1=g.ax[1], a2=g.ax[2], co=co); print('donor hand', arm.sum(), 'faces, cloth fit %.2f mm' % np.abs(e[w > 0]).mean())
class Wrap:
    """E = (x, z) on the back where donor point c0 = (u, z) lands; phi = turn in the plane of the back (deg, + = fingers up); k = size; mirror for a left hand; lift = mm added under the fingers; tall = finger relief x"""
    def __init__(s, E, phi, k, mirror=False, c0=(-6., 57.5), lift=.5, tall=1.4):
        if not N.exists(): make()
        z = np.load(N); s.D = z['D'].astype('f4'); s.ax = [z['a0'], z['a1'], z['a2']]; s.co = z['co']; s.E, s.k, s.c0, s.lift, s.tall = E, k, c0, lift, tall; s.sg = 1 if mirror else -1; s.c, s.s = np.cos(np.radians(phi)), np.sin(np.radians(phi))
        s.T, s.S = arc(s.co); s.foot, s.fu, s.fz = z['foot'], z['fu'], z['fz']
    def field(s, Q, ys, fill=(11., 14.), smooth=1.5, edge=.45, thick=0.):
        """field of the hand on the target grid and zd = donor distance along the arm (finger tips -1.5, wrist about 13.5, forearm above)"""
        du = s.sg * (Q[:, 0, :, 0] - s.E[0]) / s.k; dz = (Q[:, 0, :, 2] - s.E[1]) / s.k; u = s.c0[0] + s.c * du + s.s * dz; z = s.c0[1] - s.s * du + s.c * dz; t = np.interp(u, s.S, s.T); R = basis(t, np.clip(z, 50, 66)) @ s.co
        base = nd.gaussian_filter(ys, smooth / G); h = (Q[..., 1] - base[:, None, :] - s.lift) / (s.k * np.interp(u, [-12, -8], [1, s.tall])[:, None, :]); r = R[:, None, :] + h; x, y = AX[0] + r * np.cos(t)[:, None, :], AX[1] + r * np.sin(t)[:, None, :]; zz = np.broadcast_to(z[:, None, :], x.shape)
        H = nd.map_coordinates(s.D, [((q - a[0]) / G).astype('f4') for q, a in zip((x, y, zz), s.ax)], order=1, mode='nearest').astype('f4'); out = np.zeros(H.shape, bool)
        for q, a in zip((x, y, zz), s.ax): out |= (q < a[0]) | (q > a[-1])
        H = np.where(out, np.maximum(H, 1.), H) * s.k; zd = np.broadcast_to(-u[:, None, :], H.shape).astype('f4')
        thr = np.interp(u, [-9, -6], [.9, .05])[:, None, :]; low = h < thr; sil = nd.map_coordinates(s.foot, [((u - s.fu[0]) / G).astype('f4'), ((z - s.fz[0]) / G).astype('f4')], order=1, mode='nearest') * s.k; sil = nd.gaussian_filter(sil.astype('f4'), 1.5) + .05        # outline of the hand seen from behind
        full = np.flip(np.minimum.accumulate(np.flip(np.where(low, 9., H), 1), 1), 1); full = A.smax(full, np.broadcast_to(sil[:, None, :], full.shape), edge); H = A.smax(H, np.where(zd < fill[1] + 3, np.maximum((thr - h) * s.k, sil[:, None, :]), -9.).astype('f4'), .3); D = A.loft(full, H, zd, *fill) - thick * np.clip((zd - 8) / 5, 0, 1); w = np.clip((zd - 7.5) / 3, 0, 1); w = (w * w * (3 - 2 * w)).astype('f4')        # wrist and thumb base in one soft skin, fingers untouched
        for sig in (6, 5): D = D * (1 - w) + nd.gaussian_filter(D.astype('f4'), sig * s.k) * w
        return D, zd
    def at(s, Q, H, zd, h, w=.1):
        """middle and radius of the arm at donor distance h"""
        m = (H < 0) & (np.abs(zd - h) < w); return tuple(Q[m].mean(0)), float(np.sqrt(m.sum() * G ** 3 / (2 * w * s.k) / np.pi))
if __name__ == '__main__': sys.path[:0] = [str(A.R / 'scripts')]; make()
