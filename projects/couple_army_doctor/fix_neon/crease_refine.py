"""Crease-snap every colour edge onto the SCULPT (owner 2026-11-28: "every shape gets its colour").
fixed4.npz (smoothed, leak-free) -> fixed5.npz

The geometry already says where a part ends: the stethoscope tube sits on the coat, the shirt collar has its own edge,
the neckline is a fold. A multi-label graph cut (alpha-expansion, PyMaxflow; as scripts/crease_snap.py) over a band
of faces round every boundary:
  unary    = area * (distance to the nearest face that already has that colour / 0.6 mm)^... (0 for the current colour,
             forbidden beyond 1.0 mm) -> a boundary may move about 0.7 mm at most;
  pairwise = 0.5 * edge length * crease(angle): cutting along a concave fold is ~free, along a convex ridge cheap,
             across smooth surface full price (which also straightens wiggles).
Protected exactly-drawn parts are left alone (her eyes + teeth, his eyes, name tag, stars, hem, small parts)."""
import numpy as np, trimesh, time, maxflow
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
SKIN, BLACK, WHITE, GREEN, YELLOW = range(5); K = 5
NAMES = ['skin', 'black', 'white', 'green', 'yellow']
LAM_U, D0, DMAX, LAM_P, BAND = 1.0, 0.6, 1.0, 0.5, 1.0
z = np.load('fixed4.npz'); V, F, L = z['v'].astype(float), z['f'].astype(np.int64), z['l'].astype(int)
t0 = time.time()
m = trimesh.Trimesh(V, F, process=False); c = m.triangles_center; A = m.area_faces; n = len(F)
a, b = m.face_adjacency.T; ae = m.face_adjacency_edges
elen = np.linalg.norm(V[ae[:, 0]] - V[ae[:, 1]], axis=1); ang = np.degrees(m.face_adjacency_angles); convex = m.face_adjacency_convex
crease = np.where(convex, np.exp(-(ang / 40.0) ** 2), np.exp(-(ang / 14.0) ** 2))
W = LAM_P * elen * crease

def boxmask(p, x0, x1, y0, y1, z0, z1):
    return (p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1) & (p[:, 2] > z0) & (p[:, 2] < z1)
HER_FACE = (-2.0, 12.0, -20, -3.0, 113.0, 128.0); HIS_FACE = (-16.0, 0.0, -20, -9.0, 128.0, 141.0)
prot = np.zeros(n, bool)
prot |= boxmask(c, *HER_FACE) & (c[:, 2] > 115.5) | boxmask(c, *HIS_FACE) & (c[:, 2] > 131.0)
prot |= boxmask(c, -20.5, -9.0, -20, -10, 106.5, 113.5)
for q in [np.array([-23.7, -4.0, 123.4]), np.array([1.0, 6.0, 123.3])]: prot |= np.linalg.norm(c - q, axis=1) < 6.5
prot |= (c[:, 2] > 6.6) & (c[:, 2] < 7.8) & np.isin(L, [SKIN, YELLOW])
same = L[a] == L[b]
nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(n, n)), directed=False)
small = (np.bincount(comp, A, nc) < 4.0)[comp]
dd, _ = cKDTree(c[small]).query(c, distance_upper_bound=0.35); prot |= np.isfinite(dd)

# band round every boundary
bf = np.unique(np.r_[a[~same], b[~same]])
dband, _ = cKDTree(c[bf]).query(c, distance_upper_bound=BAND)
band = np.isfinite(dband) & ~prot
idx = np.flatnonzero(band); nb_ = len(idx); pos = -np.ones(n, int); pos[idx] = np.arange(nb_)
print('band faces %d of %d (%.0f s)' % (nb_, n, time.time() - t0))
# unary: distance from each band face to the nearest face of each colour (within DMAX)
U = np.zeros((nb_, K))
for k in range(K):
    fk = np.flatnonzero(L == k)
    if len(fk) == 0: U[:, k] = 1e6; continue
    d, _ = cKDTree(c[fk]).query(c[idx], distance_upper_bound=DMAX + 0.01)
    U[:, k] = np.where(np.isfinite(d), LAM_U * A[idx] * (d / D0) ** 2, 1e6)
U[np.arange(nb_), L[idx]] = 0.0
# pairwise to fixed (non-band) neighbours folds into the unary
ib, jb = band[a], band[b]
for x, y in [(a, b), (b, a)]:
    msk = band[x] & ~band[y]
    for k in range(K): np.add.at(U[:, k], pos[x[msk]], W[msk] * (L[y[msk]] != k))
inner = ib & jb; ei, ej, w = pos[a[inner]], pos[b[inner]], W[inner]
cur = L[idx].copy()
for it in range(3):
    changed = 0
    for al in range(K):
        li, lj = cur[ei], cur[ej]
        e00 = w * (li != lj); e01 = w * (li != al); e10 = w * (lj != al); edge = (e01 + e10 - e00) / 2
        lin = U[:, al] - U[np.arange(nb_), cur]
        np.add.at(lin, ei, e10 - e00 - edge); np.add.at(lin, ej, e01 - e00 - edge)
        g = maxflow.Graph[float](nb_, len(ei)); g.add_nodes(nb_)
        g.add_edges(ei, ej, np.maximum(edge, 0), np.maximum(edge, 0))
        g.add_grid_tedges(np.arange(nb_), np.maximum(lin, 0), np.maximum(-lin, 0)); g.maxflow()
        new = np.where(g.get_grid_segments(np.arange(nb_)), al, cur)
        changed += int((new != cur).sum()); cur = new
    print('alpha-expansion pass %d: %d faces changed (%.0f s)' % (it + 1, changed, time.time() - t0))
    if changed == 0: break
moved = cur != L[idx]
print('faces re-coloured by crease snap: %d (%.2f mm2)' % (moved.sum(), A[idx][moved].sum()))
for k in range(K):
    for j in range(K):
        s_ = (L[idx] == k) & (cur == j) & moved
        if s_.sum(): print('   %s -> %s: %.2f mm2' % (NAMES[k], NAMES[j], A[idx][s_].sum()))
L[idx] = cur

# islands again (same keep rules as polish.py)
def island_pass():
    global L
    tot = 0
    for _ in range(4):
        same = L[a] == L[b]
        nc, comp = connected_components(coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(n, n)), directed=False)
        ca = np.bincount(comp, A, nc); lab = np.zeros(nc, int); lab[comp] = L
        d = ~same; vote = np.zeros((nc, 5)); np.add.at(vote, (comp[a[d]], L[b[d]]), 1); np.add.at(vote, (comp[b[d]], L[a[d]]), 1); nb = vote.argmax(1)
        cen = np.zeros((nc, 3)); np.add.at(cen, comp, c * A[:, None]); cen /= np.maximum(ca, 1e-12)[:, None]
        her = boxmask(cen, *HER_FACE); his = boxmask(cen, *HIS_FACE)
        keep = ((lab == WHITE) & (nb == YELLOW) & (ca > 0.3)) | ((lab == YELLOW) & (nb == GREEN) & (ca > 0.3)) | ((lab == YELLOW) & (nb == SKIN) & (ca > 0.3)) \
             | ((lab == BLACK) & (nb == GREEN) & (ca > 0.8)) | ((lab == WHITE) & (nb == SKIN) & (ca > 0.5) & her) | (((her | his) & np.isin(lab, [BLACK, WHITE]) & (ca > 0.07) & ~boxmask(cen, 1.5, 7.6, -20, -4, 116.0, 119.0)) | (boxmask(cen, -0.8, 7.6, -20, -4, 120.6, 124.05) & np.isin(lab, [BLACK, WHITE]))) \
             | ((lab == WHITE) & np.isin(nb, [BLACK, SKIN]) & (ca > 0.3) & ~her & ~his)
        merge = (ca < 2.0) & ~keep & (vote.sum(1) > 0)
        if not merge.any(): break
        fm = merge[comp]; L[fm] = nb[comp][fm]; tot += fm.sum()
    print('islands after the snap: %d faces re-coloured' % tot)
island_pass()
np.savez('fixed5.npz', v=V, f=F.astype(np.int32), l=L.astype('u1'))
print('label areas', {NAMES[k]: round(float(A[L == k].sum()), 1) for k in range(5)}, '(%.0f s)' % (time.time() - t0))
