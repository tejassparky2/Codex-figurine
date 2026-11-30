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
    g = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv))
    n, lab = connected_components(g, directed=False)
    return int(len(np.unique(lab[np.unique(F)])))
