"""Clean rebuild of the v7 colouring on the v6 base mesh (fixed2b.npz, which writes manifold), so the file has no
micro edges: 5 chained cut passes had left ~400k edges < 5 microns that a slicer welds into non-manifold edges.
  1. every fixed2b face takes the v7 colour (fixed7.npz: leak merges + both smoothing passes + crease snap + hem) at its
     centroid (fixed7 faces are pieces of fixed2b faces);
  2. ONE smoothing pass (sigma 0.12 mm, normal-aware) with exact cuts whose new points are SNAPPED onto an existing
     corner when they would land within 8 % of it (no micro edges);
  3. the 8.30 mm trouser hem (green -> black below, pause 1) as a straight exact cut, same snapping;
  4. island clean-up (polish.py keep rules).                                       -> fixed8.npz"""
import numpy as np, trimesh, time
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
SKIN, BLACK, WHITE, GREEN, YELLOW = range(5); NAMES = ['skin', 'black', 'white', 'green', 'yellow']
TSNAP = 0.08
NEWINFO = []
t0 = time.time()
z = np.load('fixed2b.npz'); V, F = z['v'].astype(float), z['f'].astype(np.int64)
A0 = trimesh.Trimesh(V, F, process=False).area
z7 = np.load('fixed5.npz'); V7, F7, L7 = z7['v'], z7['f'].astype(np.int64), z7['l'].astype(int)   # crease-snapped, smooth brows (fixed6's extra pass made lumps: vertex-density bias)
c7 = V7[F7].mean(1); c = V[F].mean(1)
_, nn = cKDTree(c7).query(c); L = L7[nn].copy()
print('labels carried over from v7 (%.0f s)' % (time.time() - t0))

def boxmask(p, x0, x1, y0, y1, z0, z1):
    return (p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1) & (p[:, 2] > z0) & (p[:, 2] < z1)
HER_FACE = (-2.0, 12.0, -20, -3.0, 113.0, 128.0); HIS_FACE = (-16.0, 0.0, -20, -9.0, 128.0, 141.0)

def snap_cut(s, newlab, elig):
    """exact cut along s = 0 (s < 0 inside); inside pieces of eligible faces -> newlab (scalar or per-face array).
    A cut point within TSNAP of an edge end is snapped onto that corner (no new vertex): no micro edges."""
    global V, F, L
    s = np.where(s == 0, 1e-9, s); ins = s < 0; inF = ins[F]
    cand = np.flatnonzero(inF.any(1) & ~inF.all(1)); full = np.flatnonzero(inF.all(1) & elig)
    nl = np.broadcast_to(newlab, (len(F),)) if np.ndim(newlab) else np.full(len(F), newlab)
    L[full] = nl[full]; newV, key = [], {}
    def cut(i, j):
        k = (min(i, j), max(i, j))
        if k not in key:
            t = s[i] / (s[i] - s[j])
            if t < TSNAP: key[k] = i
            elif t > 1 - TSNAP: key[k] = j
            else: key[k] = len(V) + len(newV); newV.append(V[i] + t * (V[j] - V[i])); NEWINFO.append((i, j, t))
        return key[k]
    keep = np.ones(len(F), bool); addF, addL = [], []
    for fi in cand:
        tri = F[fi]; iv = ins[tri]; keep[fi] = False
        lone = np.flatnonzero(iv) if iv.sum() == 1 else np.flatnonzero(~iv)
        k0 = int(lone[0]); v0, v1, v2 = tri[k0], tri[(k0 + 1) % 3], tri[(k0 + 2) % 3]
        p01, p02 = cut(v0, v1), cut(v0, v2); lone_in = bool(iv[k0])
        # the two sub-polygons in the triangle's own winding (v0, p01, v1, v2, p02); snapped points repeat a corner,
        # so repeats are dropped and each polygon is fanned from a NEW cut point (never a zero-area triangle, and the
        # split always matches the neighbour across each edge -> no T-junctions)
        nV = len(V)
        for poly, inside in [([v0, p01, p02], lone_in), ([p01, v1, v2, p02], not lone_in)]:
            q = []
            for x in poly:
                x = int(x)
                if not q or q[-1] != x: q.append(x)
            if len(q) > 1 and q[0] == q[-1]: q.pop()
            if len(q) < 3: continue
            ap = next((i for i, x in enumerate(q) if x >= nV), 0); q = q[ap:] + q[:ap]
            for i in range(1, len(q) - 1):
                addF.append((q[0], q[i], q[i + 1])); addL.append(nl[fi] if (inside and elig[fi]) else L[fi])
    if newV: V = np.vstack([V, np.array(newV)])
    F = np.vstack([F[keep], np.array(addF, np.int64).reshape(-1, 3)]); L = np.r_[L[keep], np.array(addL, int)]
    return len(cand)

def protected():
    cc = V[F].mean(1); p = np.zeros(len(F), bool)
    p |= boxmask(cc, -0.8, 7.6, -20, -4, 120.6, 124.05) & np.isin(L, [BLACK, WHITE])
    p |= boxmask(cc, -0.8, 7.6, -20, -4, 120.6, 124.05) & ~boxmask(cc, -0.8, 7.6, -20, -4, 123.9, 130)
    p |= boxmask(cc, 1.5, 7.6, -20, -4, 116.0, 119.0)
    p |= boxmask(cc, -13.5, -1.5, -20, -10, 134.8, 137.0)
    p |= boxmask(cc, -20.5, -9.0, -20, -10, 106.5, 113.5)
    for q in [np.array([-23.7, -4.0, 123.4]), np.array([1.0, 6.0, 123.3])]: p |= np.linalg.norm(cc - q, axis=1) < 6.5
    p |= (cc[:, 2] > 6.6) & (cc[:, 2] < 7.8) & np.isin(L, [SKIN, YELLOW])
    return p

# 2) one multi-label smoothing pass
sigma = 0.10
# the field comes from the FINE v7 mesh (sub-triangle boundaries), evaluated at the base vertices (which are the first
# len(V) vertices of fixed7: every cut only appended vertices). Sampling the field instead of copying whole-triangle
# colours keeps the smooth brows / edges of v7.
assert np.allclose(V7[:len(V)], V), 'source must extend the fixed2b vertex list'
m7 = trimesh.Trimesh(V7, F7, process=False); vn7 = m7.vertex_normals; A7 = m7.area_faces; nV7 = len(V7)
frac7 = np.zeros((nV7, 5)); w7 = np.zeros(nV7)
for j in range(3): np.add.at(frac7, (F7[:, j], L7), A7); np.add.at(w7, F7[:, j], A7)
frac7 /= np.maximum(w7, 1e-12)[:, None]
bv7 = np.flatnonzero((frac7 > 1e-9).sum(1) >= 2)
d7, _ = cKDTree(V7[bv7]).query(V7, distance_upper_bound=3 * sigma); band7 = np.isfinite(d7)
vids7 = np.flatnonzero(band7); P = V7[vids7]; N = vn7[vids7]; k_ = len(vids7)
pr = cKDTree(P).query_pairs(2.5 * sigma, output_type='ndarray'); pr = pr[np.einsum('ij,ij->i', N[pr[:, 0]], N[pr[:, 1]]) > 0.5]
d = np.linalg.norm(P[pr[:, 0]] - P[pr[:, 1]], axis=1); w = np.exp(-d ** 2 / (2 * sigma ** 2))
W = coo_matrix((np.r_[w, w, np.ones(k_)], (np.r_[pr[:, 0], pr[:, 1], np.arange(k_)], np.r_[pr[:, 1], pr[:, 0], np.arange(k_)])), shape=(k_, k_)).tocsr()
va = np.zeros(nV7); np.add.at(va, F7.ravel(), np.repeat(A7 / 3, 3)); av = va[vids7]   # vertex AREA weights: dense cut points must not outvote
G7 = frac7.copy(); G7[vids7] = (W @ (frac7[vids7] * av[:, None])) / (W @ av)[:, None]
nV = len(V); G = G7[:nV].copy(); ing = band7[:nV].copy()
prot = protected()
# every base triangle that CONTAINS a v7 colour edge is re-cut (fine faces mapped to their base triangle by centroid)
_, parent = cKDTree(V[F].mean(1)).query(c7)
mixed = np.zeros(len(F), bool); lab0 = np.full(len(F), -1)
first = np.full(len(F), -1); first[parent[::-1]] = L7[::-1]
mixed[parent[L7 != first[parent]]] = True
elig = (ing[F].any(1) | mixed) & ~prot
ing[F[elig].ravel()] = True
print('base triangles holding a colour edge: %d' % mixed.sum())
print('smoothing: %d band faces (%.0f s)' % (elig.sum(), time.time() - t0))
for lab in range(5):
    s = np.delete(G, lab, axis=1).max(1) - G[:, lab]; s[~ing] = 1.0
    nV0 = len(V); NEWINFO.clear(); k = snap_cut(s, lab, elig)
    nnew = len(V) - nV0
    if nnew:   # interpolate the fields onto the new vertices (from the two edge ends: nearest-two lookup is enough here)
        ni = np.array(NEWINFO); a_, b_ = ni[:, 0].astype(int), ni[:, 1].astype(int); t = ni[:, 2:3]
        G = np.vstack([G, (1 - t) * G[a_] + t * G[b_]]); ing = np.r_[ing, ing[a_] & ing[b_]]
    elig = ~protected() & ing[F].any(1)   # band faces (new pieces included), protection re-checked
    print('   %-6s edge: exact cut through %d faces' % (NAMES[lab], k))

# 3) trouser hem for pause 1
cc = V[F].mean(1)
eh = (L == GREEN) & (V[F][:, :, 2].min(1) < 8.8)
print('hem 8.30: %d faces cut' % snap_cut(V[:, 2] - 8.32, BLACK, eh))
g = L == GREEN; print('   green now starts at %.3f mm' % V[F[g]][:, :, 2].min())
assert V[F[g]][:, :, 2].min() >= 8.28   # snapping may move the cut by < 8 % of an edge

# 4) islands
m = trimesh.Trimesh(V, F, process=False); A = m.area_faces; c = m.triangles_center; a, b = m.face_adjacency.T; n = len(F); tot = 0
for _ in range(4):
    same = L[a] == L[b]
    nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(n, n)), directed=False)
    ca = np.bincount(comp, A, nc); lab = np.zeros(nc, int); lab[comp] = L
    dd = ~same; vote = np.zeros((nc, 5)); np.add.at(vote, (comp[a[dd]], L[b[dd]]), 1); np.add.at(vote, (comp[b[dd]], L[a[dd]]), 1); nb = vote.argmax(1)
    cen = np.zeros((nc, 3)); np.add.at(cen, comp, c * A[:, None]); cen /= np.maximum(ca, 1e-12)[:, None]
    her = boxmask(cen, *HER_FACE); his = boxmask(cen, *HIS_FACE)
    keep = ((lab == WHITE) & (nb == YELLOW) & (ca > 0.3)) | ((lab == YELLOW) & (nb == GREEN) & (ca > 0.3)) | ((lab == YELLOW) & (nb == SKIN) & (ca > 0.3)) \
         | ((lab == BLACK) & (nb == GREEN) & (ca > 0.8)) | ((lab == WHITE) & (nb == SKIN) & (ca > 0.5) & her) | (((her | his) & np.isin(lab, [BLACK, WHITE]) & (ca > 0.07) & ~boxmask(cen, 1.5, 7.6, -20, -4, 116.0, 119.0)) | (boxmask(cen, -0.8, 7.6, -20, -4, 120.6, 124.05) & np.isin(lab, [BLACK, WHITE]))) \
         | ((lab == WHITE) & np.isin(nb, [BLACK, SKIN]) & (ca > 0.3) & ~her & ~his)
    merge = (ca < 2.0) & ~keep & (vote.sum(1) > 0)
    mouth = boxmask(cen, 1.5, 7.6, -20, -4, 116.0, 119.0); nb = np.where(mouth & merge, SKIN, nb)
    # the hem: never let a merge put green back below 8.30
    if not merge.any(): break
    fm = merge[comp]; L[fm] = nb[comp][fm]; tot += fm.sum()
lowg = (L == GREEN) & (V[F][:, :, 2].min(1) < 8.30); L[lowg] = BLACK
print('islands: %d faces re-coloured' % tot)

# checks: manifold at the writer's precision (6 decimals)
e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); _, ce = np.unique(e, axis=0, return_counts=True)
el = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1)
q = np.round(V, 6); nu = len(np.unique(q, axis=0))
mm = trimesh.Trimesh(V, F, process=False)
print('faces %d, area %.4f -> %.4f, edges not shared by 2: %d, shortest edge %.5f mm, coincident vertices at 6 dp: %d, bodies %d'
      % (len(F), A0, mm.area, (ce != 2).sum(), el.min(), len(V) - nu, mm.body_count))
assert (ce != 2).sum() == 0 and len(V) == nu and abs(mm.area - A0) < 1e-5 * A0
np.savez('fixed8.npz', v=V, f=F.astype(np.int32), l=L.astype('u1'))
print('label areas', {NAMES[k]: round(float(mm.area_faces[L == k].sum()), 1) for k in range(5)}, '(%.0f s)' % (time.time() - t0))
