"""t3_eyes_nose.py IN.npz OUT.npz : dog's eyes and nose traced from the approved picture (art_eyes.png, art_nose.png) and cut smoothly into the paint (2026-12-23, owner "Please match to art trace and color correctly").
Eyes: everything inside the eye opening (inner edge of the sculpted lid ridge + lower edge of the ball) black, lids and lid ridge cream, light dot white.  Nose: below z 88.6 the black ends on the traced curve, above it the
present edge stays, only smoothed.  Paint only: clay unchanged, triangles cut along the curves, 'parent' kept.  Front view = x, z; y = depth."""
import sys, numpy as np
sys.path[:0] = ['.', 'scripts']
from matplotlib.path import Path as MP
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from pipeline.conforming_cut import split
import decal_refine as D
from qa_az import render as RD
BLACK, WHITE, CREAM = 1, 2, 6
EYE = {'A': dict(ball=lambda c: (c[:, 0] > 37.45) & (c[:, 2] < 100.05), box=(33.2, 39.0, 96.3, 101.2, -40.5, -33.0), dot=(37.10, 99.15), poly=[(33.91,98.03),(33.97,98.74),(34.05,99.2),(34.2,99.68),(34.47,100.03),(34.94,100.26),(35.6,100.44),(36.3,100.45),(37.0,100.3),(37.53,100.1),(37.94,99.95),
             (38.07,99.6),(38.18,99.1),(38.27,98.6),(38.18,98.2),(38.03,97.8),(37.7,97.44),(37.1,97.1),(36.5,96.92),(35.9,96.89),(35.5,97.0),(35.02,97.22),(34.62,97.42),(34.25,97.68)]),
       'B': dict(box=(47.6, 54.4, 92.2, 97.4, -45.5, -39.5), dot=(51.35, 95.30), poly=[(48.2,94.1),(48.5,94.47),(48.83,94.87),(49.23,95.47),(49.63,95.93),(50.03,96.23),(50.43,96.39),(51.1,96.41),(51.63,96.23),(52.17,95.9),(52.63,95.5),(53.03,95.07),
             (53.27,94.6),(53.37,94.0),(53.37,93.5),(53.1,93.23),(52.57,92.99),(52.03,92.87),(51.37,92.9),(50.7,93.09),(50.1,93.35),(49.5,93.65),(49.13,93.95),(48.93,94.13),(48.6,94.18)])}
DOT_R = .45
NOSE = np.array([(32.8,88.6),(32.88,88.1),(33.0,87.5),(33.28,86.85),(33.85,86.1),(34.7,85.4),(35.44,84.98),(36.4,85.0),(37.2,85.13),(38.0,85.33),(38.7,85.62),(39.5,85.95),(40.2,86.4),(40.75,86.95),(41.1,87.6),(41.25,88.5)])
ZN = 88.6


def chaikin(p, n=3, closed=True):
    p = np.asarray(p, float)
    for _ in range(n):
        q = np.roll(p, -1, 0) if closed else p[1:]; a = p if closed else p[:-1]; m = np.stack([.75 * a + .25 * q, .25 * a + .75 * q], 1).reshape(-1, 2); p = m if closed else np.r_[p[:1], m, p[-1:]]
    return p


def sdist(p, x):
    """signed distance to a closed polygon, + inside"""
    q = np.roll(p, -1, 0); best = np.full(len(x), 1e9)
    for a, b in zip(p, q): d = b - a; t = np.clip(((x - a) @ d) / (d @ d + 1e-15), 0, 1); best = np.minimum(best, np.hypot(*(x - a - t[:, None] * d).T))
    return np.where(MP(p).contains_points(x), best, -best)


def seen(V, F, k):
    """which faces k are the first thing the front view meets"""
    c = V[F[k]].mean(1); o = c.copy(); o[:, 1] = -200; i, t = RD.EmbreeIds(V, F).cast(o, np.broadcast_to(np.array([0, 1., 0]), o.shape).copy()); return (np.asarray(i) == k) | (np.abs(np.asarray(t) - 200 - c[:, 1]) < .03)


def adj(F, n):
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); k = e[:, 0].astype('i8') * n + e[:, 1]; o = np.argsort(k, kind='stable'); f = np.tile(np.arange(len(F)), 3)[o]; k = k[o]; m = np.flatnonzero(k[1:] == k[:-1]); return f[m], f[m + 1]


def inbox(c, b): return (c[:, 0] > b[0]) & (c[:, 0] < b[1]) & (c[:, 2] > b[2]) & (c[:, 2] < b[3]) & (c[:, 1] > b[4]) & (c[:, 1] < b[5])


def area(V, F): return np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2


def smooth(V, F, L, par, row, B, sg, passes=2):
    """the black | cream edge inside box B once more, smooth in space (gauss sg mm), cut at the half way line"""
    for _ in range(passes):
        c = V[F].mean(1); A = area(V, F); two = np.isin(L, (BLACK, CREAM)); k = np.flatnonzero(inbox(c, (B[0]-1, B[1]+1, B[2]-1, B[3]+1, B[4]-1, B[5]+2)) & two); i, j = adj(F, len(V)); g = (L[i] != L[j]) & inbox(c[i], B) & two[i] & two[j]
        vi = np.unique(F[k]); vi = vi[inbox(V[vi], (B[0]-.3, B[1]+.3, B[2]-.3, B[3]+.3, B[4], B[5]))]; vi = vi[cKDTree(c[i[g]]).query(V[vi], distance_upper_bound=.55)[0] < .55]; dd, nn = cKDTree(c[k]).query(V[vi], 400, distance_upper_bound=3 * sg, workers=-1); m = nn < len(k); q = np.minimum(nn, len(k) - 1)
        w = np.where(m, np.exp(-.5 * (np.where(m, dd, 0) / sg) ** 2) * A[k][q], 0); s = np.full(len(V), np.nan); s[vi] = (w * (L[k][q] == BLACK)).sum(1) / (w.sum(1) + 1e-15) - .5
        n0 = len(V); V, F, (L, par, row), _ = split(V, F, s, [L, par, row]); S = np.r_[np.nan_to_num(s), np.zeros(len(V) - n0)]; fin = np.r_[np.isfinite(s), np.ones(len(V) - n0, bool)][F].all(1); val = S[F].sum(1)
        k = fin & (val != 0) & np.isin(L, (BLACK, CREAM)) & inbox(V[F].mean(1), B); L[k] = np.where(val[k] > 0, BLACK, CREAM)
    return V, F, L, par, row


z = dict(np.load(sys.argv[1])); V, F, L, par = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(np.int64), z['parent']; L00 = L.copy(); V00 = V.copy(); nF0 = len(F); row = np.arange(nF0)
for n, e in EYE.items():
    p = chaikin(e['poly'], 2); b = e['box']
    s = np.full(len(V), np.nan); q = np.flatnonzero(inbox(V, b)); s[q] = sdist(p, V[q][:, [0, 2]]); V, F, (L, par, row), nc = split(V, F, s, [L, par, row])
    k = np.flatnonzero(inbox(V[F].mean(1), b)); vis = seen(V, F, k); c = V[F[k]].mean(1); d = sdist(p, c[:, [0, 2]]); new = np.where(vis & (d > 0), BLACK, 0)
    ix = np.full(len(F), -1); ix[k] = np.arange(len(k)); i, j = adj(F, len(V)); m = (ix[i] >= 0) & (ix[j] >= 0); i, j = ix[i[m]], ix[j[m]]; near = d > -1.2; ok = ~vis & near      # hidden walls behind the lid edge, reached from the opening
    cc = connected_components(coo_matrix((np.ones((ok[i] & ok[j]).sum()), (i[ok[i] & ok[j]], j[ok[i] & ok[j]])), (len(k), len(k))), False)[1]; t = np.zeros(cc.max() + 1, bool)
    for a_, b_ in ((i, j), (j, i)): g = ok[a_] & (new[b_] == BLACK); t[cc[a_[g]]] = True
    new[ok & t[cc]] = BLACK
    if 'ball' in e:      # beside the nose bridge the fold itself is the edge: only faces on the eyeball sphere are black
        m0 = p.mean(0); g = np.flatnonzero(vis & (np.hypot(c[:, 0] - m0[0] - .3, c[:, 2] - m0[1] + .1) < 1.)); X = c[g]; sol = np.linalg.lstsq(np.c_[2 * X, np.ones(len(X))], (X ** 2).sum(1), rcond=None)[0]; r = np.sqrt(sol[3] + sol[:3] @ sol[:3]); off = np.linalg.norm(c - sol[:3], axis=1) - r
        print('ball', n, sol[:3].round(2), 'r', r.round(2)); side = e['ball'](c); nr = np.cross(V[F[k]][:, 1] - V[F[k]][:, 0], V[F[k]][:, 2] - V[F[k]][:, 0]); nr /= np.linalg.norm(nr, axis=1)[:, None] + 1e-15; u = (c - sol[:3]) / np.linalg.norm(c - sol[:3], axis=1)[:, None]
        on = (np.abs(off) < .12) & ((nr * u).sum(1) > .6); new[side & ~on] = 0; new[side & on & near] = BLACK
    ch = np.isin(L[k], (BLACK, CREAM, WHITE)); old = L[k].copy(); L[k] = np.where(ch, np.where(new == BLACK, BLACK, np.where(near | (old != BLACK), CREAM, old)), old)
    if 'ball' in e: V, F, L, par, row = smooth(V, F, L, par, row, (37.2, 39.0, 96.6, 100.9, b[4], b[5]), .13)      # along the nose bridge
    # light dot
    s = np.full(len(V), np.nan); q = np.flatnonzero(inbox(V, b) & (np.hypot(V[:, 0] - e['dot'][0], V[:, 2] - e['dot'][1]) < 1.)); s[q] = DOT_R - np.hypot(V[q, 0] - e['dot'][0], V[q, 2] - e['dot'][1]); V, F, (L, par, row), _ = split(V, F, s, [L, par, row])
    c = V[F].mean(1); k = np.flatnonzero(inbox(c, b) & (np.hypot(c[:, 0] - e['dot'][0], c[:, 2] - e['dot'][1]) < DOT_R)); k = k[seen(V, F, k)]; assert (L[k] == BLACK).all(), 'dot leaves the ball'; L[k] = WHITE
    A = area(V, F); k = inbox(V[F].mean(1), b); print('eye', n, 'cut', nc, 'black', A[k & (L == BLACK)].sum().round(2), 'dot', A[k & (L == WHITE)].sum().round(2), 'mm2')
# nose
B = (31.5, 42.2, 83.8, 93.5, -60., -47.)
for _ in range(2):      # finer triangles round the present edge above the traced part
    c = V[F].mean(1); T = V[F]; e = np.linalg.norm(T - np.roll(T, 1, 1), axis=2).max(1); i, j = adj(F, len(V)); g = (L[i] != L[j]) & inbox(c[i], B); tr = cKDTree(c[i[g]]); k = inbox(c, B) & (e > .2); k[k] = tr.query(c[k], distance_upper_bound=.7)[0] < .7
    V, F, L, idx = D.refine(V, F, L, np.arange(len(F)), k); par, row = par[idx], row[idx]
c = V[F].mean(1); k = inbox(c, (B[0]-1, B[1]+1, B[2]-1, B[3]+1, B[4], B[5]+2)); vi = np.unique(F[k]); ix = np.full(len(V), -1); ix[vi] = np.arange(len(vi)); f = ix[F[k]]; A = area(V, F)[k]; w = np.zeros(len(vi)); h = np.zeros(len(vi))
for u in range(3): np.add.at(w, f[:, u], A); np.add.at(h, f[:, u], A * (L[k] == BLACK))
phi = h / (w + 1e-12); e = np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]; ln = np.linalg.norm(V[vi][e[:, 0]] - V[vi][e[:, 1]], axis=1); M = coo_matrix((1 / (ln + .03), (e[:, 0], e[:, 1])), (len(vi),) * 2).tocsr(); M = M + M.T; M = diags(1 / np.asarray(M.sum(1)).ravel()) @ M
for _ in range(25): phi = .5 * phi + .5 * (M @ phi)
q = V[vi]; poly = np.r_[chaikin(NOSE, 3, False), [(41.6, 97.), (32.3, 97.)]]; sb = sdist(poly, q[:, [0, 2]]); sa = (phi - .5) * 1.0; t = np.clip((q[:, 2] - (ZN - .25)) / .5, 0, 1); ok = inbox(q, B); s = np.full(len(V), np.nan)
s[vi[ok]] = (t * sa + (1 - t) * sb)[ok]; V0n = len(V); V, F, (L, par, row, mk), nc = split(V, F, s, [L, par, row, np.zeros(len(F))]); S = np.full(len(V), 0.); S[:V0n] = np.nan_to_num(s); S[V0n:] = 0; ins = np.r_[np.isfinite(s), np.ones(len(V) - V0n, bool)][F].all(1)
val = S[F].sum(1); k = ins & np.isin(L, (BLACK, CREAM)) & (np.abs(val) > 0); c = V[F].mean(1); reach = cKDTree(c[(L == BLACK) & inbox(c, B)]).query(c, distance_upper_bound=1.6)[0] < 1.6; k &= reach; L[k] = np.where(val[k] > 0, BLACK, CREAM)
V, F, L, par, row = smooth(V, F, L, par, row, B, .2)      # no teeth, no notch where traced and present edge meet
A = area(V, F); k = inbox(V[F].mean(1), B); print('nose cut', nc, 'black', A[k & (L == BLACK)].sum().round(1), 'mm2')
i, j = adj(F, len(V)); g = L[i] == L[j]; cc = connected_components(coo_matrix((np.ones(g.sum()), (i[g], j[g])), (len(F),) * 2), False)[1]; ca = np.bincount(cc, A); bx = inbox(V[F].mean(1), B) | inbox(V[F].mean(1), EYE['A']['box']) | inbox(V[F].mean(1), EYE['B']['box'])
sm = bx & (ca[cc] < .25) & np.isin(L, (BLACK, CREAM)); print('tiny patches cleaned', len(np.unique(cc[sm])), A[sm].sum().round(3), 'mm2'); L[sm] = np.where(L[sm] == BLACK, CREAM, BLACK)
e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, ct = np.unique(e[:, 0].astype('i8') * len(V) + e[:, 1], return_counts=True); assert np.array_equal(V[:len(V00)], V00); ch = L != L00[row]
print('faces', nF0, '->', len(F), '| open edges', (ct == 1).sum(), '>2', (ct > 2).sum(), '| repainted', A[ch].sum().round(1), 'mm2, outside the three features', A[ch & ~bx].sum().round(3)); np.savez(sys.argv[2], v=V, f=F, l=L.astype(np.int32), parent=par)
