"""Her eyes + teeth (owner 2026-11-27: "women eye and mouth teeth don't seem right"). fixed.npz -> fixed2.npz
Eyes, semi-realistic rule: the sculpted opening is white; a ROUND black iris, r = 0.8 x the opening height (same r both
eyes, from the mean), centred in the opening, clipped by the lids; a thin upper lash line; no catchlight. Her head is
tilted, so each eye is drawn in its own plane (normal = mean normal of the opening, long axis by PCA).
Teeth: one clean white band; black or skin specks inside the mouth -> white (never black inside a mouth)."""
import numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.ndimage import gaussian_filter1d
SKIN, BLACK, WHITE = 0, 1, 2
z = np.load('fixed.npz'); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
A0 = trimesh.Trimesh(V, F, process=False).area

def geo():
    m = trimesh.Trimesh(V, F, process=False); return m, m.triangles_center, m.face_normals, m.area_faces

def sdf_cut(s, label, elig):
    global V, F, L
    EPS = 0.003; s = np.where(np.abs(s) < EPS, np.where(s < 0, -EPS, EPS), s)
    ins = s < 0; inF = ins[F]; cand = np.flatnonzero(inF.any(1) & ~inF.all(1)); full = np.flatnonzero(inF.all(1))
    L[full[elig[full]]] = label; newV, key = [], {}
    def cut(i, j):
        k = (min(i, j), max(i, j))
        if k not in key: t = s[i] / (s[i] - s[j]); key[k] = len(V) + len(newV); newV.append(V[i] + t * (V[j] - V[i]))
        return key[k]
    keep = np.ones(len(F), bool); addF, addL = [], []
    for fi in cand:
        tri = F[fi]; iv = ins[tri]; lab_in = label if elig[fi] else L[fi]; keep[fi] = False
        lone = np.flatnonzero(iv) if iv.sum() == 1 else np.flatnonzero(~iv)
        k0 = int(lone[0]); v0, v1, v2 = tri[k0], tri[(k0 + 1) % 3], tri[(k0 + 2) % 3]
        p01, p02 = cut(v0, v1), cut(v0, v2); lone_in = bool(iv[k0])
        for t3, inside in [((v0, p01, p02), lone_in), ((p01, v1, v2), not lone_in), ((p01, v2, p02), not lone_in)]:
            addF.append(t3); addL.append(lab_in if inside else L[fi])
    if newV: V = np.vstack([V, np.array(newV)])
    F = np.vstack([F[keep], np.array(addF, np.int64).reshape(-1, 3)]); L = np.r_[L[keep], np.array(addL, int)]
    return len(cand)

m, c, nr, A = geo(); a, b = m.face_adjacency.T; n = len(F)
G = coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), shape=(n, n)).tocsr()
herface = (c[:, 0] > -2) & (c[:, 0] < 18) & (c[:, 2] > 113) & (c[:, 2] < 132) & (c[:, 1] < -4)

# ---- eyes: opening = white + iris black in each eye box (brows excluded by height), small holes closed
EYES = [('her eye (screen right)', (3.3, 7.4, 122.2, 124.0)), ('her eye (screen left)', (-0.6, 2.2, 120.9, 122.6))]
plans = []
for nm, (x0, x1, z0, z1) in EYES:
    box = herface & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    op = box & np.isin(L, [WHITE, BLACK])
    for _ in range(2): op = op | (((G @ op.astype('f4')) >= 2) & box)
    P = c[op]; w = A[op]; nrm = (nr[op] * w[:, None]).sum(0); nrm /= np.linalg.norm(nrm); mu = np.average(P, 0, w)
    Q = (P - mu) - np.outer((P - mu) @ nrm, nrm); ev, evec = np.linalg.eigh(np.cov(Q.T, aweights=w)); e1 = evec[:, -1]
    if e1[0] < 0: e1 = -e1
    e2 = np.cross(nrm, e1)
    if e2[2] < 0: e2 = -e2
    vid = np.unique(F[op]); u, v = (V[vid] - mu) @ e1, (V[vid] - mu) @ e2
    ub = np.round(u / 0.08).astype(int); us = np.unique(ub)
    top = gaussian_filter1d(np.array([v[ub == k].max() for k in us]), 1.5, mode='nearest')
    bot = gaussian_filter1d(np.array([v[ub == k].min() for k in us]), 1.5, mode='nearest')
    iris = box & (L == BLACK); iu = np.average((c[iris] - mu) @ e1, weights=A[iris])
    plans.append(dict(nm=nm, op=op, mu=mu, nrm=nrm, e1=e1, e2=e2, uc=us * 0.08, top=top, bot=bot, iu=iu, h=(top - bot).max()))
    print('%-22s opening %.2f x %.2f mm, %.2f mm2' % (nm, np.ptp(us) * 0.08, (top - bot).max(), A[op].sum()))
R = 0.8 * np.mean([p['h'] for p in plans])          # rule (barista, 2026-11-22): r = 0.8 x opening height, lids clip it
R = min(R, 0.20 * np.mean([np.ptp(p['uc']) for p in plans]))   # small eyes: iris <= 40% of the width, white both sides
LASH = 0.12
for p in plans:
    m, c, nr, A = geo(); n = len(F)
    near = (np.linalg.norm(c - p['mu'], axis=1) < 3.0) & np.isin(L, [WHITE, BLACK, SKIN]) & ((nr @ p['nrm']) > 0.0)
    q = V - p['mu']; u, v, d = q @ p['e1'], q @ p['e2'], q @ p['nrm']
    tp = np.interp(u, p['uc'], p['top']); bt = np.interp(u, p['uc'], p['bot'])
    inu = (u > p['uc'].min()) & (u < p['uc'].max())
    s_open = np.maximum.reduce([bt - v, v - tp, np.abs(u - (p['uc'].min() + p['uc'].max()) / 2) - np.ptp(p['uc']) / 2])
    s_open[np.abs(d) > 1.2] = 1.0
    # reset the eye area to skin, then cut: opening white, iris + lash black
    reset = near & (np.abs((c - p['mu']) @ p['nrm']) < 1.2)
    cc_u = (c - p['mu']) @ p['e1']; cc_v = (c - p['mu']) @ p['e2']
    reset &= (cc_u > p['uc'].min() - 0.3) & (cc_u < p['uc'].max() + 0.3) & (cc_v > np.interp(cc_u, p['uc'], p['bot']) - 0.3) & (cc_v < np.interp(cc_u, p['uc'], p['top']) + 0.3)
    L[reset] = SKIN
    sdf_cut(s_open, WHITE, reset)
    m, c, nr, A = geo(); n = len(F)
    q = V - p['mu']; u, v, d = q @ p['e1'], q @ p['e2'], q @ p['nrm']
    tp = np.interp(u, p['uc'], p['top']); bt = np.interp(u, p['uc'], p['bot'])
    vc = np.interp(p['iu'], p['uc'], (p['top'] + p['bot']) / 2)
    s_iris = np.maximum(np.hypot(u - p['iu'], v - vc) - R, np.maximum(bt - v, v - tp))
    s_lash = np.maximum.reduce([tp - 0.10 - v, v - (tp + LASH), np.abs(u - (p['uc'].min() + p['uc'].max()) / 2) - np.ptp(p['uc']) / 2 + 0.02])
    s = np.minimum(s_iris, s_lash); s[np.abs(d) > 1.2] = 1.0
    cc_u = (c - p['mu']) @ p['e1']; cc_v = (c - p['mu']) @ p['e2']
    el = (np.abs((c - p['mu']) @ p['nrm']) < 1.2) & np.isin(L, [WHITE, SKIN]) & (cc_u > p['uc'].min() - 0.3) & (cc_u < p['uc'].max() + 0.3) \
         & (cc_v > np.interp(cc_u, p['uc'], p['bot']) - 0.3) & (cc_v < np.interp(cc_u, p['uc'], p['top']) + LASH + 0.3)
    k = sdf_cut(s, BLACK, el)
    print('%-22s iris r %.2f mm at u %+.2f; exact cut through %d faces' % (p['nm'], R, p['iu'], k))

# ---- teeth: the white band; black / skin specks inside it -> white
m, c, nr, A = geo(); a, b = m.face_adjacency.T; n = len(F)
mouth = (c[:, 0] > 1.5) & (c[:, 0] < 7.2) & (c[:, 2] > 116.6) & (c[:, 2] < 118.8) & (c[:, 1] < -6.5)
S = mouth & (L != WHITE); idx = np.flatnonzero(S); kk = S[a] & S[b]
nc, comp = connected_components(coo_matrix((np.ones(kk.sum()), (np.searchsorted(idx, a[kk]), np.searchsorted(idx, b[kk]))), shape=(len(idx),) * 2), directed=False)
ca = np.bincount(comp, weights=A[idx], minlength=nc)
inner = idx[ca[comp] < 0.4]; L[inner] = WHITE
blk = mouth & (L == BLACK); L[blk] = WHITE
print('teeth: %.3f mm2 of specks inside the white band -> white (black left in the mouth: %.3f mm2)' % (A[inner].sum() + A[blk].sum(), A[mouth & (L == BLACK)].sum()))

# teeth edge: smoothed white/skin boundary (0.12 mm), exact cut
m, c, nr, A = geo(); n = len(F)
mouth = (c[:, 0] > 1.5) & (c[:, 0] < 7.2) & (c[:, 2] > 116.4) & (c[:, 2] < 119.0) & (c[:, 1] < -6.5) & np.isin(L, [WHITE, SKIN])
vid = np.unique(F[mouth]); cw = np.zeros(len(V)); ct = np.zeros(len(V))
np.add.at(cw, F[mouth & (L == WHITE)].ravel(), 1); np.add.at(ct, F[mouth].ravel(), 1)
ind = cw[vid] / np.maximum(ct[vid], 1); P = V[vid]; pr = cKDTree(P).query_pairs(0.3, output_type='ndarray')
dd = np.linalg.norm(P[pr[:, 0]] - P[pr[:, 1]], axis=1); w = np.exp(-dd**2 / (2 * 0.12**2)); k_ = len(vid)
W = coo_matrix((np.r_[w, w, np.ones(k_)], (np.r_[pr[:, 0], pr[:, 1], np.arange(k_)], np.r_[pr[:, 1], pr[:, 0], np.arange(k_)])), shape=(k_, k_)).tocsr()
fs = (W @ ind) / np.asarray(W.sum(1)).ravel(); sT = np.ones(len(V)); sT[vid] = 0.5 - fs
L[mouth] = SKIN; print('teeth edge smoothed: exact cut through %d faces' % sdf_cut(sT, WHITE, mouth))

mm = trimesh.Trimesh(V, F, process=False)
_, cnt = np.unique(np.sort(mm.edges, 1), axis=0, return_counts=True)
print('faces %d, area %.4f -> %.4f, edges not shared by 2: %d' % (len(F), A0, mm.area, (cnt != 2).sum()))
assert abs(mm.area - A0) < 1e-6 * A0
np.savez('fixed2.npz', v=V, f=F.astype(np.int32), l=L.astype('u1'))
