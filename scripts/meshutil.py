"""Mesh utilities: normalisation, adjacency, topology checks, label filters.

Deliberately free of any mesh library.  Two reasons: the pipeline needs
`process=False` semantics everywhere (re-welding vertices invents
non-watertightness, and can cause it), and the label-map operations below have
no equivalent in a general library anyway.

Since the 2026-12-02 consolidation the mesh primitives (weld, edge topology, body count,
face pairs, normals, areas) have ONE implementation, in meshops.py; the functions here keep
their old signatures and call it.  The label-map operations below live only here.
"""

from __future__ import annotations

import numpy as np

try:
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components as _cc
    _HAVE_SCIPY = True
except Exception:  # noqa: BLE001
    _HAVE_SCIPY = False

if _HAVE_SCIPY:
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parent))
    import meshops as _ops          # noqa: E402  (meshops needs scipy)


# --------------------------------------------------------------------------
# orientation and scale
# --------------------------------------------------------------------------
def detect_up_axis(vertices: np.ndarray) -> int:
    """A standing figurine is tallest along its up axis."""
    ext = vertices.max(axis=0) - vertices.min(axis=0)
    return int(np.argmax(ext))


def resolve_up(vertices: np.ndarray, spec: str) -> int:
    if spec == "auto":
        return detect_up_axis(vertices)
    return {"x": 0, "y": 1, "z": 2}[spec]


def to_z_up(vertices: np.ndarray, up_axis: int) -> np.ndarray:
    """Permute axes so `up_axis` becomes +Z, preserving handedness."""
    if up_axis == 2:
        return vertices.copy()
    if up_axis == 1:      # Y-up (glTF default) -> Z-up
        return np.stack([vertices[:, 0], -vertices[:, 2], vertices[:, 1]], axis=1)
    # X-up
    return np.stack([-vertices[:, 2], vertices[:, 1], vertices[:, 0]], axis=1)


def normalize(vertices: np.ndarray, height_mm: float, up_axis: int):
    """Reorient to Z-up, scale so the Z extent is exactly height_mm, centre
    X/Y on the origin, and sit the model on Z=0.

    Applied IDENTICALLY to the colour GLB and the watertight geometry.  That is
    the entire basis of the nearest-vertex colour transfer: both meshes come
    from the same Tripo model task, so after the same normalisation they occupy
    the same coordinate frame to within floating-point noise.
    """
    v = to_z_up(np.asarray(vertices, dtype=np.float64), up_axis)
    zmin, zmax = v[:, 2].min(), v[:, 2].max()
    span = zmax - zmin
    scale = (height_mm / span) if span > 1e-12 else 1.0
    v = v * scale
    v[:, 0] -= (v[:, 0].max() + v[:, 0].min()) / 2.0
    v[:, 1] -= (v[:, 1].max() + v[:, 1].min()) / 2.0
    v[:, 2] -= v[:, 2].min()
    return v


# --------------------------------------------------------------------------
# topology
# --------------------------------------------------------------------------
def weld(vertices: np.ndarray, faces: np.ndarray, decimals: int = 5):
    """Merge coincident vertices. Used ONLY for topology reporting, never for
    the geometry we write out."""
    if _HAVE_SCIPY:
        wv, wf, inv, _ = _ops.weld(vertices, faces, decimals)
        return wv, wf, inv
    key = np.round(vertices, decimals)
    # np.unique returns (unique, index, inverse) in that order
    _uniq, idx, inv = np.unique(key, axis=0, return_index=True,
                                return_inverse=True)
    inv = np.asarray(inv).ravel()
    return vertices[idx], inv[faces], inv


def edge_array(faces: np.ndarray) -> np.ndarray:
    return np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])


def edges_sorted(faces: np.ndarray) -> np.ndarray:
    e = edge_array(faces)
    return np.sort(e, axis=1)


def topology_report(vertices: np.ndarray, faces: np.ndarray, decimals: int = 5):
    """open_edges, non_manifold_edges, body_count, is_watertight.

    Computed on a welded copy, because 3MF stores per-face vertex duplicates
    that are geometrically identical.
    """
    wv, wf, _ = weld(vertices, faces, decimals)
    if _HAVE_SCIPY:
        t = _ops.topology(wf, wv.shape[0])
        return {
            "open_edges": t["open_edges"],
            "non_manifold_edges": t["non_manifold_edges"],
            "body_count": t["bodies"],
            "is_watertight": t["open_edges"] == 0 and t["non_manifold_edges"] == 0,
            "welded_vertices": int(wv.shape[0]),
        }
    es = np.sort(edge_array(wf), axis=1)
    _uniq, counts = np.unique(es, axis=0, return_counts=True)
    open_edges = int((counts == 1).sum())
    non_manifold = int((counts > 2).sum())
    bodies = body_count(wv.shape[0], wf)
    return {
        "open_edges": open_edges,
        "non_manifold_edges": non_manifold,
        "body_count": bodies,
        "is_watertight": open_edges == 0 and non_manifold == 0,
        "welded_vertices": int(wv.shape[0]),
    }


def body_count(n_vertices: int, faces: np.ndarray) -> int:
    if faces.shape[0] == 0:
        return 0
    if _HAVE_SCIPY:
        # isolated vertices do not count: only components that carry faces
        return _ops.body_count(faces, n_vertices)
    return _union_find_components(n_vertices, edge_array(faces), faces)


def _union_find_components(n, edges, faces):
    parent = np.arange(n)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b in edges:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    roots = {find(v) for v in np.unique(faces.ravel())}
    return len(roots)


def face_adjacency(faces: np.ndarray) -> np.ndarray:
    """(K,2) pairs of face indices sharing an edge."""
    if _HAVE_SCIPY:
        return _ops.face_pairs(faces)
    m = faces.shape[0]
    if m == 0:
        return np.zeros((0, 2), dtype=np.int64)
    e = np.sort(edge_array(faces), axis=1)
    fid = np.tile(np.arange(m, dtype=np.int64), 3)
    order = np.lexsort((e[:, 1], e[:, 0]))
    e, fid = e[order], fid[order]
    same = np.all(e[1:] == e[:-1], axis=1)
    idx = np.flatnonzero(same)
    return np.stack([fid[idx], fid[idx + 1]], axis=1)


def face_centroids(vertices: np.ndarray, faces: np.ndarray) -> np.ndarray:
    return vertices[faces].mean(axis=1)


def face_normals(vertices: np.ndarray, faces: np.ndarray) -> np.ndarray:
    if _HAVE_SCIPY:
        return _ops.face_normals(vertices, faces)
    tri = vertices[faces]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1.0
    return n / ln


def face_areas(vertices: np.ndarray, faces: np.ndarray) -> np.ndarray:
    if _HAVE_SCIPY:
        return _ops.face_areas(vertices, faces)
    tri = vertices[faces]
    return 0.5 * np.linalg.norm(
        np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)


# --------------------------------------------------------------------------
# label-map operations
# --------------------------------------------------------------------------
def majority_vote(vertex_labels_per_face: np.ndarray) -> np.ndarray:
    """(M,3) vertex labels -> (M,) face label.

    Two-of-three wins; a three-way tie falls back to the first vertex.
    """
    a = np.sort(vertex_labels_per_face, axis=1)
    out = a[:, 0].copy()
    mid_wins = a[:, 1] == a[:, 2]
    out[mid_wins] = a[mid_wins, 1]
    first_wins = a[:, 0] == a[:, 1]
    out[first_wins] = a[first_wins, 0]
    all_diff = (a[:, 0] != a[:, 1]) & (a[:, 1] != a[:, 2])
    out[all_diff] = vertex_labels_per_face[all_diff, 0]
    return out


def _neighbour_lists(n_faces: int, adj: np.ndarray):
    """CSR-ish neighbour index for the face graph."""
    both = np.vstack([adj, adj[:, ::-1]])
    order = np.argsort(both[:, 0], kind="stable")
    both = both[order]
    counts = np.bincount(both[:, 0], minlength=n_faces)
    starts = np.zeros(n_faces + 1, dtype=np.int64)
    np.cumsum(counts, out=starts[1:])
    return starts, both[:, 1]


def morphological_open(labels: np.ndarray, target: int, radius: int,
                       adj: np.ndarray, n_faces: int) -> np.ndarray:
    """Erode `radius` then dilate `radius` back inside the original region.

    Deletes colour bands thinner than 2*radius faces while leaving thicker
    regions with their exact original boundary.  This is the ONLY thing that
    removes the light rim along hairlines, brows and eyes: those fringe pixels
    really are light and neutral in the texture, so no colour-space or
    weighting knob can touch them.  It removes what is THIN, not what is SMALL,
    which is why eye whites survive and a minimum-component-size threshold
    would destroy them.
    """
    if radius <= 0:
        return labels
    starts, nbr = _neighbour_lists(n_faces, adj)
    counts = np.diff(starts)
    owner = np.repeat(np.arange(n_faces, dtype=np.int64), counts)
    region = labels == target
    if not region.any():
        return labels

    keep = region.copy()
    for _ in range(radius):
        # survives erosion only if every neighbour is also kept
        n_kept = np.bincount(owner, weights=keep[nbr].astype(np.float64),
                             minlength=n_faces)
        keep = keep & (n_kept >= counts) & (counts > 0)
        if not keep.any():
            break

    for _ in range(radius):
        if not keep.any():
            break
        n_kept = np.bincount(owner, weights=keep[nbr].astype(np.float64),
                             minlength=n_faces)
        keep = keep | ((n_kept > 0) & region)

    removed = region & ~keep
    if not removed.any():
        return labels

    out = labels.copy()
    out[removed] = -1
    # flood the removed faces from their assigned neighbours, by local mode
    for _ in range(max(4 * radius, 8)):
        pending = out == -1
        if not pending.any():
            break
        sel = pending[owner] & (out[nbr] >= 0)
        if not sel.any():
            break
        new = _mode_by_group(owner[sel], out[nbr[sel]], n_faces)
        take = pending & (new >= 0)
        if not take.any():
            break
        out[take] = new[take]
    out[out == -1] = target  # fully enclosed: nothing to bleed in from
    return out


def _mode_by_group(keys: np.ndarray, values: np.ndarray, n_groups: int):
    """Per-key most common value. Returns (n_groups,) with -1 where absent."""
    out = np.full(n_groups, -1, dtype=np.int64)
    if keys.size == 0:
        return out
    order = np.lexsort((values, keys))
    k, v = keys[order], values[order]
    new_run = np.empty(k.size, dtype=bool)
    new_run[0] = True
    new_run[1:] = (k[1:] != k[:-1]) | (v[1:] != v[:-1])
    run_start = np.flatnonzero(new_run)
    run_len = np.diff(np.append(run_start, k.size))
    run_key = k[run_start]
    run_val = v[run_start]
    # within each key, keep the longest run
    best_order = np.lexsort((-run_len, run_key))
    rk, rv = run_key[best_order], run_val[best_order]
    first = np.empty(rk.size, dtype=bool)
    first[0] = True
    first[1:] = rk[1:] != rk[:-1]
    out[rk[first]] = rv[first]
    return out


def label_components(labels: np.ndarray, target: int, adj: np.ndarray,
                     n_faces: int):
    """Connected components of the faces carrying `target`. Returns sizes."""
    mask = labels == target
    if not mask.any():
        return np.zeros(0, dtype=np.int64)
    sel = mask[adj[:, 0]] & mask[adj[:, 1]]
    sub = adj[sel]
    if not _HAVE_SCIPY:
        return np.array([int(mask.sum())])
    data = np.ones(sub.shape[0], dtype=np.int8)
    g = coo_matrix((data, (sub[:, 0], sub[:, 1])), shape=(n_faces, n_faces))
    _n, lab = _cc(g, directed=False)
    sizes = np.bincount(lab[mask])
    return sizes[sizes > 0]


def face_distribution(labels: np.ndarray, n_slots: int,
                      areas: np.ndarray | None = None):
    """Percentage of faces (or area) per palette slot. Printed by every colour
    script -- it catches bleed numerically before you can see it."""
    if areas is None:
        counts = np.bincount(labels, minlength=n_slots).astype(np.float64)
        return 100.0 * counts / max(len(labels), 1)
    tot = np.zeros(n_slots, dtype=np.float64)
    np.add.at(tot, labels, areas)
    return 100.0 * tot / max(tot.sum(), 1e-12)
