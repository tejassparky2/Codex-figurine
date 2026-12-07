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
        from crease_cut import near_crease
        cleaned = near_crease(topo, cleaned, protected)
    if not np.array_equal(labels[protected], cleaned[protected]):
        raise RuntimeError("protected labels changed")
    print(f"changed faces: {np.count_nonzero(labels != cleaned):,}")
    arrays["l"] = cleaned
    np.savez(args.target, **arrays)


if __name__ == "__main__":
    main()
