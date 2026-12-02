"""PASS 2 (coarse edges, sigma 0.35 mm): fixed3.npz -> fixed4.npz. Small parts (< 4 mm2 patches + 0.35 mm round them, the face windows) are protected so nothing thin shrinks.
Whole-model colour polish (owner 2026-11-28: "go pixel by pixel, every shape gets its colour, fix all colour leaks,
colour edges correctly smooth").  fixed2b.npz (v2 eye + teeth design) -> fixed3.npz

1. ISLANDS: every connected colour patch < 2 mm2 is a leak and joins its neighbours (edge-weighted vote), EXCEPT the
   real small parts: dress buttons (white on yellow), stars + board/jacket buttons (yellow on green), bracelet beads
   (yellow on skin), the tie (black on green), the teeth band, and the eye parts / brows inside both face windows.
2. EDGES: every colour boundary on the model is re-cut along the 0.5 level of a smoothed label field
   (Gaussian, sigma 0.16 mm, only between vertices whose normals agree, so nothing bleeds across a gap between two
   surfaces), with EXACT level-set cuts (watertight, surface unchanged). Already-exact drawings are left alone:
   her eyes + teeth (design region), his eyes, the name tag, the shoulder-board stars, the leggings hem cut.
3. ISLANDS again (smoothing can leave slivers), same keep rules.
"""
import numpy as np, trimesh, time
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
SKIN, BLACK, WHITE, GREEN, YELLOW = range(5)
NAMES = ['skin', 'black', 'white', 'green', 'yellow']
z = np.load('fixed3.npz'); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
A0 = trimesh.Trimesh(V, F, process=False).area
t0 = time.time()

def boxmask(c, x0, x1, y0, y1, z0, z1):
    return (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 1] > y0) & (c[:, 1] < y1) & (c[:, 2] > z0) & (c[:, 2] < z1)
HER_FACE = (-2.0, 12.0, -20, -3.0, 113.0, 128.0)
HIS_FACE = (-16.0, 0.0, -20, -9.0, 128.0, 141.0)

def island_pass(tag):
    global L
    m = trimesh.Trimesh(V, F, process=False); A = m.area_faces; c = m.triangles_center; a, b = m.face_adjacency.T; n = len(F)
    total = 0
    for it in range(4):
        same = L[a] == L[b]
        nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(n, n)), directed=False)
        ca = np.bincount(comp, A, nc); lab = np.zeros(nc, int); lab[comp] = L
        d = ~same; vote = np.zeros((nc, 5))
        np.add.at(vote, (comp[a[d]], L[b[d]]), 1); np.add.at(vote, (comp[b[d]], L[a[d]]), 1)
        nb = vote.argmax(1)
        cen = np.zeros((nc, 3)); np.add.at(cen, comp, c * A[:, None]); cen /= np.maximum(ca, 1e-12)[:, None]
        her = boxmask(cen, *HER_FACE); his = boxmask(cen, *HIS_FACE)
        keep = np.zeros(nc, bool)
        keep |= (lab == WHITE) & (nb == YELLOW) & (ca > 0.3)          # dress buttons
        keep |= (lab == YELLOW) & (nb == GREEN) & (ca > 0.3)          # stars, board + jacket buttons
        keep |= (lab == YELLOW) & (nb == SKIN) & (ca > 0.3)           # bracelet beads
        keep |= (lab == BLACK) & (nb == GREEN) & (ca > 0.8)           # tie
        keep |= (lab == WHITE) & (nb == SKIN) & (ca > 0.5) & her      # teeth band
        keep |= ((her | his) & np.isin(lab, [BLACK, WHITE]) & (ca > 0.07) & ~boxmask(cen, 1.5, 7.6, -20, -4, 116.0, 119.0)) | (boxmask(cen, -0.8, 7.6, -20, -4, 120.6, 124.05) & np.isin(lab, [BLACK, WHITE]))   # eyes, irises, lashes, brows, eye whites
        keep |= (lab == WHITE) & np.isin(nb, [BLACK, SKIN]) & (ca > 0.3) & ~her & ~his   # earrings, stethoscope, tag border
        merge = (ca < 2.0) & ~keep & (vote.sum(1) > 0)
        # never black or a stray white tooth inside her mouth: any small patch in the mouth that is not the teeth band -> skin
        mouth = boxmask(cen, 1.5, 7.6, -20, -4, 116.0, 119.0)
        nb = np.where(mouth & merge, SKIN, nb)
        if not merge.any(): break
        fm = merge[comp]; L[fm] = nb[comp][fm]; total += fm.sum()
        if it == 0:
            for ci in np.flatnonzero(merge & (ca > 0.1)):
                print('   %-6s on %-6s %.3f mm2 at (%.1f %.1f %.1f) -> %s' % (NAMES[lab[ci]], NAMES[vote[ci].argmax()], ca[ci], *cen[ci], NAMES[nb[ci]]))
            print('   + %d patches below 0.1 mm2' % (merge & (ca <= 0.1)).sum())
    print('%s: %d faces re-coloured (%.0f s)' % (tag, total, time.time() - t0))

def protected_mask():
    m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center
    p = np.zeros(len(F), bool)
    p |= boxmask(c, -0.8, 7.6, -20, -4, 120.6, 124.05) & np.isin(L, [BLACK, WHITE]) # her eyes (exact design); brows sit above 124
    p |= boxmask(c, -0.8, 7.6, -20, -4, 120.6, 124.05) & ~boxmask(c, -0.8, 7.6, -20, -4, 123.9, 130)   # eye skin round the cut
    p |= boxmask(c, 1.5, 7.6, -20, -4, 116.0, 119.0)                               # mouth / teeth (exact design)
    p |= boxmask(c, -13.5, -1.5, -20, -10, 134.8, 137.0)                           # his eyes
    p |= boxmask(c, -20.5, -9.0, -20, -10, 106.5, 113.5)                           # name tag (exact rectangles)
    for q in [np.array([-23.7, -4.0, 123.4]), np.array([1.0, 6.0, 123.3])]:       # shoulder-board stars (exact)
        p |= np.linalg.norm(c - q, axis=1) < 6.5
    p |= (c[:, 2] > 6.6) & (c[:, 2] < 7.8) & np.isin(L, [SKIN, YELLOW])           # leggings hem (straight cut at 7.20)
    # pass 2: every small part and both whole faces keep their shapes
    p |= boxmask(c, *HER_FACE) & (c[:, 2] > 115.5) | boxmask(c, *HIS_FACE) & (c[:, 2] > 131.0)
    a, b = m.face_adjacency.T; n = len(F); A = m.area_faces; same = L[a] == L[b]
    nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(n, n)), directed=False)
    small = (np.bincount(comp, A, nc) < 4.0)[comp]
    vs = np.unique(F[small]); dd, _ = cKDTree(V[vs]).query(c, distance_upper_bound=0.35)
    p |= np.isfinite(dd)
    return p

def smooth_all(sigma=0.16):
    global V, F, L
    m = trimesh.Trimesh(V, F, process=False); vn = m.vertex_normals
    prot = protected_mask()
    # boundary vertices: touched by faces of 2+ labels (unprotected faces only)
    nV = len(V); lab_seen = np.zeros((nV, 5), bool)
    for k in range(5): lab_seen[F[(L == k) & ~prot].ravel(), k] = True
    bverts = np.flatnonzero(lab_seen.sum(1) >= 2)
    # band: vertices within 3 sigma of a boundary vertex
    tree = cKDTree(V[bverts]); dist, _ = tree.query(V, distance_upper_bound=3 * sigma)
    inband = np.isfinite(dist)
    elig = inband[F].all(1) & ~prot
    vids = np.unique(F[elig]); P = V[vids]; N = vn[vids]; k_ = len(vids)
    # per-vertex label fractions from the incident eligible faces (area weighted)
    A = m.area_faces; frac = np.zeros((nV, 5)); w0 = np.zeros(nV)
    for j in range(3):
        np.add.at(frac, (F[elig, j], L[elig]), A[elig]); np.add.at(w0, F[elig, j], A[elig])
    frac = frac[vids] / np.maximum(w0[vids], 1e-12)[:, None]
    pr = cKDTree(P).query_pairs(2.5 * sigma, output_type='ndarray')
    ok = np.einsum('ij,ij->i', N[pr[:, 0]], N[pr[:, 1]]) > 0.5
    pr = pr[ok]; d = np.linalg.norm(P[pr[:, 0]] - P[pr[:, 1]], axis=1); w = np.exp(-d ** 2 / (2 * sigma ** 2))
    W = coo_matrix((np.r_[w, w, np.ones(k_)], (np.r_[pr[:, 0], pr[:, 1], np.arange(k_)], np.r_[pr[:, 1], pr[:, 0], np.arange(k_)])), shape=(k_, k_)).tocsr()
    fs = (W @ frac) / np.asarray(W.sum(1)).ravel()[:, None]
    G = np.zeros((nV, 5)); G[vids] = fs                    # fields at every vertex (0 outside the band, unused there)
    print('edge smoothing: %d boundary vertices, %d band faces, %d vertex pairs (%.0f s)' % (len(bverts), elig.sum(), len(pr), time.time() - t0))
    # sequential exact cuts, one label at a time; fields interpolated onto every new vertex
    tot = 0
    for lab in range(5):
        if not (L[elig] == lab).any() and not (G[vids, lab] > 0.5).any(): continue
        others = np.delete(G, lab, axis=1).max(1); s = others - G[:, lab]
        newV, key = [], {}
        EPS = 1e-4; s = np.where(np.abs(s) < EPS, np.where(s < 0, -EPS, EPS), s)
        ins = s < 0; inF = ins[F]
        cand = np.flatnonzero(inF.any(1) & ~inF.all(1)); full = np.flatnonzero(inF.all(1) & elig)   # split every crossing face (no T-junctions); only eligible pieces change colour
        L[full] = lab
        def cut(i, j):
            kk = (min(i, j), max(i, j))
            if kk not in key:
                t = s[i] / (s[i] - s[j]); key[kk] = len(V) + len(newV); newV.append((V[i] + t * (V[j] - V[i]), G[i] + t * (G[j] - G[i])))
            return key[kk]
        keepF = np.ones(len(F), bool); addF, addL = [], []
        for fi in cand:
            tri = F[fi]; iv = ins[tri]; keepF[fi] = False
            lone = np.flatnonzero(iv) if iv.sum() == 1 else np.flatnonzero(~iv)
            k0 = int(lone[0]); v0, v1, v2 = tri[k0], tri[(k0 + 1) % 3], tri[(k0 + 2) % 3]
            p01, p02 = cut(v0, v1), cut(v0, v2); lone_in = bool(iv[k0])
            for t3, inside in [((v0, p01, p02), lone_in), ((p01, v1, v2), not lone_in), ((p01, v2, p02), not lone_in)]:
                addF.append(t3); addL.append(lab if (inside and elig[fi]) else L[fi])
        if newV:
            V = np.vstack([V, np.array([q[0] for q in newV])]); G = np.vstack([G, np.array([q[1] for q in newV])])
            vids = np.r_[vids, np.arange(len(V) - len(newV), len(V))]
        nadd = len(addF)
        F = np.vstack([F[keepF], np.array(addF, np.int64).reshape(-1, 3)]); L = np.r_[L[keepF], np.array(addL, int)]
        elig = np.r_[elig[keepF], np.repeat(elig[cand], 3)]
        tot += len(cand); print('   %-6s edge: exact cut through %d faces' % (NAMES[lab], len(cand)))
    print('edges done: %d faces cut (%.0f s)' % (tot, time.time() - t0))

island_pass('islands (before)')
smooth_all(0.35)
island_pass('islands (after smoothing)')
mm = trimesh.Trimesh(V, F, process=False); _, cnt = np.unique(np.sort(mm.edges, 1), axis=0, return_counts=True)
print('faces %d, area %.4f -> %.4f, edges not shared by 2: %d' % (len(F), A0, mm.area, (cnt != 2).sum()))
assert abs(mm.area - A0) < 1e-6 * A0 and (cnt != 2).sum() == 0
np.savez('fixed4.npz', v=V, f=F.astype(np.int32), l=L.astype('u1'))
print('label areas', {NAMES[k]: round(float(mm.area_faces[L == k].sum()), 1) for k in range(5)})
