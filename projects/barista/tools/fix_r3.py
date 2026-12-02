"""Owner 2026-11-21 (Snapmaker Orca screenshot): "eyes should be black not brown, leaks in coffee, hair, moustache,
eyebrows edges not smooth and not painted". Per-triangle labels cannot give smooth edges on this mesh (sliver
triangles), so the hair line and the latte heart are EXACT level-set cuts through the triangles (shared edge points,
watertight, surface unchanged):
- head (z > 117, away from eyes / mouth): hair, brows, moustache = where the texture is grey (chroma < 25, hair ~1 vs
  skin ~53), smoothed by a 0.45 mm gaussian over the vertices, cut at the 0.5 level;
- eyes: brown irises -> black;
- coffee: brown crema + a white heart (the art's latte art) cut exactly, point toward the viewer.
in: tools/mesh.npz (+ vertex colours from mesh_tripo_fixed.npz), tools/lab_u1.npy (0 white, 1 brown, 2 skin, 3 black)
out: tools/r3.npz (v, f, l)"""
import numpy as np, trimesh
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
WHITE, BROWN, SKIN, BLACK = 0, 1, 2, 3
d = np.load('tools/mesh.npz'); V, F = d['v'].astype(float), d['f'].astype(np.int64); L = np.load('tools/lab_u1.npy').astype(int)
vc = np.load('mesh_tripo_fixed.npz')['c'].astype(float) / 255
def lab(x):
    x = np.where(x > 0.04045, ((x + 0.055) / 1.055)**2.4, x / 12.92); M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    X = x @ M.T / np.array([0.9505, 1, 1.089]); g = np.where(X > 0.008856, np.cbrt(X), 7.787 * X + 16 / 116)
    return np.c_[116 * g[:, 1] - 16, 500 * (g[:, 0] - g[:, 1]), 200 * (g[:, 1] - g[:, 2])]
Lv = lab(vc); vchroma = np.hypot(Lv[:, 1], Lv[:, 2])
m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center; nr = m.face_normals; ar = m.area_faces; n = len(F)
a, b = m.face_adjacency.T
G = coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), shape=(n, n)).tocsr()
def comps(mask):
    k = mask[a] & mask[b]
    return connected_components(coo_matrix((np.ones(k.sum()), (a[k], b[k])), shape=(n, n)), directed=False)[1]
def sdf_cut(s, label, elig):
    """exact cut along the zero set of per-vertex s (< 0 inside); eligible faces inside get label (roundify.py)."""
    global V, F, L, TAG
    EPS = 0.012; s = np.where(np.abs(s) < EPS, np.where(s < 0, -EPS, EPS), s)
    ins_v = s < 0; cand = np.flatnonzero(ins_v[F].any(1) & ~ins_v[F].all(1)); full = np.flatnonzero(ins_v[F].all(1))
    L[full[elig[full]]] = label
    newV = []; key = {}
    def cut(i, j):
        k = (min(i, j), max(i, j))
        if k not in key:
            t = s[i] / (s[i] - s[j]); key[k] = len(V) + len(newV); newV.append(V[i] + t * (V[j] - V[i]))
        return key[k]
    keep = np.ones(len(F), bool); addF, addL, addT = [], [], []
    for fi in cand:
        tri = F[fi]; ins = ins_v[tri]; lab_in = label if elig[fi] else L[fi]; keep[fi] = False
        lone = np.flatnonzero(ins) if ins.sum() == 1 else np.flatnonzero(~ins)
        k0 = int(lone[0]); v0, v1, v2 = tri[k0], tri[(k0 + 1) % 3], tri[(k0 + 2) % 3]
        p01, p02 = cut(v0, v1), cut(v0, v2); lone_in = bool(ins[k0])
        for t3, is_in in [((v0, p01, p02), lone_in), ((p01, v1, v2), not lone_in), ((p01, v2, p02), not lone_in)]:
            addF.append(t3); addL.append(lab_in if is_in else L[fi]); addT.append(TAG[fi])
    if newV: V = np.vstack([V, np.array(newV)])
    F = np.vstack([F[keep], np.array(addF, np.int64).reshape(-1, 3)]); L = np.r_[L[keep], np.array(addL, int)]; TAG = np.r_[TAG[keep], np.array(addT, int)]
    return len(cand)
# ---- plan both cuts on the original mesh ----
head = c[:, 2] > 117
eye0 = head & np.isin(L, [WHITE, BROWN]) & (c[:, 2] > 127)           # original eye openings
near = eye0.copy()                                                  # + the old black lash faces around them
for _ in range(5): near = near | ((G @ near.astype('f4')) > 0)
bk = head & (L == BLACK) & near; cb_ = comps(bk); cba = np.bincount(cb_[bk], weights=ar[bk], minlength=cb_.max() + 1)
eye0 |= bk & (cba[cb_] < 3.0)
E = eye0.copy()                                                     # close small skin holes inside the openings
for _ in range(3): E = E | ((G @ E.astype('f4')) > 0)
for _ in range(3): E = E & ((G @ (~E).astype('f4')) == 0)
E = (E | eye0) & head & (c[:, 2] > 127)
# ---- realistic printed eyes (owner rule, man-with-drink recipe scaled): almond opening ~0.33 x eye width tall (upper
# lid = the sculpted lid, extended DOWN onto the lower lid), round black iris r = 0.25 x width clipped by the lids,
# same size both eyes, gaze from the texture, 0.25 mm lash line above the lid, no catchlight.
from scipy.ndimage import gaussian_filter1d
Ltex = Lv[:, 0]; ev0 = np.unique(F[head & np.isin(L, [WHITE, BROWN]) & (c[:, 2] > 127)]); EYEP = []   # the sculpted opening only
for sidev in (ev0[V[ev0, 0] < 0.5], ev0[V[ev0, 0] >= 0.5]):
    P = V[sidev]; xb = np.round(P[:, 0] / 0.15).astype(int); xs_ = np.unique(xb); xc = xs_ * 0.15
    top_ = gaussian_filter1d(np.array([P[xb == k, 2].max() for k in xs_]), 2, mode='nearest')
    bot_ = gaussian_filter1d(np.array([P[xb == k, 2].min() for k in xs_]), 2, mode='nearest')
    dark = (Ltex[sidev] < 40) & (P[:, 2] < np.interp(P[:, 0], xc, top_) - 0.3)
    ix = np.median(P[dark, 0]) if dark.sum() > 10 else xc.mean()
    # the opening as SEEN from the front (rays along +y): the projected extent includes the underside of the upper lid
    gx_, gz_ = np.meshgrid(np.arange(xc.min(), xc.max(), 0.04), np.arange(bot_.min() - 0.3, top_.max() + 0.3, 0.02))
    org_ = np.c_[gx_.ravel(), np.full(gx_.size, -60.), gz_.ravel()]
    _, rid, tid = m.ray.intersects_location(org_, np.tile([0, 1., 0], (len(org_), 1)), multiple_hits=False)
    vis = np.isin(L[tid], [WHITE, BROWN]) & head[tid]; vx, vz = org_[rid[vis], 0], org_[rid[vis], 2]
    vb = np.round(vx / 0.15).astype(int); vxs = np.unique(vb)
    vtop = gaussian_filter1d(np.array([vz[vb == k].max() for k in vxs]), 1.5, mode='nearest')
    vbot = gaussian_filter1d(np.array([vz[vb == k].min() for k in vxs]), 1.5, mode='nearest')
    EYEP.append(dict(xc=xc, top=top_, bot=bot_, x0=xc.min(), x1=xc.max(), ix=ix, y=np.median(P[:, 1]), vxc=vxs * 0.15, vtop=vtop, vbot=vbot))
Wm = np.mean([e['x1'] - e['x0'] for e in EYEP]); LASH = 0.22
# owner 2026-11-22: "same as customer approved" -> the approved render's eyes are the sculpted smiling slits. Keep the
# sculpted opening (no extension onto the lower lid); iris r = 0.62 x sculpt height, sitting high under the lid.
# owner 2026-11-22: "follow our eye rule for semi realistic": sculpted opening white; round black iris r = 0.55 x the
# opening height -- measured on man-with-drink it is ~0.8 (same both eyes), CENTRED so the lids clip it and black fills the eye height, white only at the
# sides; 0.22 mm lash line; no catchlight.
HV = np.mean([(e['vtop'] - e['vbot']).max() for e in EYEP]); HS = HV; HN = 0.0; RI = 0.8 * HV   # visible opening height; man-with-drink actual ratio r / h ~ 0.8 (lids clip it)
def eye_curves(e, x):
    xm, hw = (e['x0'] + e['x1']) / 2, (e['x1'] - e['x0']) / 2
    u = np.clip((x - xm) / hw, -1, 1); top_ = np.interp(x, e['xc'], e['top'])
    low = np.interp(x, e['xc'], e['bot'])
    return xm, hw, top_, low
T = np.zeros(n, bool)
for e in EYEP:
    xm, hw, top_, low = eye_curves(e, c[:, 0])
    T |= head & (np.abs(c[:, 0] - xm) < hw + 0.35) & (c[:, 2] > low - 0.35) & (c[:, 2] < top_ + LASH + 0.3) & (np.abs(c[:, 1] - e['y']) < 2.5)
T &= ~np.isin(L, [WHITE]) | E                                            # never the teeth
E = E | T
teeth = head & (L == WHITE) & (c[:, 2] <= 127)
ex = E | teeth
eligH = head & np.isin(L, [SKIN, BLACK]) & ~ex
hv = np.unique(F[head]); THR = float(__import__("os").environ.get("THR", "25")); hair = vchroma[hv] < THR
Vh = V[hv]
for x0, x1, z0, z1 in [(-8.5, -0.8, 130.6, 133.8), (2.3, 10.8, 131.9, 135.2)]:     # brows: lighter grey-brown, tails faint
    box = (Vh[:, 0] > x0) & (Vh[:, 0] < x1) & (Vh[:, 2] > z0) & (Vh[:, 2] < z1) & (Vh[:, 1] < -2)
    hair |= box & (vchroma[hv] < 30)
# moustache down to the teeth: no skin strip between them (owner: "moustache has skin leak")
tc = c[teeth]; xb = np.round(tc[:, 0] / 0.25).astype(int); top = {}
for xi, zz in zip(xb, tc[:, 2]): top[xi] = max(top.get(xi, -1e9), zz)
xs = np.array(sorted(top)); zt = np.array([top[k] for k in xs]); from scipy.ndimage import maximum_filter1d; zt = maximum_filter1d(zt, 3)
tx0, tx1 = xs.min() * 0.25 + 0.4, xs.max() * 0.25 - 0.4
zt_v = np.interp(Vh[:, 0] / 0.25, xs, zt)
strip = (Vh[:, 0] > tx0) & (Vh[:, 0] < tx1) & (Vh[:, 2] > zt_v - 0.05) & (Vh[:, 2] < zt_v + 1.6) & (Vh[:, 1] < -2)
hair |= strip
Eg = E.copy()
for _ in range(2): Eg = Eg | ((G @ Eg.astype('f4')) > 0)
hair[np.isin(hv, np.unique(F[Eg]))] = False                       # eyes are drawn by the eye pass only
hair = hair.astype(float)
print('teeth x %.1f..%.1f mm; moustache strip vertices %d' % (tx0, tx1, strip.sum()))
tree = cKDTree(Vh); pairs = tree.query_pairs(1.0, output_type='ndarray')
dd = np.linalg.norm(V[hv][pairs[:, 0]] - V[hv][pairs[:, 1]], axis=1); w = np.exp(-dd**2 / (2 * 0.45**2))
W = coo_matrix((np.r_[w, w, np.ones(len(hv))], (np.r_[pairs[:, 0], pairs[:, 1], np.arange(len(hv))], np.r_[pairs[:, 1], pairs[:, 0], np.arange(len(hv))])), shape=(len(hv),) * 2).tocsr()
hs = (W @ hair) / np.asarray(W.sum(1)).ravel()
sH = np.ones(len(V)); sH[hv] = 0.5 - hs                   # < 0 = hair
# coffee
S = (L == SKIN) & (c[:, 0] < -5) & (c[:, 0] > -35) & (c[:, 2] > 98) & (c[:, 2] < 110) & (nr[:, 2] > 0.3)
cc = comps(S); j = np.argmin(np.where(S, np.linalg.norm(c - (-16.4, -18.1, 105.0), axis=1), 1e9)); foam = S & (cc == cc[j])
mu = np.average(c[foam], 0, ar[foam]); nrm = np.average(nr[foam], 0, ar[foam]); nrm /= np.linalg.norm(nrm)
def plane(P): q = P - mu; dist = q @ nrm; return dist, np.linalg.norm(q - np.outer(dist, nrm), axis=1)
dist, rad = plane(c); Rf = np.percentile(rad[foam], 99.5)
disc = (np.abs(dist) < 0.8) & (rad < Rf + 0.6)              # crema + the foot of the inner wall; cut exactly below
fwd = np.array([0, -1., 0]); fwd -= (fwd @ nrm) * nrm; fwd /= np.linalg.norm(fwd); side = np.cross(nrm, fwd)
q = V - mu; k = 0.8 * Rf                                  # exact 2D heart distance (I. Quilez), tip toward the viewer
px = np.abs(q @ side) / k; py = (0.5 * Rf - q @ fwd) / k
d1 = np.hypot(px - 0.25, py - 0.75) - np.sqrt(2) / 4
t = 0.5 * np.maximum(px + py, 0); d2 = np.sqrt(np.minimum(px**2 + (py - 1)**2, (px - t)**2 + (py - t)**2)) * np.sign(px - py)
sHeart = np.where(py + px > 1, d1, d2) * k
dv, _ = plane(V); sHeart[np.abs(dv) > 0.6] = 1.0
print('coffee disc r %.2f mm, %.1f mm2 (was skin %.1f, white %.1f, black %.1f)' % (Rf, ar[disc].sum(), *[ar[disc & (L == k)].sum() for k in (SKIN, WHITE, BLACK)]))
# ---- apply ----
def eye_fields(Vp, idx):
    """opening and black (iris + lash) fields at vertices idx, from position only (valid for vertices a cut adds)."""
    so_all = np.ones(len(idx)); sb_all = np.ones(len(idx)); info = []
    for e in EYEP:
        P = Vp[idx]; near_ = np.abs(P[:, 0] - (e['x0'] + e['x1']) / 2) < (e['x1'] - e['x0']) / 2 + 0.6
        P = P[near_]; xm, hw, top_, low = eye_curves(e, P[:, 0])
        so = np.maximum.reduce([low - P[:, 2], P[:, 2] - top_, np.abs(P[:, 0] - xm) - hw])
        lowc = eye_curves(e, e['xc'])[3]; iz = np.interp(e['ix'], e['vxc'], (e['vtop'] + e['vbot']) / 2)   # centred in the VISIBLE opening
        si = np.maximum(np.hypot(P[:, 0] - e['ix'], P[:, 2] - iz) - RI, so)
        sl = np.maximum.reduce([top_ - 0.15 - P[:, 2], P[:, 2] - (top_ + LASH), np.abs(P[:, 0] - xm) - hw + 0.05])
        so_all[near_] = np.minimum(so_all[near_], so); sb_all[near_] = np.minimum(sb_all[near_], np.minimum(si, sl))
        info.append((xm, hw, iz))
    return so_all, sb_all, info
evT = np.unique(F[T]); _, _, info = eye_fields(V, evT)
for e, (xm, hw, iz) in zip(EYEP, info):
    print('eye at x %.2f: %.1f mm wide, opening = sculpt %.2f mm tall (sculpt %.2f), iris r %.2f at (%.2f, %.2f)' % (
        xm, 2 * hw, HS, (e['top'] - e['bot']).max(), RI, e['ix'], iz))
print('eye openings %.2f mm2 (skin holes filled %.2f mm2)' % (ar[E].sum(), ar[E & (L == SKIN)].sum()))
L[eligH] = SKIN; L[disc] = WHITE; L[E] = SKIN
TAG = np.zeros(n, int); TAG[eligH] = 1; TAG[disc] = 2; TAG[E] = 3
k1 = sdf_cut(sH, BLACK, TAG == 1); print('hair / brows / moustache: exact cut through %d faces' % k1)
def eye_vertex_field(which):
    idx = np.unique(F[TAG == 3]); out = np.ones(len(V)); so, sb, _ = eye_fields(V, idx); out[idx] = so if which == 'open' else sb; return out
k4 = sdf_cut(eye_vertex_field('open'), WHITE, TAG == 3)
k5 = sdf_cut(eye_vertex_field('black'), BLACK, TAG == 3); print('eyes: exact cuts through %d + %d faces' % (k4, k5))
dv, rv = plane(V); sCirc = rv - (Rf - 0.12); sCirc[np.abs(dv) > 0.5] = 1.0
k3 = sdf_cut(sCirc, BROWN, TAG == 2); print('crema circle r %.2f mm: exact cut through %d faces' % (Rf - 0.12, k3))
sHeart = np.r_[sHeart, np.ones(len(V) - len(sHeart))]
k2 = sdf_cut(sHeart, WHITE, TAG == 2); print('latte heart: exact cut through %d faces' % k2)
mm = trimesh.Trimesh(V, F, process=False); ar2 = mm.area_faces
print('area %.6f -> %.6f mm2' % (m.area, mm.area)); assert abs(mm.area - m.area) < 1e-6 * m.area
_, cnt = np.unique(np.sort(mm.edges, 1), axis=0, return_counts=True); print('edges not shared by exactly 2 faces:', int((cnt != 2).sum()))
cen = mm.triangles_center; h2 = cen[:, 2] > 117
print('head black %.1f mm2, skin %.1f mm2' % (ar2[h2 & (L == BLACK)].sum(), ar2[h2 & (L == SKIN)].sum()))
# leaks found on review: black line under the teeth (inside the mouth -- never black there) -> skin; black patches
# inside both shirt cuffs (cream in the texture) -> white
mm = trimesh.Trimesh(V, F, process=False); cen = mm.triangles_center; aa, bb = mm.face_adjacency.T; nn = len(F)
def comp_at(lbl, p):
    S_ = L == lbl; k_ = S_[aa] & S_[bb]
    cc_ = connected_components(coo_matrix((np.ones(k_.sum()), (aa[k_], bb[k_])), shape=(nn, nn)), directed=False)[1]
    j_ = np.argmin(np.where(S_, np.linalg.norm(cen - p, axis=1), 1e9)); return S_ & (cc_ == cc_[j_])
for nm, p_, to in [('mouth line under the teeth', (2.1, -5.6, 120.3), SKIN), ('left cuff', (-33.3, 0.7, 91.1), WHITE), ('right cuff', (-23.9, -0.8, 87.0), WHITE)]:
    t_ = comp_at(BLACK, np.array(p_))
    assert mm.area_faces[t_].sum() < 5, nm
    L[t_] = to; print('%s: black %.2f mm2 -> %s' % (nm, mm.area_faces[t_].sum(), ['white', 'brown', 'skin', 'black'][to]))
np.savez('tools/r3.npz', v=V, f=F.astype(np.int32), l=L.astype('u1')); np.save('tools/r3_tag.npy', TAG.astype('u1'))
