"""Mask of the faces the small-parts stage decided, for later boundary passes (combine, 2026-12-05).

Codex's crease_cut.py moves skin|black and gold|other boundaries onto sculpt creases. Run after small_parts.py it
re-cut the watch rim (r5.S6 gold 88 % -> 65 %) and the left necklace (r6.B5 clean -> 2 fragments). This writes a
per-face boolean .npy for crease_cut.py --protect. Only the crease cut reads it: the npz `protect` array is not
changed, so autocheck still sees these faces.

--mode edge (default since the ChatGPT review, 2026-12-05):
  1. changed  = faces of POST whose label differs from the nearest face of PRE (as before);
  2. decided  = changed + every SMALL same-label component (mesh-edge connected, area <= --comp-max-mm2) that holds a
                changed face: the part of a feature that was already right (watch rim, bangle, earring) is locked too,
                not only the faces the painter flipped;
  3. grow     = --grow mm along mesh edges only (Dijkstra over the vertex graph), so the lock never jumps a gap
                to a surface that merely touches (a hand resting on the dress, an arm against the body).
--mode centroid: the old rule (changed faces + straight-line centroid ball of --grow mm), kept for A/B.

usage: sp_protect.py PRE.npz POST.npz OUT.npy [--grow 0.6] [--mode edge|centroid] [--comp-max-mm2 60] [--or other.npy]
"""
import argparse
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra


def face_adjacency(F):
    """Pairs of faces sharing an edge (consecutive faces on one edge: chains cover non-manifold fans)."""
    nf = len(F)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64)
    e.sort(1)
    fid = np.tile(np.arange(nf), 3)
    key = e[:, 0] * (int(F.max()) + 1) + e[:, 1]
    o = np.argsort(key, kind="stable"); key, fid = key[o], fid[o]
    same = key[1:] == key[:-1]
    return fid[:-1][same], fid[1:][same]


def edge_mask(V, F, L, changed, grow, comp_max):
    nf = len(F)
    a, b = face_adjacency(F)
    P = V[F]; C = P.mean(1)
    area = 0.5 * np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    # 2. small same-label components that hold a changed face
    s = L[a] == L[b]
    G = coo_matrix((np.ones(int(s.sum())), (a[s], b[s])), shape=(nf, nf)).tocsr()
    nc, comp = connected_components(G, directed=False)
    carea = np.bincount(comp, weights=area, minlength=nc)
    hit = np.unique(comp[changed])
    small = hit[carea[hit] <= comp_max]
    insmall = np.isin(comp, small)
    decided = changed | insmall
    stats = {"components_hit": int(len(hit)), "small_locked": int(len(small)),
             "locked_extra_faces": int((insmall & ~changed).sum()),
             "biggest_skipped_mm2": [round(float(x), 1) for x in sorted(carea[np.setdiff1d(hit, small)])[-3:]]}
    m = decided.copy()
    # 3. grow along mesh edges only: Dijkstra over the vertex graph (edge lengths), a face is locked when one of its
    #    vertices is within `grow` of a decided face (centroid-to-centroid paths ran ~1.4x long: 0.6 mm reached 0.42)
    if grow > 0 and decided.any():
        e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).astype(np.int64)
        e.sort(1); e = np.unique(e, axis=0)
        nv = len(V)
        w = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1) + 1e-9
        Gw = coo_matrix((w, (e[:, 0], e[:, 1])), shape=(nv, nv)).tocsr()
        dv = dijkstra(Gw, directed=False, indices=np.unique(F[decided]), min_only=True, limit=grow)
        m |= np.isfinite(dv)[F].any(1)
    return decided, m, stats


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("pre"); ap.add_argument("post"); ap.add_argument("out")
    ap.add_argument("--grow", type=float, default=0.6)
    ap.add_argument("--mode", choices=("edge", "centroid"), default="edge")
    ap.add_argument("--comp-max-mm2", type=float, default=60.0)
    ap.add_argument("--or", dest="other")
    a = ap.parse_args(argv)
    A, B = np.load(a.pre), np.load(a.post)
    ca = A["v"][A["f"]].mean(1); cb = B["v"][B["f"]].mean(1)
    _, j = cKDTree(ca).query(cb, workers=-1)
    changed = B["l"] != A["l"][j]
    stats = {}
    if a.mode == "centroid":
        m = changed.copy()
        if changed.any() and a.grow > 0:
            near = cKDTree(cb[changed]).query(cb, distance_upper_bound=a.grow, workers=-1)[0]
            m |= np.isfinite(near)
    else:
        _, m, stats = edge_mask(B["v"], B["f"].astype(np.int64), B["l"], changed, a.grow, a.comp_max_mm2)
    if a.other:
        o = np.load(a.other).astype(bool)
        assert len(o) == len(m), "masks must have the same face order"
        m |= o
    np.save(a.out, m)
    print(f"{a.post}: {int(changed.sum()):,} faces changed by small parts, {int(m.sum()):,} protected "
          f"(mode {a.mode}, grow {a.grow} mm{', OR ' + a.other if a.other else ''}) {stats}")


if __name__ == "__main__":
    main()
