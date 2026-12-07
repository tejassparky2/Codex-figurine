"""Snap established colour boundaries to sculpt creases with explicit face protection."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import boundary as B  # noqa: E402
from pipeline import rules  # noqa: E402

MIN_REGION_MM2 = 8.0


def near_crease(topo, labels, protected, *, band=0.65, guard_small=False, groups=None, seam_mask=None,
                unary=1.8, crease_floor=0.30, relief=None):
    """Move a substantial two-colour edge only when the cut follows more concave sculpt."""
    import maxflow
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra

    fa, fb = topo.fa, topo.fb
    n = topo.nf
    groups = np.unique(groups, return_inverse=True)[1].ravel() if groups is not None else None
    components, areas, _ = B.components(topo, labels, group=groups)
    if guard_small:
        protected = protected | (areas[components] < MIN_REGION_MM2)
    if groups is not None:
        contact = groups[fa] != groups[fb]
        protected = protected.copy()
        protected[fa[contact]] = True
        protected[fb[contact]] = True
    edge = (labels[fa] != labels[fb]) & (areas[components[fa]] >= MIN_REGION_MM2) & (areas[components[fb]] >= MIN_REGION_MM2)
    if seam_mask is not None:
        edge &= seam_mask
    if not edge.any():
        return labels
    size = int(labels.max()) + 1
    low = np.minimum(labels[fa[edge]], labels[fb[edge]])
    high = np.maximum(labels[fa[edge]], labels[fb[edge]])
    pair = low.astype(np.int64) * size + high
    seam = np.r_[fa[edge], fb[edge]]
    first = np.full(n, size**2, dtype=np.int64)
    last = np.full(n, -1, dtype=np.int64)
    np.minimum.at(first, seam, np.tile(pair, 2))
    np.maximum.at(last, seam, np.tile(pair, 2))
    seeds = np.flatnonzero(first == last)
    if not len(seeds):
        return labels
    spacing = np.maximum(np.linalg.norm(topo.cen[fa] - topo.cen[fb], axis=1), 1e-6)
    graph = coo_matrix((np.tile(spacing, 2), (np.r_[fa, fb], np.r_[fb, fa])), shape=(n, n)).tocsr()
    _, _, root = dijkstra(graph, indices=seeds, min_only=True, limit=band, return_predecessors=True)
    del graph
    assigned = np.full(n, -1, dtype=np.int64)
    near = root >= 0
    assigned[near] = first[root[near]]
    ca, cb = assigned // size, assigned % size
    free = near & ~protected & ((labels == ca) | (labels == cb))
    if groups is not None:
        support = np.bincount(groups * size + labels, weights=topo.area,
                              minlength=(int(groups.max()) + 1) * size).reshape(-1, size)
        idx = np.flatnonzero(free)
        free[idx] &= ((support[groups[idx], ca[idx]] >= MIN_REGION_MM2)
                      & (support[groups[idx], cb[idx]] >= MIN_REGION_MM2))
    # Lock multiple interfaces at junctions and keep fixed neighbours in the cut cost.
    true_pair_conflict = (last >= 0) & (first != last)
    adjacent_pair_conflict = free[fa] & free[fb] & (assigned[fa] != assigned[fb])
    free[true_pair_conflict] = False
    free[fa[adjacent_pair_conflict]] = False
    free[fb[adjacent_pair_conflict]] = False
    result = labels.copy()
    for token in np.unique(assigned[free]):
        a, b = divmod(int(token), size)
        valid = (labels == a) | (labels == b)
        active = free & (assigned == token)
        idx = np.flatnonzero(active)
        e = (active[fa] | active[fb]) & valid[fa] & valid[fb]
        aa, bb = fa[e], fb[e]
        length = topo.elen[e]
        normals = topo.normal
        turn = np.einsum("ij,ij->i", normals[aa], normals[bb])
        concave = np.einsum("ij,ij->i", topo.cen[bb] - topo.cen[aa], normals[aa]) > 0
        angle = np.arccos(np.clip(turn, -1, 1))
        affinity = np.where(concave, 1 - np.exp(-angle / np.deg2rad(20.0)), 0.0)
        if relief is not None:
            affinity = relief(e, aa, bb, affinity)
        weight = length * (1 - (1 - crease_floor) * affinity) + 1e-8
        local = np.full(n, -1, dtype=np.int32)
        local[idx] = np.arange(len(idx), dtype=np.int32)
        left, right = local[aa], local[bb]
        interior = (left >= 0) & (right >= 0)
        old_a = labels[idx] == a
        change_cost = unary * topo.area[idx]
        # source-side assignment keeps A, sink-side assignment keeps B.
        source = np.where(old_a, change_cost, 0.0)
        sink = np.where(old_a, 0.0, change_cost)
        border = ~interior
        active_end = np.where(left[border] >= 0, left[border], right[border])
        other_end = np.where(left[border] >= 0, bb[border], aa[border])
        bweight = weight[border]
        is_a = labels[other_end] == a
        np.add.at(source, active_end[is_a], bweight[is_a])
        np.add.at(sink, active_end[~is_a], bweight[~is_a])
        flow = maxflow.Graph[float](len(idx), int(interior.sum()))
        nodes = flow.add_nodes(len(idx))
        flow.add_edges(left[interior], right[interior], weight[interior], weight[interior])
        flow.add_grid_tedges(nodes, source, sink)
        flow.maxflow()
        new_a = ~flow.get_grid_segments(nodes)
        old_cut = labels[aa] != labels[bb]
        new_cut = np.where(left < 0, labels[aa] == a, new_a[left]) != np.where(
            right < 0, labels[bb] == a, new_a[right])
        avg_before = float(np.dot(affinity[old_cut], length[old_cut]) / max(length[old_cut].sum(), 1e-9))
        avg_after = float(np.dot(affinity[new_cut], length[new_cut]) / max(length[new_cut].sum(), 1e-9))
        # A pure perimeter reduction is insufficient evidence for shifting a colour.
        if avg_after > avg_before + 0.05 and new_cut.any():
            result[idx] = np.where(new_a, a, b)
            print(f"pair {a}/{b}: changed {np.count_nonzero(new_a != old_a):,} faces; "
                  f"mean crease affinity {avg_before:.3f} -> {avg_after:.3f}")
    return result


def read_mask(values, length):
    mask = np.asarray(values, dtype=bool)
    if mask.shape != (length,):
        raise ValueError(f"expected one mask entry per face ({length}), got {mask.shape}")
    return mask


def load_decided(path, length):
    """Load the edit-only input mask in the current mesh's face order."""
    if path is None:
        return None
    mask = np.load(path, allow_pickle=False)
    if mask.dtype != np.bool_:
        raise ValueError("the decided-face mask must have boolean dtype")
    return read_mask(mask, length)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("--decided", "--protect", dest="decided", type=Path,
                   help="per-face boolean NPY for decisions by earlier stages")
    p.add_argument("--person", type=Path, help="per-face person IDs for a group mesh")
    p.add_argument("--band-mm", type=float, default=rules.NOZZLE_MM)
    a = p.parse_args(argv)
    if a.target.suffix.lower() != ".npz" or a.target.exists():
        p.error("use a fresh .npz target path")
    if not np.isfinite(a.band_mm) or a.band_mm <= 0:
        p.error("band must be positive and finite")
    with np.load(a.source) as z:
        arrays = {key: z[key] for key in z.files}
    labels = arrays["l"]
    if not a.decided and "protect" not in arrays:
        p.error("supply --decided or a protect array in the input NPZ")
    mask = np.zeros(len(labels), dtype=bool)
    for key in ("protect", "cap"):
        if key in arrays:
            mask |= read_mask(arrays[key], len(labels))
    decided = load_decided(a.decided, len(labels))
    if decided is not None:
        mask |= decided
    people = np.load(a.person) if a.person else arrays.get("person")
    if people is not None and np.asarray(people).shape != labels.shape:
        p.error("person must contain one ID per face")
    topo = B.Topo(arrays["v"], arrays["f"])
    new_labels = near_crease(topo, labels, mask, band=a.band_mm, guard_small=True, groups=people)
    if not np.array_equal(labels[mask], new_labels[mask]):
        raise RuntimeError("protected labels changed")
    print(f"Protected {mask.sum():,} faces, changed {np.count_nonzero(labels != new_labels):,}")
    arrays["l"] = new_labels
    stream = a.target.open("xb")
    try:
        with stream:
            np.savez_compressed(stream, **arrays)
    except BaseException:
        a.target.unlink(missing_ok=True)
        raise
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
