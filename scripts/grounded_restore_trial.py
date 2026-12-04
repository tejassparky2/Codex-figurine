"""Trial of restoring an overpainted grounded object from an aligned archived mesh."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import boundary as B, model, rules  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("current", type=Path)
    ap.add_argument("archive", type=Path)
    ap.add_argument("target", type=Path)
    ap.add_argument("--palette", required=True)
    ap.add_argument("--job", required=True)
    ap.add_argument("--object-colour", required=True)
    ap.add_argument("--overpaint", required=True)
    args = ap.parse_args()
    if args.target.exists():
        ap.error("target already exists")
    original = model.load(args.archive, args.palette)
    names = model.read_names(args.job)
    keep = model.colour_index(original, names, args.object_colour)
    wrong = model.colour_index(original, names, args.overpaint)
    if keep is None or wrong is None or keep == wrong:
        ap.error("the two colour names must resolve to distinct slots")
    with np.load(args.current) as src:
        arrays = {name: src[name] for name in src.files}
    old = B.Topo(original.V, original.F)
    components, _, colours = B.components(old, original.L)
    near_floor = old.V[old.F, 2].min(axis=1) < old.V[:, 2].min() + rules.NOZZLE_MM
    grounded = np.unique(components[near_floor & (original.L == keep)])
    candidates = np.flatnonzero(np.isin(components, grounded) & (colours[components] == keep))
    if not len(candidates):
        ap.error("archive has no grounded component of the requested object colour")
    v, f, labels = (arrays[key] for key in ("v", "f", "l"))
    protected = np.asarray(arrays.get("protect", np.zeros(len(f), dtype=bool)), dtype=bool)
    overpainted = np.flatnonzero((labels == wrong) & ~protected)
    triangles = v[f[overpainted]]
    distance, nearest = cKDTree(old.cen[candidates]).query(triangles.mean(axis=1))
    aligned = distance < 1e-5
    before = old.V[old.F[candidates[nearest[aligned]]]]
    after = triangles[aligned]
    # All vertices must match, even if the archived face used a different vertex order.
    nearest_vertex = np.linalg.norm(before[:, :, None, :] - after[:, None, :, :], axis=3).min(axis=1)
    exact = nearest_vertex.max(axis=1) < 1e-5
    ids = overpainted[aligned][exact]
    labels[ids] = keep
    patch = v[f[ids]]
    areas = np.linalg.norm(np.cross(patch[:, 1] - patch[:, 0], patch[:, 2] - patch[:, 0]), axis=1) / 2
    print(f"restored {len(ids):,} faces, {areas.sum():.3f} mm2, from {len(grounded)} grounded components")
    np.savez_compressed(args.target, **arrays)


if __name__ == "__main__":
    main()
