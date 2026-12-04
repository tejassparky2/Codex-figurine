"""Small numpy-only mesh helpers (no trimesh in the pipeline proper; see CLAUDE.md).

Faces are (M,3) int arrays into (N,3) float vertices.  Nothing here welds,
reorders or drops anything.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components


def face_normals_areas(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a, 1e-30)[:, None], 0.5 * a


def unique_edges(F, nv):
    """(edges (E,2) sorted, per-face edge index (M,3), use count per edge)."""
    e = np.sort(np.stack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), axis=2)
    key = e[..., 0].astype(np.int64) * (nv + 1) + e[..., 1]
    uk, inv, cnt = np.unique(key.ravel(), return_inverse=True, return_counts=True)
    edges = np.stack([uk // (nv + 1), uk % (nv + 1)], 1)
    return edges, inv.reshape(len(F), 3), cnt


def face_adjacency(F, nv):
    """Pairs of faces sharing a manifold edge, and that edge's vertex pair."""
    edges, fe, cnt = unique_edges(F, nv)
    flat = fe.ravel()
    fid = np.repeat(np.arange(len(F)), 3)
    order = np.argsort(flat, kind="stable")
    flat, fid = flat[order], fid[order]
    start = np.r_[0, np.flatnonzero(np.diff(flat)) + 1]
    two = cnt[flat[start]] == 2
    s = start[two]
    return fid[s], fid[s + 1], edges[flat[s]]


def open_edge_count(F, nv):
    _, _, cnt = unique_edges(F, nv)
    return int((cnt != 2).sum())


def body_count(F, nv):
    e = np.r_[F[:, [0, 1]], F[:, [1, 2]]]
    g = coo_matrix((np.ones(len(e), bool), (e[:, 0], e[:, 1])), shape=(nv, nv))
    n, lab = connected_components(g, directed=False)
    return int(len(np.unique(lab[np.unique(F)])))


# --------------------------------------------------------------------------
# Shared since the 2026-12-02 consolidation.  meshutil.py (P1/P2 tools), glb_check.py,
# pipeline/intake.py and print_gate.py delegate here; the per-job prep_glb.py / repair.py /
# orient.py copies under projects/ are frozen history (scripts/intake.py + scripts/mesh_fix.py
# replace them).
# --------------------------------------------------------------------------
def face_normals(V, F):
    return face_normals_areas(V, F)[0]


def face_areas(V, F):
    return face_normals_areas(V, F)[1]


def face_centroids(V, F):
    return V[F].mean(axis=1)


def weld(V, F, decimals=5, attrs=()):
    """Merge vertices equal after rounding to `decimals`.  Nothing is dropped or reordered in F.

    -> (welded V, F on the welded vertices, inv (old vertex -> new), [attr[first] ...]).
    The representative of a group is its first vertex; groups are in sorted order (what
    np.unique(np.round(V, decimals), axis=0) gives), done with an integer lexsort that stays
    small in memory on 15 M vertices.
    """
    V = np.asarray(V)
    if len(V) == 0:
        return V, np.asarray(F), np.zeros(0, np.int64), [a for a in attrs]
    q = np.rint(V.astype(np.float64) * 10.0 ** decimals).astype(np.int64)
    order = np.lexsort((q[:, 2], q[:, 1], q[:, 0]))
    qs = q[order]
    new = np.r_[True, (np.diff(qs, axis=0) != 0).any(1)]
    inv = np.empty(len(V), np.int64)
    inv[order] = np.cumsum(new) - 1
    first = order[new]
    return V[first], inv[np.asarray(F)], inv, [np.asarray(a)[first] for a in attrs]


def slicer_weld(vertices, faces):
    """Gate vertex IDs at 0.1 micrometre precision and faces collapsed by the weld."""
    _, ids = np.unique(np.round(np.asarray(vertices, np.float64), 4), axis=0, return_inverse=True)
    ids = ids.ravel()
    a, b, c = ids[faces].T
    return ids, (a == b) | (b == c) | (c == a)

def drop_degenerate(F):
    """-> (faces with three different vertices, how many were dropped)."""
    keep = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    return F[keep], int((~keep).sum())


def topology(F, nv):
    """Edge-count topology of an already welded mesh."""
    if len(F) == 0:
        return {"open_edges": 0, "non_manifold_edges": 0, "bodies": 0}
    _, _, cnt = unique_edges(np.asarray(F, np.int64), nv)
    return {"open_edges": int((cnt == 1).sum()), "non_manifold_edges": int((cnt > 2).sum()),
            "bodies": body_count(F, nv)}


def face_pairs(F):
    """(K,2) consecutive face pairs on EVERY shared edge (a non-manifold edge with three faces
    gives two pairs).  face_adjacency() above is the manifold-only variant with the edge."""
    m = len(F)
    if m == 0:
        return np.zeros((0, 2), dtype=np.int64)
    e = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1)
    fid = np.tile(np.arange(m, dtype=np.int64), 3)
    order = np.lexsort((e[:, 1], e[:, 0]))
    e, fid = e[order], fid[order]
    idx = np.flatnonzero(np.all(e[1:] == e[:-1], axis=1))
    return np.stack([fid[idx], fid[idx + 1]], axis=1)


def _half_edges(F):
    he = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    _, inv, cnt = np.unique(np.sort(he, axis=1), axis=0, return_inverse=True, return_counts=True)
    return he, inv.ravel(), cnt


def _simple_cycles(out):
    """Boundary half-edges {a: [b, ...]} -> simple loops.  A vertex shared by two holes (a bow-tie)
    has two outgoing edges; the per-job repair.py kept only the first and tangled such loops
    (selftest_consolidate: a 5.9 mm3 dent on a 1000 mm3 box).  Here a walk is cut into a loop every
    time it returns to a vertex it already holds."""
    loops = []
    for st in list(out):
        while out[st]:
            path, pos, cur = [st], {st: 0}, st
            while out[cur]:
                n = out[cur].pop()
                if n in pos:
                    i = pos[n]
                    loops.append(path[i:])
                    for x in path[i + 1:]:
                        del pos[x]
                    path, cur = path[:i + 1], n
                    if i == 0:
                        break
                else:
                    pos[n] = len(path)
                    path.append(n)
                    cur = n
    return loops


def close_pinholes(V, F, rounds=8, log=None):
    """Close small holes of a welded mesh: cut the faces on every non-manifold edge, fan-fill
    every boundary loop, repeat; a defect that survives a round gets a one-ring-wider cut.
    The method of the per-job repair.py (17 identical copies; it closed the barista and the garland
    couple), with bow-tie boundaries traced correctly.  Vertices are unchanged.  -> (F, report dict)."""
    F = np.asarray(F, np.int64)
    V = np.asarray(V, np.float64)
    n0 = len(F)
    before = topology(F, len(V))
    filled = 0
    for rnd in range(rounds):
        for _ in range(6):
            he, inv, cnt = _half_edges(F)
            bad = cnt[inv] > 2
            if not bad.any():
                break
            F = np.delete(F, np.unique(np.flatnonzero(bad) % len(F)), axis=0)
        for _ in range(8):
            he, inv, cnt = _half_edges(F)
            bnd = he[cnt[inv] == 1]
            if not len(bnd):
                break
            out = {}
            for a, b in bnd.tolist():
                out.setdefault(a, []).append(b)
            new = []
            for loop in _simple_cycles(out):
                if len(loop) >= 3:
                    P = V[loop]
                    k = int(np.argmin(((P - P.mean(0)) ** 2).sum(1)))
                    L = loop[k:] + loop[:k]
                    for i in range(1, len(L) - 1):      # a filling face runs opposite to the boundary
                        new.append([L[0], L[i + 1], L[i]])
            if not new:
                break
            filled += len(new)
            F = np.vstack([F, np.array(new, np.int64)])
        _, keep = np.unique(np.sort(F, axis=1), axis=0, return_index=True)
        F = F[np.sort(keep)]
        t = topology(F, len(V))
        if log:
            log(f"  close_pinholes round {rnd}: {t}")
        if t["open_edges"] == 0 and t["non_manifold_edges"] == 0:
            break
        he, inv, cnt = _half_edges(F)
        badv = np.unique(he[cnt[inv] != 2])
        touch = np.zeros(len(F), bool)
        for _ in range(rnd + 1):
            touch = np.isin(F, badv).any(1)
            badv = np.unique(F[touch])
        F = F[~touch]
    after = topology(F, len(V))
    return F, {"faces_in": n0, "faces_out": int(len(F)), "fill_faces": int(filled), "before": before, "after": after}


def orient_outward(V, F):
    """Consistent winding per connected body, then each body turned so its signed volume is
    positive.  Edge counts cannot see a flipped face; a boolean or a slicer can.
    Vectorised (parity = connected components of the double cover).
    -> (F, {"flipped": n, "bodies": n, "non_orientable": n bodies})."""
    F = np.asarray(F, np.int64).copy()
    nf = len(F)
    if nf == 0:
        return F, {"flipped": 0, "bodies": 0, "non_orientable": 0}
    he = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    fid = np.tile(np.arange(nf), 3)
    fwd = he[:, 0] < he[:, 1]
    key = np.sort(he, axis=1)
    order = np.lexsort((key[:, 1], key[:, 0]))
    ks = key[order]
    same = np.all(ks[1:] == ks[:-1], axis=1)
    a, b = order[:-1][same], order[1:][same]
    fa, fb = fid[a], fid[b]
    inc = fwd[a] == fwd[b]                       # same direction on the shared edge: one is flipped
    # double cover: node (face, parity); an edge keeps parity when consistent, swaps it when not
    r = np.concatenate([fa, fa + nf])
    c = np.concatenate([np.where(inc, fb + nf, fb), np.where(inc, fb, fb + nf)])
    _, lab2 = connected_components(coo_matrix((np.ones(len(r), bool), (r, c)), shape=(2 * nf, 2 * nf)),
                                   directed=False)
    nb, body = connected_components(coo_matrix((np.ones(len(fa), bool), (fa, fb)), shape=(nf, nf)),
                                    directed=False)
    seed = np.full(nb, -1, np.int64)
    seed[body[::-1]] = np.arange(nf)[::-1]       # first face of each body
    flip = lab2[:nf] != lab2[seed[body]]
    non_orientable = int(len(np.unique(body[lab2[:nf] == lab2[nf:]])))
    F[flip] = F[flip][:, ::-1]
    P = np.asarray(V, np.float64)[F]
    vol6 = np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2]))
    neg = np.bincount(body, weights=vol6, minlength=nb) < 0
    inward = neg[body]
    F[inward] = F[inward][:, ::-1]
    return F, {"flipped": int((flip ^ inward).sum()), "bodies": int(nb), "non_orientable": non_orientable}
