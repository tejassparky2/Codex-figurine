"""rest_hand.py : dad's sculpted resting hand (it lies on the boy's shoulder) as a donor for the boy and mom, laid on dad's back.
Donor frame: e1 = finger direction, e2 = thumb side, N = out of the back of the hand; the shoulder's curve (a quadratic fit of the shirt) is taken off and dad's own back put under it."""
import sys, numpy as np, arm_pieces as A
nd = A.nd
from scipy.spatial import cKDTree
sys.path[:0] = [str(A.R), str(A.R / 'scripts')]
from qa_az import render as RD
G = A.G; B = (-60, -30, -20, 20, 60, 92)
def donor():
    f = A.O / 'hand_donor.npz'
    if not f.exists(): d = make(); np.savez(f, ds=d['ds'], pts=d['P'][d['od']], c=d['c'], M=d['M'], k=d['k'])
    z = np.load(f); return dict(ds=z['ds'], pts=z['pts'], c=z['c'], M=z['M'], sup=lambda a, b: X(a, b) @ z['k'])
sp_ = lambda x, w: w * np.logaddexp(0, x / w)
cl = lambda a, b: (7 - sp_(7 - (sp_(a + 2, 1.6) - 2), .5), 3 - sp_(3 - (sp_(b + 10, .5) - 10), .7))
def X(a, b): a, b = cl(a, b); return np.stack([np.ones_like(a), a, b, a * a, a * b, b * b], -1)
def make(yaw=60, el=20, turn=-20):
    V, F, L = A.PARTS['boy']; C = V[F].mean(1); g = A.Grid(B); o = g.inside(V, F); P = g.pts(); od = np.zeros_like(o); od[o] = L[cKDTree(C).query(P[o], workers=-1)[1]] == 0; lab, n = nd.label(od)
    fa = C[(L == 0) & (C[:, 0] < -46) & (C[:, 2] > 70) & (C[:, 2] < 84) & (C[:, 1] > -8) & (C[:, 1] < 10)]; ids = lab[tuple(((fa - [B[0], B[2], B[4]]) / G).astype(int).T)]; od = lab == np.bincount(ids[ids > 0]).argmax()
    # the neck and the boy's own skin hang on behind the thumb: keep only what lies outside the shirt's fitted surface
    dr, s, u = RD.basis(RD.view_dir(yaw, el)); w = np.radians(turn); e1, e2, N = np.cos(w) * s + np.sin(w) * u, -np.sin(w) * s + np.cos(w) * u, -dr; c = np.array([-48., -8, 77]); M = np.stack([e1, e2, N])
    n_ = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n_ /= np.linalg.norm(n_, axis=1, keepdims=True) + 1e-12; q = (C - c) @ M.T; m = np.flatnonzero((L == 4) & (n_ @ N > .1) & (q[:, 0] > -7) & (q[:, 0] < 10) & (np.abs(q[:, 1]) < 13)); m = m[cKDTree(P[od][::20]).query(C[m], workers=-1)[0] < 1.6]; q = q[m]
    k = np.linalg.lstsq(X(q[:, 0], q[:, 1]), q[:, 2], rcond=None)[0]; r = q[:, 2] - X(q[:, 0], q[:, 1]) @ k; print('support pts', len(q), q.min(0).round(1), q.max(0).round(1), 'fit', k.round(3), 'residual', np.percentile(np.abs(r), [50, 90]).round(2))
    return dict(ds=nd.gaussian_filter(A.sdf(od), .8), od=od, P=P, c=c, M=M, k=k)
def slices(D, k=.9):
    q = (D['pts'] - D['c']) @ D['M'].T
    for a in np.arange(-14, 8, 1.):
        m = np.abs(q[:, 0] - a) < .1
        if m.any(): t = q[m]; h = t[:, 2] - k * D['sup'](t[:, 0], t[:, 1]); print('a %5.1f area %5.1f r %.2f b %5.1f..%5.1f h %5.1f..%5.1f' % (a, m.sum() * G ** 3 / .2, np.sqrt(m.sum() * G ** 3 / .2 / np.pi), t[:, 1].min(), t[:, 1].max(), h.min(), h.max()))
def field(D, g, dad, E, side, sc, tilt, amin, flat=.92, lift=.55, lb=.2, k=.9, fill=2.2, bmax=99):
    """signed field of the hand on grid g; E = (x, z) of the donor centre on dad's back; side +1 = fingers to +x (left hand), -1 = right hand; tilt deg = finger tips up"""
    Q = g.pts(); top = dad.shape[1] - 1 - np.argmax(dad[:, ::-1], 1); ys = np.where(dad.any(1), g.ax[1][0] + top * G, np.nan); bad = np.isnan(ys); ys = ys[tuple(nd.distance_transform_edt(bad, return_indices=True)[1])]; ys = nd.gaussian_filter(ys, 12)
    i, j = int((E[0] - g.ax[0][0]) / G), int((E[1] - g.ax[2][0]) / G); sx, sz = np.gradient(ys, G); n = np.array([-sx[i, j], 1, -sz[i, j]]); n /= np.linalg.norm(n); w = np.radians(tilt)
    t1 = np.array([side * np.cos(w), 0, np.sin(w)]); t1 -= n * (t1 @ n); t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1) * side * -1; t2 = t2 if t2[2] > 0 else -t2; O_ = np.array([E[0], ys[i, j], E[1]]); print('dad back normal', n.round(2))
    q = Q - O_.astype('f4'); a, b = q @ t1.astype('f4') / sc, q @ t2.astype('f4') / sc; h = (Q[..., 1] - ys[:, None, :].astype('f4')) * n[1] / sc / flat - (lift + lb * sp_(-b - 3, .8)) / sc / flat
    p = D['c'] + a[..., None] * D['M'][0] + b[..., None] * D['M'][1] + (h + k * D['sup'](a, b))[..., None] * D['M'][2]
    f = nd.map_coordinates(D['ds'], [(p[..., i] - B[2 * i]) / G for i in range(3)], order=1, mode='nearest') * sc * flat; f = np.maximum(f, (amin - a) * sc); f = np.maximum(f, (b - bmax) * sc)
    o = f < 0; low = np.argmax(o, 1); js = ((ys - g.ax[1][0]) / G).astype(int); do = o.any(1) & (low - js < fill / G) & (low > js); jj = np.arange(o.shape[1])[None, :, None]; o |= do[:, None, :] & (jj >= (js - 6)[:, None, :]) & (jj < low[:, None, :])
    lab, m = nd.label(o); o = lab == 1 + np.argmax(nd.sum(o, lab, range(1, m + 1))); F_ = nd.gaussian_filter(A.sdf(o), 1.2); q_ = (D['pts'] - D['c']) @ D['M'].T
    def cut(x):
        t = q_[np.abs(q_[:, 0] - x) < .1]; t = t[t[:, 1] < bmax]; ce = t[:, 1].mean(); hh = (t[:, 2] - k * D['sup'](t[:, 0], t[:, 1])).mean(); w_ = O_ + sc * (x * t1 + ce * t2); w_[1] = ys[int(np.clip((w_[0] - g.ax[0][0]) / G, 0, ys.shape[0] - 1)), int(np.clip((w_[2] - g.ax[2][0]) / G, 0, ys.shape[1] - 1))] + (sc * flat * hh + lift) / n[1]
        return tuple(w_), sc * np.sqrt(flat * len(t) * G ** 3 / .2 / np.pi)
    return F_, cut
if __name__ == '__main__': slices(donor())
