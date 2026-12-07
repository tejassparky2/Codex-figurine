"""Rejoin a legacy in-place group, removing only its explicitly marked glue faces."""
import argparse
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

import meshops


def rejoin(arrays, tolerance=0.25):
    v, f, cap, person = (arrays[key] for key in ("v", "f", "cap", "person"))
    keep = ~np.asarray(cap, dtype=bool)
    surface, owners = f[keep], person[keep]
    mapping = np.arange(len(v))
    groups = np.unique(owners)
    if len(groups) != 2 or keep.all():
        raise ValueError("expected an in-place two-person legacy assembly with explicit glue caps")
    loops = []
    for group in groups:
        edges, _, count = meshops.unique_edges(surface[owners == group], len(v))
        loops.append(np.unique(edges[count == 1]))
    if not all(len(loop) for loop in loops):
        raise ValueError("expected both glue loops to be open after cap removal")
    a, b = loops
    d, bi = cKDTree(v[b]).query(v[a])
    e, ai = cKDTree(v[a]).query(v[b])
    if d.max() > tolerance or e.max() > tolerance:
        raise ValueError("glue loops do not match in the original frame")
    # Exact reciprocal pairs first. A remaining corner can land on a paired
    # corner when the other loop used one fewer vertex along a tiny edge.
    exact = (d < 1e-6) & (ai[bi] == np.arange(len(a)))
    mapping[b[bi[exact]]] = a[exact]
    for vert, target in zip(b, a[ai]):
        mapping[vert] = target
    for vert, other in zip(a[~exact], b[bi[~exact]]):
        mapping[vert] = mapping[other]
    surface = mapping[surface]
    live = (surface[:, 0] != surface[:, 1]) & (surface[:, 0] != surface[:, 2]) & (surface[:, 1] != surface[:, 2])
    surface = surface[live]
    _, _, count = meshops.unique_edges(surface, len(v))
    if np.any(count != 2):
        raise ValueError(f"rejoin would leave {(count == 1).sum()} open and {(count > 2).sum()} nonmanifold edges")
    used, inverse = np.unique(surface, return_inverse=True)
    out = {k: field[keep][live] if field.shape[:1] == (len(f),) else field
           for k, field in arrays.items() if k not in ("v", "f", "cap")}
    out.update(v=v[used], f=inverse.reshape(-1, 3).astype(np.int32), cap=np.zeros(len(surface), bool))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--tolerance-mm", type=float, default=0.25)
    args = parser.parse_args()
    if not np.isfinite(args.tolerance_mm) or not 0 < args.tolerance_mm <= 0.25:
        parser.error("the glue tolerance must be positive and at most 0.25 mm")
    with np.load(args.source) as data:
        out = rejoin({key: data[key] for key in data.files}, args.tolerance_mm)
    with args.target.open("xb") as stream:
        np.savez(stream, **out)
    print(f"{len(out['f']):,} faces, closed indexed surface")


if __name__ == "__main__":
    main()
