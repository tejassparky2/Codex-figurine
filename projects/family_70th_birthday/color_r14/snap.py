"""Crease-aware boundary snap + smooth contour cut for one binary boundary (set A vs the rest) inside a region.

1. band = faces within R mm of the present A / not-A boundary; faces near the band's rim keep their side (terminals)
2. min-cut: edge cost = edge length (mm) x g(concavity at the edge), g small in a concave crease (the foot of a
   raised object such as hair on skin), measured at ~0.2 mm scale (umbrella-smoothed surface), so the cut is the
   shortest line in mm that prefers creases; a small area price (eps per mm2 flipped) keeps it near where it was
3. the cut is smoothed sub-triangle: the membership field is relaxed a few umbrella steps on the vertices and the
   triangles are cut along its 0.5 level (cut.split), so the edge is a clean curve, not a sawtooth.
Faces in `fixed` never change and are not crossed."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
import maxflow
import geo, cut


def snap(V, F, L, inA, region, fixed, arrays, R=3.0, eps=0.25, h0=0.012, smooth_it=4, fill=None, log=print, gmin=0.04, prior=None, eps_prior=0.3, fixed_side=None, fixed_cost=True):
    """inA: bool per face (side A). region: faces that may take part. arrays: extra per-face arrays carried through
    the cut. fill: label given to faces that become not-A (None = nearest not-A label). Returns V, F, L, arrays, inA."""
    act = region & ~fixed
    idx = np.flatnonzero(act)
    sub = F[idx]; a_sub = inA[idx]
    fa, fb = geo.adjacency(sub)
    bd = a_sub[fa] != a_sub[fb]
    if not bd.any():
        return V, F, L, [region, fixed] + list(arrays), inA
    cen = V[sub].mean(1)
    bpts = (cen[fa[bd]] + cen[fb[bd]]) / 2
    d, _ = cKDTree(bpts).query(cen, distance_upper_bound=R)
    band = np.isfinite(d)
    bi = np.flatnonzero(band); remap = -np.ones(len(sub), np.int64); remap[bi] = np.arange(len(bi))
    e = band[fa] & band[fb]; ea = remap[fa[e]]; eb = remap[fb[e]]
    Fb = sub[bi]; cb = cen[bi]; ab = a_sub[bi]; db = d[bi]
    # concavity at ~0.2 mm scale on the band's vertices
    vid, inv = np.unique(Fb, return_inverse=True); Fl = inv.reshape(-1, 3); P = V[vid]
    n = np.cross(P[Fl[:, 1]] - P[Fl[:, 0]], P[Fl[:, 2]] - P[Fl[:, 0]]); ar = np.linalg.norm(n, axis=1) / 2
    vn = np.zeros_like(P)
    for k in range(3): np.add.at(vn, Fl[:, k], n)
    vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
    ii = np.concatenate([Fl[:, 0], Fl[:, 1], Fl[:, 2], Fl[:, 1], Fl[:, 2], Fl[:, 0]]); jj = np.concatenate([Fl[:, 1], Fl[:, 2], Fl[:, 0], Fl[:, 0], Fl[:, 1], Fl[:, 2]])
    Wm = coo_matrix((np.ones(len(ii)), (ii, jj)), shape=(len(P), len(P))).tocsr(); Wm.data[:] = 1
    deg = np.maximum(np.asarray(Wm.sum(1)).ravel(), 1)
    S = P.copy()
    for _ in range(8): S = 0.5 * S + 0.5 * (Wm @ S) / deg[:, None]
    Hc = ((S - P) * vn).sum(1)                                   # > 0: concave (neighbours stand above the vertex)
    # shared edge of each adjacent pair: the two common vertices
    A_ = Fl[ea]; B_ = Fl[eb]
    common = (A_[:, :, None] == B_[:, None, :]).any(2)           # (m,3) which verts of A_ are shared
    order = np.argsort(~common, axis=1, kind="stable"); sh = np.take_along_axis(A_, order[:, :2], 1)
    elen = np.linalg.norm(P[sh[:, 0]] - P[sh[:, 1]], axis=1)
    hc = np.maximum(Hc[sh].mean(1), 0)
    g = gmin + (1 - gmin) / (1 + (hc / h0) ** 2)
    w = elen * g
    G = maxflow.Graph[float](len(bi), len(w)); nodes = G.add_nodes(len(bi))
    G.add_edges(ea, eb, w, w)
    BIG = 1e6; rim = db > R - 0.35
    capA = np.where(ab, eps * ar, 0.0) + np.where(rim & ab, BIG, 0)      # source = A
    capB = np.where(~ab, eps * ar, 0.0) + np.where(rim & ~ab, BIG, 0)
    # fixed neighbours (designed features) count as a boundary too: a strip between the hair and a brow is not free
    ia = np.flatnonzero(region); fa2, fb2 = geo.adjacency(F[ia]); ga, gb = ia[fa2], ia[fb2]
    mix = fixed[ga] != fixed[gb]
    actf = np.where(fixed[ga[mix]], gb[mix], ga[mix]); fixf = np.where(fixed[ga[mix]], ga[mix], gb[mix])
    loc = -np.ones(len(F), np.int64); loc[idx[bi]] = np.arange(len(bi)); k_ = loc[actf]; okk = k_ >= 0
    if okk.any() and fixed_cost:
        fa_, ff_ = F[actf[okk]], F[fixf[okk]]
        com = (fa_[:, :, None] == ff_[:, None, :]).any(2); o_ = np.argsort(~com, axis=1, kind="stable"); shv = np.take_along_axis(fa_, o_[:, :2], 1)
        el_ = np.linalg.norm(V[shv[:, 0]] - V[shv[:, 1]], axis=1); sideA = (inA if fixed_side is None else fixed_side)[fixf[okk]]
        np.add.at(capA, k_[okk][sideA], el_[sideA]); np.add.at(capB, k_[okk][~sideA], el_[~sideA])
    if prior is not None:
        pr = prior[idx[bi]]; capA = capA + eps_prior * ar * np.maximum(pr, 0); capB = capB + eps_prior * ar * np.maximum(-pr, 0)
    G.add_grid_tedges(nodes, capA, capB)
    G.maxflow()
    newA = ~G.get_grid_segments(nodes)                           # False segment = source side = A
    changed = int((newA != ab).sum())
    # sub-triangle smoothing of the new line
    f = np.zeros(len(P)); wsum = np.zeros(len(P))
    for k in range(3):
        np.add.at(f, Fl[:, k], newA * ar); np.add.at(wsum, Fl[:, k], ar)
    f = f / np.maximum(wsum, 1e-12)
    lock = np.zeros(len(P), bool); lock[Fl[rim].ravel()] = True; f0 = f.copy()
    for _ in range(smooth_it):
        f = 0.5 * f + 0.5 * (Wm @ f) / deg; f[lock] = f0[lock]
    s = np.full(len(V), np.nan); s[vid] = f - 0.5
    # vertices shared with faces outside the band / fixed must not be cut through: only band faces have valid fields
    nf0 = len(F)
    inband = np.zeros(len(F), bool); inband[idx[bi]] = True
    Aout = inA.copy(); Aout[idx[bi]] = newA
    V2, F2, arr2, ncut = cut.split(V, F, s, [L, Aout, inband, region, fixed] + list(arrays) + ([prior] if prior is not None else []))
    L2, A2, inb2, region2, fixed2 = arr2[:5]; rest = arr2[5:]
    if prior is not None: rest = rest[:-1]
    # label by the field at the centroid for band faces
    s2 = np.full(len(V2), np.nan); s2[:len(V)] = s
    newv = np.arange(len(V), len(V2)); s2[newv] = 0.0
    fb_idx = np.flatnonzero(inb2); val = np.nanmean(s2[F2[fb_idx]], axis=1)
    A2[fb_idx] = val > 0
    log(f"    snap: band {len(bi):,} faces, min-cut moved {changed:,}, cut {ncut:,} faces")
    return V2, F2, L2, [region2, fixed2] + rest, A2
