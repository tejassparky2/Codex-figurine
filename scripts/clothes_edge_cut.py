"""Trial a millimetre-scale, protected crease cut on garment boundaries."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import boundary as B
from crease_cut import near_crease, read_mask
from meshops import face_normals_areas


def smooth_concavity(topo, selected, affinity):
    """Measure the signed displacement of a smoothed local sculpt patch."""
    faces = topo.F[selected]
    vertices, inverse = np.unique(faces, return_inverse=True)
    inverse = inverse.reshape(faces.shape)
    points = topo.V[vertices]
    left = inverse.ravel()
    right = np.roll(inverse, 1, axis=1).ravel()
    graph = coo_matrix((np.ones(2 * len(left)), (np.r_[left, right], np.r_[right, left])),
                       shape=(len(points), len(points))).tocsr()
    graph.data.fill(1)
    degree = np.asarray(graph.sum(1)).ravel()
    normal, area = face_normals_areas(points, inverse)
    vertex_normals = np.zeros_like(points, dtype=float)
    for col in inverse.T:
        np.add.at(vertex_normals, col, normal * area[:, None])
    vertex_normals /= np.maximum(np.linalg.norm(vertex_normals, axis=1), 1e-12)[:, None]
    relaxed = points.copy()
    for _ in range(8):
        relaxed = 0.5 * (relaxed + (graph @ relaxed) / degree[:, None])
    signed = np.einsum("ij,ij->i", relaxed - points, vertex_normals)
    vertex = np.zeros(len(topo.V), dtype=float)
    vertex[vertices] = signed

    def measure(edges, _a, _b, raw):
        depth = np.maximum(0.0, vertex[topo.ev[edges]].mean(1))
        crease = 1.0 - 1.0 / (1.0 + (depth / 0.012) ** 2)
        return np.maximum(raw, crease * affinity)

    return measure


def count_islands(topo, labels, protect):
    ids, areas, colours = B.components(topo, labels)
    locked = np.bincount(ids, weights=protect.astype(np.float64), minlength=len(areas)) > 0
    largest = np.zeros(len(areas), dtype=bool)
    for label in np.unique(colours):
        group = np.flatnonzero(colours == label)
        largest[group[areas[group].argmax()]] = True
    extra = ~largest & ~locked
    return {"unprotected": int(extra.sum()), "crumbs": int((extra & (areas < 1e-4)).sum()),
            "area_mm2": float(areas[extra].sum())}


def design_lock(arrays, external):
    length = len(arrays["f"])
    lock = np.zeros(length, dtype=bool)
    for key in ("cap", "protect", "prot", "frm0"):
        if key in arrays:
            lock |= read_mask(arrays[key], length)
    if external is not None:
        lock |= read_mask(external, length)
    return lock


def apply(arrays, roles, extra=None, *, band=1.2, smoothed=True):
    v, f, labels = (arrays[k] for k in ("v", "f", "l"))
    protect = design_lock(arrays, extra)
    topo = B.Topo(v, f)
    ids, area, _ = B.components(topo, labels)
    shell_colour = np.isin(labels, roles["garments"])
    participant = np.isin(labels, roles["neighbours"])
    # A colour shared with jewellery counts as garment support only on a large panel.
    shell = shell_colour & (area[ids] >= 50.0)
    vulnerable = np.isin(labels, roles.get("accent", [])) & ~shell
    fixed = protect | vulnerable
    a, b = topo.fa, topo.fb
    allowed = (shell[a] | shell[b]) & participant[a] & participant[b] & ~(fixed[a] & fixed[b])
    relevant = allowed & (labels[a] != labels[b])
    relief = None
    if smoothed and np.any(relevant):
        seeds = (topo.cen[a[relevant]] + topo.cen[b[relevant]]) * 0.5
        distance, _ = cKDTree(seeds).query(topo.cen, distance_upper_bound=band + 0.45)
        relief = smooth_concavity(topo, np.isfinite(distance), 0.90)
    new = near_crease(topo, labels, fixed, band=band, guard_small=True, groups=arrays.get("person"),
                      seam_mask=allowed, unary=0.55, crease_floor=0.12, relief=relief)
    if not np.array_equal(labels[fixed], new[fixed]):
        raise ValueError("the garment stage changed a protected face")
    changed = new != labels
    return new, {"changed_faces": int(changed.sum()), "changed_area_mm2": float(topo.area[changed].sum()),
                 "seam_edges": int(relevant.sum()), "before": count_islands(topo, labels, protect),
                 "after": count_islands(topo, new, protect)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("--roles", type=Path, required=True)
    p.add_argument("--job", required=True)
    p.add_argument("--protect", type=Path)
    p.add_argument("--band-mm", type=float, default=1.2)
    p.add_argument("--smoothed", action=argparse.BooleanOptionalAction, default=True)
    p.add_argument("--report", type=Path, required=True)
    args = p.parse_args()
    if args.target.exists() or args.report.exists():
        p.error("use fresh output paths")
    roles = json.loads(args.roles.read_text(encoding="utf-8"))[args.job]
    with np.load(args.source) as source:
        arrays = {key: source[key] for key in source.files}
    external = np.load(args.protect) if args.protect else None
    arrays["l"], report = apply(arrays, roles, external, band=args.band_mm, smoothed=args.smoothed)
    with args.target.open("xb") as stream:
        np.savez(stream, **arrays)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
