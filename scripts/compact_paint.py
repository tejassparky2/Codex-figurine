"""Remove coplanar, uniformly painted interior vertices from subdivided source faces."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshops  # noqa: E402
from speed import HAVE_NUMBA  # noqa: E402

if HAVE_NUMBA:
    from numba import njit
else:
    def njit(**_):
        return lambda fn: fn


@njit(cache=True)
def _coarsen(points, faces, candidates, incident, offsets):
    skip = np.zeros(len(faces), np.bool_)
    taken = np.zeros(len(faces), np.bool_)
    result = faces.copy()
    n_removed = 0
    for q in range(len(candidates)):
        centre = candidates[q]
        ids = incident[offsets[q]:offsets[q + 1]]
        n = len(ids)
        if n < 3 or n > 32 or np.any(taken[ids]):
            continue
        starts = np.empty(n, np.int64)
        ends = np.empty(n, np.int64)
        for i in range(n):
            row = faces[ids[i]]
            for j in range(3):
                if row[j] == centre:
                    starts[i], ends[i] = row[(j + 1) % 3], row[(j + 2) % 3]
                    break
        cycle = np.empty(n, np.int64)
        cycle[0] = starts[0]
        complete = True
        for i in range(1, n + 1):
            prev = cycle[i - 1]
            hit = -1
            for j in range(n):
                if starts[j] == prev:
                    hit = j
                    break
            if hit == -1 or (i < n and ends[hit] == cycle[0]):
                complete = False
                break
            if i < n:
                cycle[i] = ends[hit]
            elif ends[hit] != cycle[0]:
                complete = False
        if not complete:
            continue
        local = points[cycle] - points[centre]
        normal = np.zeros(3)
        scale = 0.0
        for i in range(n):
            u, v = local[i], local[(i + 1) % n]
            normal += np.cross(u, v)
            scale = max(scale, np.sqrt(np.dot(u, u)))
        norm = np.sqrt(np.dot(normal, normal))
        if norm <= 1e-16 or np.max(np.abs(local @ normal)) > 1e-9 * norm * max(1.0, scale):
            continue
        axis = np.argmax(np.abs(normal))
        u, v = (axis + 1) % 3, (axis + 2) % 3
        orient = 1.0 if normal[axis] > 0 else -1.0
        x, y = local[:, u], local[:, v] * orient
        order = np.arange(n)
        new = np.empty((n - 2, 3), np.int64)
        eps = 1e-14 * max(1.0, scale * scale)
        count = n
        while count > 3:
            found = False
            for i in range(count):
                a, b, c = order[(i - 1) % count], order[i], order[(i + 1) % count]
                if _cross(x, y, a, b, c) <= eps:
                    continue
                contains = False
                for j in range(count):
                    d = order[j]
                    if d == a or d == b or d == c:
                        continue
                    if min(_cross(x, y, a, b, d), _cross(x, y, b, c, d), _cross(x, y, c, a, d)) >= -eps:
                        contains = True
                        break
                if contains:
                    continue
                new[n - count, 0], new[n - count, 1], new[n - count, 2] = cycle[a], cycle[b], cycle[c]
                for j in range(i, count - 1):
                    order[j] = order[j + 1]
                count -= 1
                found = True
                break
            if not found:
                break
        if count != 3 or _cross(x, y, order[0], order[1], order[2]) <= eps:
            continue
        new[n - 3] = cycle[order[:3]]
        skip[ids[-2:]] = True
        taken[ids] = True
        result[ids[:-2]] = new
        n_removed += 1
    return result, skip, n_removed


def _cross_impl(x, y, a, b, c):
    return (x[b] - x[a]) * (y[c] - y[a]) - (y[b] - y[a]) * (x[c] - x[a])


_cross = njit(inline="always")(_cross_impl)


def compact(arrays):
    """Use only stars whose source triangle, paint and all face attributes agree."""
    v, f = arrays["v"], arrays["f"]
    if "parent" not in arrays:
        raise ValueError("paint compaction needs the original triangle ID per face")
    fields = {k: value for k, value in arrays.items() if k not in ("v", "f") and value.shape[:1] == (len(f),)}
    indices = f.ravel()
    possible = np.ones(len(v), dtype=bool)
    for values in fields.values():
        values = values.reshape(len(f), -1)
        for col in values.T:
            if col.dtype.kind not in "bui":
                raise ValueError("paint compaction requires integer face attributes")
            lo = np.full(len(v), np.iinfo(np.int64).max, dtype=np.int64)
            hi = np.full(len(v), np.iinfo(np.int64).min, dtype=np.int64)
            per_corner = np.repeat(col, 3).astype(np.int64)
            np.minimum.at(lo, indices, per_corner)
            np.maximum.at(hi, indices, per_corner)
            possible &= lo == hi
    slots = np.flatnonzero(possible[indices])
    order = np.argsort(indices[slots], kind="stable")
    incident = slots[order] // 3
    candidates, offsets = np.unique(indices[slots[order]], return_index=True)
    offsets = np.r_[offsets, len(incident)]
    new, skip, removed = _coarsen(np.ascontiguousarray(v, dtype=np.float64), f, candidates, incident, offsets)
    keep = ~skip
    # Local rings preserve topology and the surface. Check the two global invariants too.
    labels = arrays["l"]
    by_label = np.bincount(labels, weights=meshops.face_areas(v, f))
    after_label = np.bincount(labels[keep], weights=meshops.face_areas(v, new[keep]), minlength=len(by_label))
    drift = np.abs(after_label - by_label)
    if np.any(drift > 1e-9 * np.maximum(by_label, 1.0)):
        raise ValueError("compaction changed the painted surface area")
    _, _, edges = meshops.unique_edges(new[keep], len(v))
    if np.any(edges != 2):
        raise ValueError("compaction would export an open or nonmanifold mesh")
    print(f"coplanar painted stars removed {removed:,}: {len(f):,} -> {keep.sum():,} faces; "
          f"maximum per-label area drift {drift.max():.3g} mm2")
    return {**arrays, **{key: value[keep] for key, value in fields.items()}, "f": new[keep]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("target", type=Path)
    a = p.parse_args()
    with np.load(a.source) as source:
        result = compact({key: source[key] for key in source.files})
    with a.target.open("xb") as stream:
        np.savez(stream, **result)


if __name__ == "__main__":
    main()
