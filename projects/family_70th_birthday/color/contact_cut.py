"""Family 70th round 11 (owner circles 2026-12-02: "still there are leaks, do how you do in blender").

Where two objects touch (hand | pocket, fist | T-shirt, buckle | belt, teeth | lips, brow | forehead, fringe | forehead,
neckline | neck, moustache | lip) the boundary was still traced from the texture: ragged.  Here each contact boundary is
decided ONCE by geometry, the way a modelled part has its edge where the modeller put it:

  cut      inside a window, between two colours A|B: faces within BAND mm (geodesic) of the current boundary are free;
           faces further away keep their colour (seeds).  A 2-label min-cut with edge cost = length x crease weight
           (concave valleys cheapest) puts the boundary on the best sculpted crease inside the band.  No texture vote.
  smooth   front-view outline smoothing of colour A against B on the faces the front camera sees (closing of CLOSE mm
           fills the gaps between strand tips, a gaussian of SIGMA mm then rounds the outline): fringe, moustache, neckline.

usage: python contact_cut.py in.npz out.npz
"""
import sys
import time
from pathlib import Path

import maxflow
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "scripts"))
sys.path.insert(0, str(H))
import meshops  # noqa: E402
import face_design as FD  # noqa: E402

NAMES = ["grandpa", "grandma", "dad", "girl", "mom", "boy"]
SKIN, BLACK, WHITE, LBLUE, SILVER, BROWN, RED, GOLD, TAN, PINK = range(10)
T_CONCAVE, T_CONVEX = np.deg2rad(12.0), np.deg2rad(30.0)
# (name, mode, person, box x0 x1 z0 z1, colour A, colour B, params)
CONTACTS = [
    # R24 measured: "cut" works where the sculpt has one clear crease (pockets, teeth); it made the buckle frame black,
    # the girl's thumb pink and left strand tips ragged, so those are designed from the sculpt's relief / outline
    ("grandpa pocket hand", "cut", 0, (-80, -60, 50, 70), SKIN, BLACK, dict(band=0.8)),
    ("boy pocket hand", "cut", 5, (48, 66, 34, 52), SKIN, TAN, dict(band=0.8)),
    # teeth: the geometry cut made the edges MORE ragged (circle fixtures r10-momboy-5/6/7 regressed) - teeth stay
    # the SAM crescent design
    # R25 measured: a plain relief threshold painted a skin stripe down the girl's T-shirt (a fold) and broke the
    # buckle frame; the brow zone reached mom's iris.  So: buckle = designed rectangle frame; fist = the ONE piece
    # standing > 1.5 mm proud that holds today's fist; brows exclude the eye drawing.
    # buckle box from pick.py on the circled render (corners -57.7/64.9 and -53.1/60.9)
    ("grandpa buckle", "buckle", 0, (-59.0, -51.8, 59.8, 66.0), SILVER, BLACK, dict(size=3.0, thr=0.45)),
    ("girl fist", "protrude", 3, (10, 28, 33, 47), SKIN, PINK, dict(size=6.0, thr=1.5, sigma=0.1)),
    ("mom brows", "relief", 4, (46, 70, 110.5, 117.5), BLACK, SKIN,
     dict(size=2.5, thr=0.18, twoway=True, sigma=0.08, grow=0.8, exclude_big=25.0)),
    # the sculpted brow is bigger than the paint (a raised skin ledge under each brow): grow the brow over its own
    # raised surface up to the concave crease where it meets the forehead
    ("mom brows", "creasegrow", 4, (46, 70, 110.5, 117.5), BLACK, SKIN, dict(dist=0.35, angle=12.0)),
    # the girl's thumb: one finger, painted pink; fill it from a seed, never across the sharp crease to the T-shirt
    # R28: a crease fill crossed into the shirt.  The thumb rests ON the shirt: pink faces within 2.4 mm of the thumb
    # that stand in front of the shirt surface (y < -13.0; shirt around it at -12.6 .. -11.8) are the thumb
    ("girl thumb", "infront", 3, (8, 20, 33, 40), SKIN, PINK, dict(seed=(13.3, -13.7, 36.5), radius=2.4, ymax=-13.0)),
    # the girl's right brow (owner circle R11): the sculpted brow arc was left skin and a sculpted hair-lock tip above
    # it was painted black, so hair seemed to run into the brow.  Art: a clean brow, no lock.  Lock tip -> skin, then
    # the brow DRAWN on its sculpted arc (points picked on the ridge), tapered ends (cap-bust recipe)
    # the girl's right brow (owner circle R11): a sculpted hair-lock tip was painted black down onto the brow and the
    # sculpted brow arc was left skin.  Art: a clean hairline and a separate brow.  DESIGNED in one go: hairline =
    # smooth curve fitted to the clean hair edge either side of the lock; above it hair, the brow band on its sculpted
    # arc (points picked on the ridge), everything else skin
    ("girl right brow", "hairbrow", 3, (0.6, 7.6, 65.6, 71.6), BLACK, SKIN,
     dict(points=[(0.90, 66.43), (3.97, 66.99), (6.03, 67.48), (8.66, 67.75)], half=0.36, taper=0.9,
          lock=(2.0, 6.2))),
    ("boy neckline", "smooth", 5, (34, 62, 58, 70), WHITE, SKIN, dict(close=0.3, sigma=0.5)),
    ("boy fringe", "smooth", 5, (30, 60, 82, 93), BLACK, SKIN, dict(close=0.8, sigma=0.25)),
    ("grandpa moustache", "smooth", 0, (-70, -48, 99, 108), SILVER, SKIN, dict(close=0.8, sigma=0.2)),
    # strand tips: skin in the grooves between them reads as a comb; one solid moustache (grow 0.25 mm over skin)
    ("grandpa moustache", "creasegrow", 0, (-70, -48, 99, 108), SILVER, SKIN, dict(dist=0.25, angle=180.0)),
]


def crease_weights(V, F, nrm, c, a, b, ev):
    elen = np.linalg.norm(V[ev[:, 0]] - V[ev[:, 1]], axis=1)
    th = np.arccos(np.clip((nrm[a] * nrm[b]).sum(1), -1, 1))
    concave = ((c[b] - c[a]) * nrm[a]).sum(1) > 0
    g = np.where(concave, np.exp(-th / T_CONCAVE), np.exp(-th / T_CONVEX))
    return elen * g + 1e-7


def do_cut(V, F, L, person, nrm, c, area, fa, fb, ev, p, box, A, B, band):
    x0, x1, z0, z1 = box
    sel = (person == p) & np.isin(L, [A, B]) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    ids = np.flatnonzero(sel)
    if len(ids) < 10:
        return 0.0, 0.0
    pos = -np.ones(len(F), np.int64); pos[ids] = np.arange(len(ids))
    e = sel[fa] & sel[fb]
    a, b, evv = fa[e], fb[e], ev[e]
    w = crease_weights(V, F, nrm, c, a, b, evv)
    d = np.linalg.norm(c[a] - c[b], axis=1) + 1e-6
    G = coo_matrix((np.r_[d, d], (np.r_[pos[a], pos[b]], np.r_[pos[b], pos[a]])), shape=(len(ids), len(ids))).tocsr()
    bd = np.unique(np.r_[a[L[a] != L[b]], b[L[a] != L[b]]])
    if not len(bd):
        return 0.0, 0.0
    dist = dijkstra(G, indices=pos[bd], min_only=True, limit=band)
    free = np.isfinite(dist) & (dist <= band)
    lab = L[ids]
    gr = maxflow.Graph[float](len(ids), len(w))
    nodes = gr.add_nodes(len(ids))
    gr.add_edges(pos[a], pos[b], w, w)
    BIG = 1e6
    tie = 0.02 * area[ids]
    src = np.where(~free & (lab == A), BIG, np.where(free & (lab == A), tie, 0.0))   # source = A
    snk = np.where(~free & (lab == B), BIG, np.where(free & (lab == B), tie, 0.0))
    gr.add_grid_tedges(nodes, src, snk)
    gr.maxflow()
    newA = ~gr.get_grid_segments(nodes)
    new = np.where(newA, A, B)
    ch = new != lab
    L[ids[ch]] = new[ch]
    return float(area[ids[ch & (new == A)]].sum()), float(area[ids[ch & (new == B)]].sum())


def do_smooth(V, F, L, person, c, area, scene, p, box, A, B, close, sigma):
    x0, x1, z0, z1 = box
    ppm = 40.0
    nc, nr = int((x1 - x0) * ppm), int((z1 - z0) * ppm)
    xs = x0 + (np.arange(nc) + 0.5) / ppm; zs = z1 - (np.arange(nr) + 0.5) / ppm
    XX, ZZ = np.meshgrid(xs, zs)
    org = np.stack([XX.ravel(), np.full(XX.size, -300.0), ZZ.ravel()], 1).astype(np.float32)
    hit = scene.run(org, np.tile(np.array([0, 1, 0], np.float32), (len(org), 1)), output=2)
    pid = hit["primID"].reshape(nr, nc)
    Y = np.where(pid >= 0, -300.0 + hit["tfar"].reshape(nr, nc), np.nan)
    ok = pid >= 0
    pc = np.where(ok, pid, 0)
    mine = ok & (person[pc] == p) & np.isin(L[pc], [A, B])
    mA = mine & (L[pc] == A)
    k = max(1, int(close * ppm))
    mA2 = ndi.binary_closing(mA, iterations=k) | mA
    mA2 = ndi.gaussian_filter(mA2.astype(np.float32), sigma * ppm) > 0.5
    want = np.where(mA2, A, B)
    if True:                                            # R11: the whole front shell, not only the visible faces
        want = np.where(mine, want, np.where(mA2, A, B))
        return shell_apply(L, person, c, area, Y, box, want, p, A, B)
    # one colour per visible face: majority of its pixels
    fid = pc[mine]; wv = want[mine]
    uf, inv = np.unique(fid, return_inverse=True)
    votes = np.zeros((len(uf), 2)); np.add.at(votes, (inv, (wv == A).astype(int)), 1)
    newl = np.where(votes[:, 1] > votes[:, 0], A, B)
    ch = newl != L[uf]
    L[uf[ch]] = newl[ch]
    return float(area[uf[ch & (newl == A)]].sum()), float(area[uf[ch & (newl == B)]].sum())


_E = None


def eye_mask(XX, ZZ):
    """the eye DRAWING (+0.3 mm) at front-grid points: never changed by a contact rule"""
    global _E
    if _E is None:
        E = np.load(H / "views" / "eye_cls.npy")
        _E = ndi.binary_dilation(E >= 1, iterations=12)
    r = ((125.0 - ZZ) * 40).astype(int); cl = ((XX + 90.0) * 40).astype(int)
    okk = (r >= 0) & (r < _E.shape[0]) & (cl >= 0) & (cl < _E.shape[1])
    out = np.zeros(XX.shape, bool); out[okk] = _E[r[okk], cl[okk]]
    return out


def _grid(scene, box, ppm=40.0):
    from face_geo import front_depth
    x0, x1, z0, z1 = box
    Y = front_depth(scene, x0, x1, z0, z1)
    nr, nc = Y.shape
    xs = x0 + (np.arange(nc) + 0.5) / ppm; zs = z1 - (np.arange(nr) + 0.5) / ppm
    XX, ZZ = np.meshgrid(xs, zs)
    org = np.stack([XX.ravel(), np.full(XX.size, -300.0), ZZ.ravel()], 1).astype(np.float32)
    pid = scene.run(org, np.tile(np.array([0, 1, 0], np.float32), (len(org), 1)), output=1)["primID"].reshape(nr, nc)
    return Y, XX, ZZ, pid


def shell_apply(L, person, c, area, Y, box, want, p, A, B, only_to=None, shell=1.0):
    """put a front-view design onto the whole front SHELL: every face of p (colour A or B) in the box lying within
    SHELL mm behind the visible surface at its own pixel takes the design's colour there (R11: visible-only painting
    left hidden walls in the old colour -> fragmented 3D edges)"""
    x0, x1, z0, z1 = box
    r = ((z1 - c[:, 2]) * 40).astype(int); q = ((c[:, 0] - x0) * 40).astype(int)
    inb = (person == p) & np.isin(L, [A, B]) & (r >= 0) & (r < Y.shape[0]) & (q >= 0) & (q < Y.shape[1])
    idx = np.flatnonzero(inb)
    gap = c[idx, 1] - Y[r[idx], q[idx]]
    XX = x0 + (q[idx] + 0.5) / 40; ZZ = z1 - (r[idx] + 0.5) / 40
    keep = (gap < shell) & ~np.isnan(gap) & ~eye_mask(XX, ZZ)
    idx = idx[keep]
    w = want[r[idx], q[idx]]
    if only_to is not None:
        idx, w = idx[w == only_to], w[w == only_to]
    ch = L[idx] != w
    L[idx[ch]] = w[ch]
    return float(area[idx[ch & (w == A)]].sum()), float(area[idx[ch & (w == B)]].sum())


def _apply(L, area, pc, sel, want, A, B):
    fid = pc[sel]; wv = want[sel]
    if not len(fid):
        return 0.0, 0.0
    uf, inv = np.unique(fid, return_inverse=True)
    votes = np.zeros((len(uf), 2)); np.add.at(votes, (inv, (wv == A).astype(int)), 1)
    newl = np.where(votes[:, 1] >= votes[:, 0], A, B)
    ch = newl != L[uf]
    L[uf[ch]] = newl[ch]
    return float(area[uf[ch & (newl == A)]].sum()), float(area[uf[ch & (newl == B)]].sum())


def do_buckle(V, F, L, person, c, area, scene, p, box, A, B, size, thr):
    """belt buckle as a DESIGNED part (R29: the buckle sits on a belt curving 4.4 mm across it and stands only ~0.3 mm
    proud, so depth thresholds fail).  The texture's silver ring is roughly right, only ragged: fit it.
      outer  = rounded rectangle around the largest silver piece seen from the front
      inner  = rectangle around the black opening that ring encloses
    silver = outer - inner; black = the belt.  Hidden plate walls under the outer rim become silver too."""
    Y, XX, ZZ, pid = _grid(scene, box)
    ok = pid >= 0; pc = np.where(ok, pid, 0)
    mine = ok & (person[pc] == p) & np.isin(L[pc], [A, B])
    S = mine & (L[pc] == A)
    lb, n = ndi.label(S)
    if not n:
        return 0.0, 0.0
    k = 1 + int(np.argmax(ndi.sum(S, lb, range(1, n + 1))))
    ring = lb == k
    rr, cc = np.nonzero(ring)
    outer = np.zeros_like(ring); outer[rr.min():rr.max() + 1, cc.min():cc.max() + 1] = True
    hole = ndi.binary_fill_holes(ndi.binary_closing(ring, iterations=6)) & ~ndi.binary_closing(ring, iterations=6)
    hl, nh = ndi.label(hole)
    inner = np.zeros_like(ring)
    if nh:
        kk = 1 + int(np.argmax(ndi.sum(hole, hl, range(1, nh + 1))))
        r2, c2 = np.nonzero(hl == kk)
        inner[r2.min():r2.max() + 1, c2.min():c2.max() + 1] = True
    def rounded(m, rad_mm):
        rad = max(1, int(rad_mm * 40))
        return ndi.binary_dilation(ndi.binary_erosion(m, iterations=rad), iterations=rad)
    silver = rounded(outer, 0.35) & ~rounded(inner, 0.12)
    want = np.where(silver, A, B)
    ga, gb = shell_apply(L, person, c, area, Y, box, want, p, A, B)
    x0, x1, z0, z1 = box
    print(f"    outer x {x0 + cc.min() / 40:.2f}..{x0 + cc.max() / 40:.2f} z {z1 - rr.max() / 40:.2f}..{z1 - rr.min() / 40:.2f}"
          f" ({outer.sum() / 1600:.1f} mm2), opening {inner.sum() / 1600:.1f} mm2")
    return ga, gb


def do_protrude(V, F, L, person, c, area, scene, p, box, A, B, size, thr, sigma):
    """an object resting on a garment (a fist on a T-shirt): the ONE piece standing > THR mm proud of the garment
    (front top-hat, disk SIZE mm) that holds most of today's A pixels; inside it -> A (one way), garment untouched."""
    from face_geo import tophat
    Y, XX, ZZ, pid = _grid(scene, box)
    hgt = np.where(np.isnan(Y), np.nanmin(-Y), -Y).astype(np.float32)
    T = tophat(hgt, size)
    ok = pid >= 0; pc = np.where(ok, pid, 0)
    mine = ok & (person[pc] == p) & np.isin(L[pc], [A, B])
    obj = mine & (T > thr)
    lb, n = ndi.label(obj)
    if not n:
        return 0.0, 0.0
    curA = mine & (L[pc] == A)
    hits = ndi.sum(curA, lb, range(1, n + 1))
    k = 1 + int(np.argmax(hits))
    obj = ndi.binary_fill_holes(lb == k)
    obj = ndi.gaussian_filter(obj.astype(np.float32), sigma * 40) > 0.5
    print(f"    object {obj.sum() / 1600:.1f} mm2 ({hits.max() / 1600:.1f} mm2 of it was already {A})")
    want = np.where(obj, A, B)
    return shell_apply(L, person, c, area, Y, box, want, p, A, B, only_to=A)


def _concave_ok(V, nrm, c, a, b, angle):
    th = np.degrees(np.arccos(np.clip((nrm[a] * nrm[b]).sum(1), -1, 1)))
    concave = ((c[b] - c[a]) * nrm[a]).sum(1) > 0
    return ~(concave & (th > angle))          # an edge may be crossed unless it is a concave crease sharper than angle


def do_creasegrow(V, F, L, person, nrm, c, area, fa, fb, p, box, A, B, dist, angle):
    """grow colour A over B from today's A faces, up to DIST mm (geodesic), never across a concave crease sharper than
    ANGLE degrees (the junction of a raised feature with its base): A then covers its whole sculpted feature"""
    x0, x1, z0, z1 = box
    sel = (person == p) & np.isin(L, [A, B]) & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
    E = np.load(H / "views" / "eye_cls.npy")
    Ed = ndi.binary_dilation(E >= 1, iterations=12)
    r = ((125.0 - c[:, 2]) * 40).astype(int); cl = ((c[:, 0] + 90.0) * 40).astype(int)
    okk = sel & (r >= 0) & (r < E.shape[0]) & (cl >= 0) & (cl < E.shape[1])
    eyef = np.zeros(len(F), bool); eyef[okk] = Ed[r[okk], cl[okk]]
    sel &= ~eyef
    ids = np.flatnonzero(sel); pos = -np.ones(len(F), np.int64); pos[ids] = np.arange(len(ids))
    e = sel[fa] & sel[fb]
    a, b = fa[e], fb[e]
    okc = _concave_ok(V, nrm, c, a, b, angle) & _concave_ok(V, nrm, c, b, a, angle)
    a, b = a[okc], b[okc]
    d = np.linalg.norm(c[a] - c[b], axis=1) + 1e-6
    G = coo_matrix((np.r_[d, d], (np.r_[pos[a], pos[b]], np.r_[pos[b], pos[a]])), shape=(len(ids), len(ids))).tocsr()
    src = pos[ids[L[ids] == A]]
    if not len(src):
        return 0.0, 0.0
    dd = dijkstra(G, indices=src, min_only=True, limit=dist)
    grow = ids[np.isfinite(dd) & (L[ids] == B)]
    L[grow] = A
    return float(area[grow].sum()), 0.0


def do_creasefill(V, F, L, person, nrm, c, area, fa, fb, p, box, A, B, seed, radius, angle):
    """recolour one sculpted part painted B (a thumb) to A: flood from SEED over B faces within RADIUS mm, never across
    a concave crease sharper than ANGLE (where the part rests on the garment)"""
    seed = np.asarray(seed, float)
    sel = (person == p) & (L == B) & (np.linalg.norm(c - seed, axis=1) < radius)
    ids = np.flatnonzero(sel); pos = -np.ones(len(F), np.int64); pos[ids] = np.arange(len(ids))
    e = sel[fa] & sel[fb]
    a, b = fa[e], fb[e]
    okc = _concave_ok(V, nrm, c, a, b, angle) & _concave_ok(V, nrm, c, b, a, angle)
    a, b = a[okc], b[okc]
    from scipy.sparse.csgraph import connected_components
    n, cc = connected_components(coo_matrix((np.ones(len(a)), (pos[a], pos[b])), shape=(len(ids), len(ids))),
                                 directed=False)
    s0 = ids[np.argmin(np.linalg.norm(c[ids] - seed, axis=1))]
    part = ids[cc == cc[pos[s0]]]
    L[part] = A
    return float(area[part].sum()), 0.0


def do_curve(L, person, c, area, scene, p, box, A, B, points, half, taper):
    """a DESIGNED stroke (a brow): quadratic centre line through the picked ridge points, half-thickness HALF mm,
    ends tapered over TAPER mm; visible faces of p inside it -> A (nothing removed outside)"""
    Y, XX, ZZ, pid = _grid(scene, box)
    pts = np.asarray(points, float)
    cz = np.polyfit(pts[:, 0], pts[:, 1], 2)
    xa, xb = pts[:, 0].min(), pts[:, 0].max()
    th = half * np.sqrt(np.clip(np.minimum(XX - xa, xb - XX) / taper, 0, 1))
    band = (XX > xa) & (XX < xb) & (np.abs(ZZ - np.polyval(cz, XX)) < th)
    band = ndi.gaussian_filter(band.astype(np.float32), 0.05 * 40) > 0.5
    ok = pid >= 0; pc = np.where(ok, pid, 0)
    mine = ok & (person[pc] == p) & ~eye_mask(XX, ZZ)
    sel = mine & band & (L[pc] != A)
    uf = np.unique(pc[sel])
    L[uf] = A
    return float(area[uf].sum()), 0.0


def do_hairbrow(L, person, c, area, scene, p, box, A, B, points, half, taper, lock):
    Y, XX, ZZ, pid = _grid(scene, box)
    ok = pid >= 0; pc = np.where(ok, pid, 0)
    mine = ok & (person[pc] == p) & np.isin(L[pc], [A, B]) & ~eye_mask(XX, ZZ)
    bk = mine & (L[pc] == A)
    top_run = np.cumprod(bk[::-1][::-1], axis=0).astype(bool)          # black contiguous from the top row down
    xs, zs = XX[0], ZZ[:, 0]
    cols = np.flatnonzero(top_run[0])
    low = np.array([zs[np.flatnonzero(top_run[:, k])].min() for k in cols])
    xc = xs[cols]
    use = (xc < lock[0]) | (xc > lock[1])
    if use.sum() < 10:
        return 0.0, 0.0
    # outside the lock: the real hair edge (smoothed along x); across the lock: a straight edge joining the two sides
    edge = np.full(len(xs), np.nan)
    edge[cols] = low
    sm = ndi.gaussian_filter1d(np.where(np.isnan(edge), np.nanmedian(edge), edge), 0.15 * 40)
    left = np.nanmedian(edge[(xs > lock[0] - 0.4) & (xs <= lock[0])])
    right = np.nanmedian(edge[(xs >= lock[1]) & (xs < lock[1] + 0.4)])
    gap = (xs > lock[0]) & (xs < lock[1])
    curve = np.where(gap, left + (right - left) * (xs - lock[0]) / (lock[1] - lock[0]), sm)
    curve = np.where(np.isnan(edge) & ~gap, np.inf, curve)
    hair = ZZ >= curve[None, :]
    ch = None
    pts = np.asarray(points, float)
    cz = np.polyfit(pts[:, 0], pts[:, 1], 2)
    xa, xb = pts[:, 0].min(), pts[:, 0].max()
    th = half * np.sqrt(np.clip(np.minimum(XX - xa, xb - XX) / taper, 0, 1))
    brow = (XX > xa) & (XX < xb) & (np.abs(ZZ - np.polyval(cz, XX)) < th)
    want_b = ndi.gaussian_filter((hair | brow).astype(np.float32), 0.06 * 40) > 0.5
    want = np.where(want_b, A, B)
    # R11 fixtures r10-girl-2/3: painting only the faces the camera sees left the hidden walls behind them in the old
    # colour (fragmented 3D edges).  The design goes onto the whole front shell: every face of p in the box within
    # SHELL mm behind the visible surface at its own pixel
    r = ((box[3] - c[:, 2]) * 40).astype(int); q = ((c[:, 0] - box[0]) * 40).astype(int)
    inb = (person == p) & np.isin(L, [A, B]) & (r >= 0) & (r < Y.shape[0]) & (q >= 0) & (q < Y.shape[1])
    idx = np.flatnonzero(inb)
    gap = c[idx, 1] - Y[r[idx], q[idx]]
    em = eye_mask(XX, ZZ)
    idx = idx[(gap < 1.0) & ~em[r[idx], q[idx]] & ~np.isnan(gap)]
    wsh = want[r[idx], q[idx]]
    chs = idx[L[idx] != wsh]
    L[chs] = wsh[L[idx] != wsh]
    print(f"    shell faces set: {len(chs)}")
    print(f"    hairline: left edge z {left:.2f} at x {lock[0]}, right edge z {right:.2f} at x {lock[1]}, straight between")
    return _apply(L, area, pc, mine, want, A, B)


def do_refit(L, person, c, area, scene, p, box, A, B, kind, exclude_big=25.0):
    """grow first (contacts.py) to find the SCULPTED extent, then REFIT it as a designed shape (R12: grown edges copy
    every tooth bump and brow hair -> ragged).  kind "brow": cubic centre line + quadratic thickness, tapered ends
    (face_geo.refit_brow, the cap-bust recipe); kind "teeth": one crescent pinned at the mouth corners.  Two-way on the
    front shell: A inside the designed shape, B outside it (only faces now A or B; eye drawing never touched)."""
    from face_geo import refit_brow
    Y, XX, ZZ, pid = _grid(scene, box)
    ok = pid >= 0; pc = np.where(ok, pid, 0)
    mine = ok & (person[pc] == p) & np.isin(L[pc], [A, B]) & ~eye_mask(XX, ZZ)
    m = mine & (L[pc] == A)
    lb, n = ndi.label(m)
    if not n:
        return 0.0, 0.0
    sz = ndi.sum(m, lb, range(1, n + 1)) / 1600.0
    keep = [k + 1 for k in range(n) if sz[k] >= 0.3 and (exclude_big is None or sz[k] <= exclude_big)]
    if not keep:
        return 0.0, 0.0
    m = np.isin(lb, keep)
    if kind == "brow":
        des = refit_brow(m, XX, ZZ, mine)
    else:
        cols = np.flatnonzero(m.any(0))
        if len(cols) < 20:
            return 0.0, 0.0
        topr = np.array([np.flatnonzero(m[:, k]).min() for k in cols]); botr = np.array([np.flatnonzero(m[:, k]).max() for k in cols])
        cl_, cr_ = cols.min(), cols.max()
        mid_l = (topr[0] + botr[0]) / 2; mid_r = (topr[-1] + botr[-1]) / 2
        xt = np.r_[cl_, cols, cr_]; w_ = np.r_[50, np.ones(len(cols)), 50]
        cu = np.polyfit(xt, np.r_[mid_l, topr, mid_r], 4, w=w_); cb = np.polyfit(xt, np.r_[mid_l, botr, mid_r], 4, w=w_)
        RR, CC_ = np.mgrid[0:m.shape[0], 0:m.shape[1]]
        des = (CC_ > cl_) & (CC_ < cr_) & (RR > np.polyval(cu, CC_)) & (RR < np.polyval(cb, CC_))
    des = ndi.gaussian_filter(des.astype(np.float32), 0.04 * 40) > 0.5
    big = mine & (L[pc] == A) & ~np.isin(lb, keep)              # hair etc. stays as it is
    want = np.where(des, A, np.where(big, A, B))
    print(f"    refit {kind}: {m.sum() / 1600:.2f} mm2 grown -> {des.sum() / 1600:.2f} mm2 designed")
    return shell_apply(L, person, c, area, Y, box, want, p, A, B)


def do_hemline(L, person, c, area, scene, p, box, A, B, deg=4, below=True):
    """a garment edge as a DESIGNED smooth curve (the boy's T-shirt neckline, R12): per front-view column, the top of the
    garment colour A that rises from the bottom of the box; median-filtered, then a polynomial fitted across the
    neckline.  A below the curve, B above, on the front shell (two-way, only faces now A or B of person p)."""
    Y, XX, ZZ, pid = _grid(scene, box)
    ok = pid >= 0; pc = np.where(ok, pid, 0)
    mine = ok & (person[pc] == p) & np.isin(L[pc], [A, B])
    a = mine & (L[pc] == A)
    run = np.cumprod(a[::-1], axis=0)[::-1].astype(bool)          # A contiguous from the bottom row up
    xs, zs = XX[0], ZZ[:, 0]
    cols = np.flatnonzero(run[-1] & mine.any(0))
    if len(cols) < 20:
        return 0.0, 0.0
    top = np.array([zs[np.flatnonzero(run[:, k])].max() for k in cols])
    top = ndi.median_filter(top, size=25)
    cf = np.polyfit(xs[cols], top, deg)
    x0c, x1c = xs[cols].min(), xs[cols].max()
    curve = np.polyval(cf, np.clip(xs, x0c, x1c))
    inside = (XX >= x0c) & (XX <= x1c)
    want = np.where(inside & (ZZ <= curve[None, :]), A, np.where(inside, B, -1))
    want = np.where(want < 0, np.where(L[pc] == A, A, B), want)
    print(f"    hemline over x {x0c:.1f}..{x1c:.1f}, z {curve.min():.2f}..{curve.max():.2f}")
    return shell_apply(L, person, c, area, Y, box, want, p, A, B)


def do_relief(V, F, L, person, c, area, scene, p, box, A, B, size, thr, twoway, sigma, grow, exclude_big):
    """an object is what stands proud of its base (front top-hat with a disk of SIZE mm > THR mm): buckle frame +
    prong, a fist on a T-shirt, a sculpted brow arc.  Visible faces take A inside the smoothed object, B outside
    (TWOWAY), or only B -> A (one way).  GROW limits the object to within GROW mm of today's A (brows: not wrinkles);
    EXCLUDE_BIG keeps A pieces larger than that many mm2 (hair) out of the change."""
    from face_geo import tophat, front_depth
    x0, x1, z0, z1 = box
    ppm = 40.0
    Y = front_depth(scene, x0, x1, z0, z1)
    hgt = np.where(np.isnan(Y), np.nanmin(-Y), -Y).astype(np.float32)
    T = tophat(hgt, size)
    nr, nc = Y.shape
    xs = x0 + (np.arange(nc) + 0.5) / ppm; zs = z1 - (np.arange(nr) + 0.5) / ppm
    XX, ZZ = np.meshgrid(xs, zs)
    org = np.stack([XX.ravel(), np.full(XX.size, -300.0), ZZ.ravel()], 1).astype(np.float32)
    pid = scene.run(org, np.tile(np.array([0, 1, 0], np.float32), (len(org), 1)), output=1)["primID"].reshape(nr, nc)
    ok = pid >= 0
    pc = np.where(ok, pid, 0)
    mine = ok & (person[pc] == p) & np.isin(L[pc], [A, B]) & ~eye_mask(XX, ZZ)
    curA = mine & (L[pc] == A)
    big = np.zeros_like(curA)
    if exclude_big:
        lb, n = ndi.label(curA)
        if n:
            sz = ndi.sum(curA, lb, range(1, n + 1)) / ppm ** 2
            big = np.isin(lb, 1 + np.flatnonzero(sz > exclude_big))
    obj = mine & (T > thr)
    if grow is not None:
        obj &= ndi.binary_dilation(curA & ~big, iterations=max(1, int(grow * ppm)))
    obj = ndi.binary_fill_holes(ndi.binary_closing(obj, iterations=2)) if not twoway else ndi.binary_closing(obj, iterations=2)
    obj = ndi.gaussian_filter(obj.astype(np.float32), sigma * ppm) > 0.5
    want = np.where(obj, A, B)
    change = mine & ~big & (want != L[pc])
    if not twoway:
        change &= want == A
    fid = pc[change]; wv = want[change]
    if not len(fid):
        return 0.0, 0.0
    uf, inv = np.unique(fid, return_inverse=True)
    votes = np.zeros((len(uf), 2)); np.add.at(votes, (inv, (wv == A).astype(int)), 1)
    newl = np.where(votes[:, 1] >= votes[:, 0], A, B)
    L[uf] = newl
    return float(area[uf[newl == A]].sum()), float(area[uf[newl == B]].sum())


def main():
    src, dst = sys.argv[1], sys.argv[2]
    t0 = time.time()
    z = np.load(src)
    V, F = np.asarray(z["v"], float), np.asarray(z["f"], np.int64)
    L = np.asarray(z["l"]).astype(int); par = np.asarray(z["parent"])
    person = np.load(H / "person.npy").astype(int)[par]
    nrm, area = meshops.face_normals_areas(V, F)
    c = V[F].mean(1)
    fa, fb, ev = meshops.face_adjacency(F, len(V))
    from embreex import rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    scene = rtcs.EmbreeScene(); TriangleMesh(scene, V[F].astype(np.float32))
    for name, mode, p, box, A, B, prm in CONTACTS:
        if mode == "cut":
            ga, gb = do_cut(V, F, L, person, nrm, c, area, fa, fb, ev, p, box, A, B, prm["band"])
        elif mode == "relief":
            ga, gb = do_relief(V, F, L, person, c, area, scene, p, box, A, B, **prm)
        elif mode == "creasegrow":
            ga, gb = do_creasegrow(V, F, L, person, nrm, c, area, fa, fb, p, box, A, B, **prm)
        elif mode == "creasefill":
            ga, gb = do_creasefill(V, F, L, person, nrm, c, area, fa, fb, p, box, A, B, **prm)
        elif mode == "brush":
            m = np.zeros(len(F), bool)
            for pt in prm["points"]:
                m |= np.linalg.norm(c - np.asarray(pt, float), axis=1) < prm["radius"]
            m &= (person == p) & (L == B)
            L[m] = A; ga, gb = float(area[m].sum()), 0.0
        elif mode == "curve":
            ga, gb = do_curve(L, person, c, area, scene, p, box, A, B, **prm)
        elif mode == "hairbrow":
            ga, gb = do_hairbrow(L, person, c, area, scene, p, box, A, B, **prm)
        elif mode == "infront":
            sd = np.asarray(prm["seed"], float)
            m = (person == p) & (L == B) & (np.linalg.norm(c - sd, axis=1) < prm["radius"]) & (c[:, 1] < prm["ymax"])
            L[m] = A; ga, gb = float(area[m].sum()), 0.0
        elif mode == "buckle":
            ga, gb = do_buckle(V, F, L, person, c, area, scene, p, box, A, B, **prm)
        elif mode == "protrude":
            ga, gb = do_protrude(V, F, L, person, c, area, scene, p, box, A, B, **prm)
        else:
            ga, gb = do_smooth(V, F, L, person, c, area, scene, p, box, A, B, prm["close"], prm["sigma"])
        print(f"{name:22s} {mode:6s}: +{ga:6.2f} mm2 to colour {A}, +{gb:6.2f} mm2 to colour {B}", flush=True)
    np.savez(dst, v=V, f=F.astype(np.int32), l=L.astype(np.uint8), parent=par)
    print("wrote", dst, f"({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
