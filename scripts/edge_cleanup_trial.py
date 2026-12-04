"""Experimental face-label cleanup for the archived colouring replay."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import boundary as B  # noqa: E402
from pipeline import fixtures, rules  # noqa: E402


def has_matching_rim(topo, components, colours, areas, patch, surround, border_a, border_b, midpoints):
    """Check whether an established same-colour border wraps a central paint detail."""
    first = (border_a == surround) & (colours[border_b] == colours[patch]) & (areas[border_b] >= fixtures.ISLAND_MM2)
    second = (border_b == surround) & (colours[border_a] == colours[patch]) & (areas[border_a] >= fixtures.ISLAND_MM2)
    if np.count_nonzero(first | second) < 4:
        return False
    inside = components == patch
    centre = np.average(topo.cen[inside], weights=topo.area[inside], axis=0)
    normal = np.average(topo.normal[inside], weights=topo.area[inside], axis=0)
    norm = np.linalg.norm(normal)
    if norm < 1e-6:
        return False
    normal /= norm
    delta = midpoints[first | second] - centre
    nozzle = rules.NOZZLE_MM
    close = (np.linalg.norm(delta, axis=1) <= 12.5 * nozzle) & (np.abs(delta @ normal) <= 5.0 * nozzle)
    if np.count_nonzero(close) < 4:
        return False
    axis = np.eye(3)[np.argmin(np.abs(normal))]
    u = np.cross(normal, axis)
    u /= np.linalg.norm(u)
    v = np.cross(normal, u)
    angle = np.sort(np.arctan2(delta[close] @ v, delta[close] @ u))
    gap = np.diff(np.r_[angle, angle[0] + 2 * np.pi]).max()
    return bool(gap <= np.pi / 2)


def enclosed_islands(topo, labels, protected, protect_rims=False):
    """Fill a small, unprotected patch enclosed by a single large piece on smooth sculpt."""
    components, area, colour = B.components(topo, labels)
    count = len(area)
    a, b = components[topo.fa], components[topo.fb]
    degree = np.bincount(np.r_[topo.fa, topo.fb], minlength=topo.nf)
    locked = np.zeros(count, dtype=bool)
    locked[components[protected | (degree != 3)]] = True
    small = (area < fixtures.ISLAND_MM2) & (area >= fixtures.SPECK_FLOOR_MM2) & ~locked
    cut = (a != b) & (small[a] | small[b])
    a, b = a[cut], b[cut]
    edge_lengths = topo.elen[cut]
    normal_agreement = np.einsum("ij,ij->i", topo.normal[topo.fa[cut]], topo.normal[topo.fb[cut]])
    sharp = normal_agreement < np.cos(np.deg2rad(25.0))
    inside, outside = np.r_[a, b], np.r_[b, a]
    lengths = np.tile(edge_lengths, 2)
    sharp_lengths = lengths * np.tile(sharp, 2)
    first = np.full(count, count, dtype=np.int64)
    last = np.full(count, -1, dtype=np.int64)
    np.minimum.at(first, inside, outside)
    np.maximum.at(last, inside, outside)
    perimeter = np.bincount(inside, weights=lengths, minlength=count)
    crease = np.bincount(inside, weights=sharp_lengths, minlength=count)
    candidates = np.flatnonzero(small & (first == last) & (perimeter > 0) & (crease < 0.10 * perimeter))
    keep = (area[first[candidates]] >= fixtures.ISLAND_MM2) & (area[first[candidates]] >= 4 * area[candidates])
    change = candidates[keep]
    if protect_rims and len(change):
        boundary = components[topo.fa] != components[topo.fb]
        sa, sb = components[topo.fa[boundary]], components[topo.fb[boundary]]
        midpoints = topo.V[topo.ev[boundary]].mean(axis=1)
        rimmed = np.array([has_matching_rim(topo, components, colour, area, c, first[c], sa, sb, midpoints)
                           for c in change], dtype=bool)
        print(f"enclosed patches protected by a matching rim: {int(rimmed.sum())}")
        change = change[~rimmed]
    colour[change] = colour[first[change]]
    print(f"enclosed smooth patches removed: {len(change)}, {area[change].sum():.3f} mm2")
    return colour[components].astype(labels.dtype)


def near_crease(topo, labels, protected):
    """Move a substantial two-colour edge only when the cut follows more concave sculpt."""
    import maxflow
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import dijkstra

    band = 0.65
    fa, fb = topo.fa, topo.fb
    n = topo.nf
    components, areas, _ = B.components(topo, labels)
    edge = (labels[fa] != labels[fb]) & (areas[components[fa]] >= 8.0) & (areas[components[fb]] >= 8.0)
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
        weight = length * (1 - 0.70 * affinity) + 1e-8
        local = np.full(n, -1, dtype=np.int32)
        local[idx] = np.arange(len(idx), dtype=np.int32)
        left, right = local[aa], local[bb]
        interior = (left >= 0) & (right >= 0)
        old_a = labels[idx] == a
        change_cost = 1.8 * topo.area[idx]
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--crease", action="store_true", help="also try a narrow sculpt-guided cut")
    parser.add_argument("--protect-rims", action="store_true", help="preserve enclosed details inside a matching rim")
    args = parser.parse_args()
    if args.target.exists():
        parser.error("target already exists")
    with np.load(args.source) as source:
        arrays = {key: source[key] for key in source.files}
    labels = arrays["l"]
    protected = np.array(arrays.get("protect", np.zeros(len(labels), dtype=bool)), dtype=bool, copy=True)
    protected |= np.asarray(arrays.get("cap", np.zeros(len(labels), dtype=bool)), dtype=bool)
    topo = B.Topo(arrays["v"], arrays["f"])
    cleaned = enclosed_islands(topo, labels, protected, protect_rims=args.protect_rims)
    if args.crease:
        cleaned = near_crease(topo, cleaned, protected)
    if not np.array_equal(labels[protected], cleaned[protected]):
        raise RuntimeError("protected labels changed")
    print(f"changed faces: {np.count_nonzero(labels != cleaned):,}")
    arrays["l"] = cleaned
    np.savez(args.target, **arrays)


if __name__ == "__main__":
    main()
