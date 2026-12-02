"""Army officer + doctor couple: leak fixes on Gemini's g_couples finish labels (owner 2026-11-27: "fix all color leaks,
use your method, Gemini method, Codex method, give the best possible").
in neon_in.npz (v, f, l; labels 0 skin 1 black 2 white 3 green 4 yellow 5 red 6 silver) -> out fixed.npz

Methods combined:
- Gemini: small parts drawn by GEOMETRY (fitted plane / boxes), not texture; protected mask in the speck clean-up;
  straight hem cut before the pause.
- Ours: EXACT level-set cuts through the triangles (shared edge points, watertight, surface unchanged) for every
  redrawn edge; smoothed per-vertex label fields for hairlines and garment edges.
- Codex: per-island audit with neighbour vote; an audit sheet after every step.

Owner decisions applied: red dress buttons -> white, silver stethoscope + earrings -> white (2026-11-27).
"""
import numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
SKIN, BLACK, WHITE, GREEN, YELLOW, RED, SILVER = range(7)
NAMES = ['skin', 'black', 'white', 'green', 'yellow', 'red', 'silver']
z = np.load('neon_in.npz'); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
A0 = trimesh.Trimesh(V, F, process=False).area

def geo():
    m = trimesh.Trimesh(V, F, process=False)
    return m, m.triangles_center, m.face_normals, m.area_faces

def comps(mask, a, b):
    idx = np.flatnonzero(mask); k = mask[a] & mask[b]
    ia, ib = np.searchsorted(idx, a[k]), np.searchsorted(idx, b[k])
    nc, comp = connected_components(coo_matrix((np.ones(k.sum()), (ia, ib)), shape=(len(idx),) * 2), directed=False)
    return idx, comp, nc

def sdf_cut(s, label, elig):
    """exact cut along s = 0 (s < 0 inside) through every face that crosses it; eligible faces inside -> label."""
    global V, F, L
    EPS = 0.004; s = np.where(np.abs(s) < EPS, np.where(s < 0, -EPS, EPS), s)
    ins = s < 0; inF = ins[F]; cand = np.flatnonzero(inF.any(1) & ~inF.all(1)); full = np.flatnonzero(inF.all(1))
    L[full[elig[full]]] = label
    newV, key = [], {}
    def cut(i, j):
        k = (min(i, j), max(i, j))
        if k not in key:
            t = s[i] / (s[i] - s[j]); key[k] = len(V) + len(newV); newV.append(V[i] + t * (V[j] - V[i]))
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

def smooth_field(vids, ind, sigma):
    """gaussian-smoothed indicator over the vertices vids (Euclidean, radius 2.5 sigma)."""
    P = V[vids]; pr = cKDTree(P).query_pairs(2.5 * sigma, output_type='ndarray')
    d = np.linalg.norm(P[pr[:, 0]] - P[pr[:, 1]], axis=1); w = np.exp(-d**2 / (2 * sigma**2)); n = len(vids)
    W = coo_matrix((np.r_[w, w, np.ones(n)], (np.r_[pr[:, 0], pr[:, 1], np.arange(n)], np.r_[pr[:, 1], pr[:, 0], np.arange(n)])), shape=(n, n)).tocsr()
    return (W @ ind) / np.asarray(W.sum(1)).ravel()

def smooth_pair(region, A_, B_, sigma, protect=None, name=''):
    """re-cut the A_/B_ boundary inside region (face mask) along the 0.5 level of a smoothed A_ indicator."""
    elig = region & np.isin(L, [A_, B_])
    if protect is not None: elig &= ~protect
    if not elig.any(): print(name, 'nothing to do'); return
    vids = np.unique(F[elig]); ind = np.zeros(len(V)); np.add.at(ind, F[L == A_].ravel(), 1); ind = (ind > 0).astype(float)
    # vertex is A_ if any A_ face touches it, B_ if only B_ faces: a symmetric start comes from face-majority
    cntA = np.zeros(len(V)); cntT = np.zeros(len(V)); np.add.at(cntA, F[elig & (L == A_)].ravel(), 1); np.add.at(cntT, F[elig].ravel(), 1)
    ind = np.where(cntT > 0, cntA / np.maximum(cntT, 1), ind)
    fs = smooth_field(vids, ind[vids], sigma)
    s = np.ones(len(V)) * 0.5; s[vids] = 0.5 - fs
    L[elig] = B_
    k = sdf_cut(s, A_, np.r_[elig, np.zeros(0, bool)])
    print('%-28s %s/%s boundary re-cut through %d faces (sigma %.2f mm)' % (name, NAMES[A_], NAMES[B_], k, sigma))

def plane_frame(P, N):
    mu = P.mean(0); nrm = N.mean(0); nrm /= np.linalg.norm(nrm)
    e1 = np.array([1., 0, 0]) - nrm[0] * nrm; e1 /= np.linalg.norm(e1); e2 = np.cross(nrm, e1)
    return mu, nrm, e1, e2

def star_sdf(u, v, R, r_in=0.45, rot=np.pi / 2):
    """signed distance to a 5-point star (outer radius R) in the (u, v) plane; < 0 inside."""
    ang = rot + np.arange(10) * np.pi / 5; rad = np.where(np.arange(10) % 2 == 0, R, R * r_in)
    poly = np.c_[rad * np.cos(ang), rad * np.sin(ang)]; pts = np.c_[u, v]
    d = np.full(len(pts), 1e9); inside = np.zeros(len(pts), bool)
    for i in range(10):
        p, q = poly[i], poly[(i + 1) % 10]; e = q - p; w = pts - p
        t = np.clip((w @ e) / (e @ e), 0, 1); d = np.minimum(d, np.linalg.norm(w - np.outer(t, e), axis=1))
        cond = ((p[1] > pts[:, 1]) != (q[1] > pts[:, 1])) & (pts[:, 0] < (q[0] - p[0]) * (pts[:, 1] - p[1]) / (q[1] - p[1] + 1e-12) + p[0])
        inside ^= cond
    return np.where(inside, -d, d)

def rect_sdf(u, v, hu, hv, r=0.0):
    q = np.c_[np.abs(u) - hu + r, np.abs(v) - hv + r]
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(np.maximum(q[:, 0], q[:, 1]), 0) - r

# ------------------------------------------------------------------------------------------------------------------
m, c, nr, A = geo(); a, b = m.face_adjacency.T
# 0) owner: red buttons + silver -> white
for k in (RED, SILVER):
    print('%s -> white: %.1f mm2' % (NAMES[k], A[L == k].sum())); L[L == k] = WHITE

# 1) shoulder stars: the sculpted emblems on each shoulder board (3 stars + the board button), found by RELIEF
#    (Gemini: geometry, not texture) and cut exactly along their edge; every yellow / skin speck on the board -> green.
from scipy.sparse import diags
stars = []
for nm, q0 in [('his right shoulder board', np.array([-23.7, -4.0, 123.4])), ('his left shoulder board', np.array([1.0, 6.0, 123.3]))]:
    m, c, nr, A = geo(); a, b = m.face_adjacency.T
    reg = (np.linalg.norm(c - q0, axis=1) < 9.0) & (c[:, 2] > 117)
    fid = np.flatnonzero(reg); vid = np.unique(F[fid]); loc = -np.ones(len(V), int); loc[vid] = np.arange(len(vid))
    Fl = loc[F[fid]]; nv = len(vid); e = np.r_[Fl[:, [0, 1]], Fl[:, [1, 2]], Fl[:, [2, 0]]]
    W = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nv, nv)).tocsr(); W.data[:] = 1
    Wn = diags(1 / np.asarray(W.sum(1)).ravel()) @ W; S_ = V[vid].copy()
    for _ in range(150): S_ = 0.5 * S_ + 0.5 * (Wn @ S_)
    vn = trimesh.Trimesh(V[vid], Fl, process=False).vertex_normals; hp = ((V[vid] - S_) * vn).sum(1)
    hf = hp[Fl].mean(1); raised = np.zeros(len(F), bool); raised[fid[hf > 0.13]] = True
    idx, comp, nc = comps(raised, a, b); ca = np.bincount(comp, weights=A[idx], minlength=nc)
    emb = np.zeros(len(F), bool)
    for k in range(nc):
        t = idx[comp == k]
        if not (1.0 < ca[k] < 25): continue
        P = c[t]; ev = np.linalg.eigvalsh(np.cov((P - P.mean(0)).T)); el = np.sqrt(ev[-1] / max(ev[-2], 1e-9))
        if np.linalg.norm(P.mean(0) - q0) < 6.0 and el < 3.5: emb[t] = True
    idx2, comp2, nc2 = comps(emb, a, b); print('%-26s %d emblems, %.1f mm2' % (nm, nc2, A[emb].sum()))
    board = reg & (np.linalg.norm(c - q0, axis=1) < 7.5) & np.isin(L, [YELLOW, SKIN]) & (c[:, 2] > 119)
    L[board] = GREEN
    bidx, bcomp, bnc = comps(L == BLACK, a, b); bca = np.bincount(bcomp, weights=A[bidx], minlength=bnc)
    speck = np.zeros(len(F), bool); speck[bidx[bca[bcomp] < 2.0]] = True          # her hair (big) is kept
    sp = reg & (np.linalg.norm(c - q0, axis=1) < 7.5) & speck & (c[:, 2] > 119); L[sp] = GREEN
    print('   black specks on the board -> green: %.2f mm2' % A[sp].sum())
    near = emb.copy()
    G_ = coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), shape=(len(F),) * 2).tocsr()
    for _ in range(4): near = near | ((G_ @ near.astype('f4')) > 0)
    sv = np.ones(len(V)); hvv = np.zeros(len(V)); hvv[vid] = hp
    nvid = np.unique(F[near]); sv[nvid] = 0.13 - smooth_field(nvid, hvv[nvid], 0.10)
    sdf_cut(sv, YELLOW, near & (L == GREEN))
    stars.append((q0, None, None, None, 7.0))
# 2) name tag: clean black plate with an even white border (exact rectangles on its fitted plane)
m, c, nr, A = geo(); a, b = m.face_adjacency.T
tagbox = (c[:, 0] > -20) & (c[:, 0] < -9.5) & (c[:, 2] > 107) & (c[:, 2] < 113) & (c[:, 1] < -10)
wt = tagbox & (L == WHITE); bt = tagbox & (L == BLACK)
mu, nrm, e1, e2 = plane_frame(c[wt | bt], nr[wt | bt]); nrm = -np.array([0, 1., 0]) if nrm[1] > 0 else nrm
e1 = np.array([1., 0, 0]) - nrm[0] * nrm; e1 /= np.linalg.norm(e1); e2 = np.cross(nrm, e1)
uo, vo = (c[wt | bt] - mu) @ e1, (c[wt | bt] - mu) @ e2; ub, vb = (c[bt] - mu) @ e1, (c[bt] - mu) @ e2
cu, cv = (np.percentile(uo, 1) + np.percentile(uo, 99)) / 2, (np.percentile(vo, 1) + np.percentile(vo, 99)) / 2
hu_o, hv_o = (np.percentile(uo, 99) - np.percentile(uo, 1)) / 2, (np.percentile(vo, 99) - np.percentile(vo, 1)) / 2
border = 0.55
mu = mu + cu * e1 + cv * e2
print('name tag %.1f x %.1f mm, border %.2f mm' % (2 * hu_o, 2 * hv_o, border))
plate = tagbox & np.isin(L, [WHITE, BLACK, GREEN]) & (np.abs((c - mu) @ nrm) < 1.2)
L[plate & (np.abs((c - mu) @ e1) < hu_o + 0.8) & (np.abs((c - mu) @ e2) < hv_o + 0.8)] = GREEN
dV = (V - mu) @ nrm; s = rect_sdf((V - mu) @ e1, (V - mu) @ e2, hu_o, hv_o, 0.35); s[np.abs(dV) > 1.2] = 1.0
m, c, nr, A = geo(); el = (np.abs((c - mu) @ nrm) < 1.2) & (L == GREEN) & (np.linalg.norm(c - mu, axis=1) < hu_o + 2)
sdf_cut(s, WHITE, el)
s = rect_sdf((V - mu) @ e1, (V - mu) @ e2, hu_o - border, hv_o - border, 0.2); s[np.abs((V - mu) @ nrm) > 1.2] = 1.0
m, c, nr, A = geo(); el = (np.abs((c - mu) @ nrm) < 1.2) & (L == WHITE) & (np.linalg.norm(c - mu, axis=1) < hu_o + 2)
sdf_cut(s, BLACK, el)

# 3) hairlines (his and hers): smooth black/skin edge; brows, lashes and eyes (small black parts) protected
m, c, nr, A = geo(); a, b = m.face_adjacency.T
idx, comp, nc = comps(L == BLACK, a, b); ca = np.bincount(comp, weights=A[idx], minlength=nc)
hair = np.zeros(len(F), bool); hair[idx[ca[comp] > 200]] = True
small_black = (L == BLACK) & ~hair
prot = small_black | (L == WHITE)
G = coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), shape=(len(F),) * 2).tocsr()
for _ in range(6): prot = prot | ((G @ prot.astype('f4')) > 0)       # ~0.5 mm guard round brows, eyes, lashes
near_hair = hair.copy()
for _ in range(8): near_hair = near_hair | ((G @ near_hair.astype('f4')) > 0)
heads = (c[:, 2] > 112)
smooth_pair(heads & near_hair & (hair | (L == SKIN)), BLACK, SKIN, 0.40, protect=prot, name='hairlines')

# 4) her V-neckline and coat lapel: yellow/skin edge smoothed; white coat edge against skin smoothed
m, c, nr, A = geo()
neck = (c[:, 0] > 2) & (c[:, 0] < 17) & (c[:, 2] > 99) & (c[:, 2] < 114) & (c[:, 1] < -3)
smooth_pair(neck, YELLOW, SKIN, 0.30, name='her V-neckline')
m, c, nr, A = geo()
neck = (c[:, 0] > 2) & (c[:, 0] < 17) & (c[:, 2] > 99) & (c[:, 2] < 114) & (c[:, 1] < -3)
smooth_pair(neck, WHITE, SKIN, 0.30, name='coat lapel vs skin')

# 5) his collar against his neck
m, c, nr, A = geo()
collar = (c[:, 0] > -24) & (c[:, 0] < 3) & (c[:, 2] > 113) & (c[:, 2] < 131) & ~((c[:, 0] > -2) & (c[:, 1] < -3))
smooth_pair(collar, WHITE, SKIN, 0.30, name='his collar vs neck')

# 5b) his tie: skin wedge under the left collar point -> white shirt; tie edge against collar and lapel smoothed
m, c, nr, A = geo()
wedge = (L == SKIN) & (c[:, 0] > -11) & (c[:, 0] < -6.5) & (c[:, 2] > 114) & (c[:, 2] < 120.5) & (c[:, 1] < -6)
L[wedge] = WHITE; print('skin wedge left of the tie -> white: %.2f mm2' % A[wedge].sum())
tie = (c[:, 0] > -12) & (c[:, 0] < -2) & (c[:, 2] > 98) & (c[:, 2] < 121.5) & (c[:, 1] < -6)
smooth_pair(tie, BLACK, WHITE, 0.25, name='tie vs collar')
m, c, nr, A = geo()
tie = (c[:, 0] > -12) & (c[:, 0] < -2) & (c[:, 2] > 98) & (c[:, 2] < 121.5) & (c[:, 1] < -6)
smooth_pair(tie, BLACK, GREEN, 0.25, name='tie vs lapel')

# 6) bracelet: bead edge against the wrist smoothed, drips cleared by the island pass below
m, c, nr, A = geo()
brace = (c[:, 0] > 16) & (c[:, 0] < 26) & (c[:, 2] > 73.5) & (c[:, 2] < 79.5) & (c[:, 1] < -10)
# (smoothing merged the beads into the wrist: keep Gemini's beads, only the drips go in the speck pass)

# 7) her leggings hem: one straight cut at z 7.20 (Gemini), skin below on the ankles, yellow above
m, c, nr, A = geo()
legs = (c[:, 0] > 0) & (c[:, 2] > 5.0) & (c[:, 2] < 9.6) & np.isin(L, [SKIN, YELLOW])
L[legs] = YELLOW; s = V[:, 2] - 7.20
print('leggings hem straight cut through %d faces' % sdf_cut(s, SKIN, legs))

# 8) speck clean-up with a protected mask (Codex audit + Gemini protection): islands < 0.35 mm2 join their neighbours
m, c, nr, A = geo(); a, b = m.face_adjacency.T
protect = np.zeros(len(F), bool)
for q, nrm, e1, e2, R in stars: protect |= np.linalg.norm(c - q, axis=1) < R + 0.3
protect |= (np.linalg.norm(c - mu, axis=1) < hu_o + 1.0) & (c[:, 1] < -10)                  # name tag
protect |= (c[:, 2] > 128) & (c[:, 0] < -2) & (c[:, 1] < -6)                            # his face: eyes, lashes, brows
protect |= (c[:, 0] > -2) & (c[:, 0] < 18) & (c[:, 2] > 116) & (c[:, 2] < 132) & (c[:, 1] < -4)   # her face (lower than his!)
total = 0
for it in range(3):
    flips = 0
    for k in range(7):
        S = L == k
        if not S.any(): continue
        idx, comp, nc = comps(S, a, b); ca = np.bincount(comp, weights=A[idx], minlength=nc)
        small = idx[(ca[comp] < 0.35)]; small = small[~protect[small]]
        if not len(small): continue
        sm = np.zeros(len(F), bool); sm[small] = True
        e = (sm[a] & ~sm[b]); f2 = np.r_[a[e], b[sm[b] & ~sm[a]]]; nb = np.r_[L[b[e]], L[a[sm[b] & ~sm[a]]]]
        vote = np.zeros((len(F), 7)); np.add.at(vote, (f2, nb), 1)
        cid = np.full(len(F), -1); cid[idx] = comp
        for cc in np.unique(cid[small]):
            t = small[cid[small] == cc]; vv = vote[t].sum(0)
            if vv.sum() > 0: L[t] = int(vv.argmax()); flips += len(t)
    total += flips
    if not flips: break
print('specks merged: %d faces' % total)

# 9) where the two figures touch (his collar / jacket edge against her hair, neck and coat): every stray patch < 6 mm2
#    joins its neighbours. Real details stay: faces, buttons (yellow on green, white on yellow), stethoscope, earrings, tag.
m, c, nr, A = geo(); a, b = m.face_adjacency.T
join = (c[:, 0] > -8) & (c[:, 0] < 14) & (c[:, 2] > 80) & (c[:, 2] < 128)
keep = protect.copy()
keep |= (c[:, 0] > -2) & (c[:, 0] < 18) & (c[:, 2] > 111) & (c[:, 2] < 132) & (c[:, 1] < -4)      # her face + earrings
keep |= (L == YELLOW)                                                                                # his buttons, her dress
idxw, compw, ncw = comps(L == WHITE, a, b)
e = (L[a] == WHITE) & (L[b] == YELLOW); e2 = (L[b] == WHITE) & (L[a] == YELLOW)
onyel = np.zeros(len(F), bool); onyel[a[e]] = True; onyel[b[e2]] = True
cid = np.full(len(F), -1); cid[idxw] = compw; caw = np.bincount(compw, weights=A[idxw], minlength=ncw)
for cc in np.unique(cid[onyel]):
    if caw[cc] < 3.0: keep[idxw[compw == cc]] = True                                                  # her white buttons
steth = (c[:, 0] > 0) & (c[:, 0] < 17) & (c[:, 2] > 87) & (c[:, 2] < 101) & (c[:, 1] < -6)          # chest piece + ear tips
keep |= steth
moved = 0
for it in range(3):
    flips = 0
    for k in range(7):
        S = (L == k) & join
        if not S.any(): continue
        idx, comp, nc = comps(S, a, b); ca = np.bincount(comp, weights=A[idx], minlength=nc)
        small = idx[ca[comp] < 6.0]; small = small[~keep[small]]
        if not len(small): continue
        sm = np.zeros(len(F), bool); sm[small] = True
        ea = sm[a] & ~sm[b]; eb = sm[b] & ~sm[a]
        f2 = np.r_[a[ea], b[eb]]; nb = np.r_[L[b[ea]], L[a[eb]]]
        vote = np.zeros((len(F), 7)); np.add.at(vote, (f2, nb), 1)
        cidk = np.full(len(F), -1); cidk[idx] = comp
        for cc in np.unique(cidk[small]):
            t = small[cidk[small] == cc]; vv = vote[t].sum(0)
            if vv.sum() > 0 and vv.argmax() != k: L[t] = int(vv.argmax()); flips += len(t)
    moved += flips
    if not flips: break
print('join clean-up: %d faces re-coloured' % moved)

mm = trimesh.Trimesh(V, F, process=False)
_, cnt = np.unique(np.sort(mm.edges, 1), axis=0, return_counts=True)
print('faces %d, area %.4f -> %.4f mm2, edges not shared by 2 faces: %d' % (len(F), A0, mm.area, (cnt != 2).sum()))
assert abs(mm.area - A0) < 1e-6 * A0
np.savez('fixed.npz', v=V, f=F.astype(np.int32), l=L.astype('u1'))
print('label areas:', {NAMES[k]: round(float(mm.area_faces[L == k].sum()), 1) for k in range(7)})
