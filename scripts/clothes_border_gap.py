"""Close a narrow third-colour patch between two supported garment borders."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import maxflow
import numpy as np

from clothes_edge_cut import B, count_islands, design_lock


def apply(arrays, profile, external=None):
    roles = profile.get("bridged_borders", [])
    if not roles:
        return arrays, {"changed_faces": 0, "reason": "no closed border specified by the art roles"}
    v, f, labels = (arrays[key] for key in ("v", "f", "l"))
    topo = B.Topo(v, f)
    protect = design_lock(arrays, external)
    ids, areas, colours = B.components(topo, labels)
    a, b = topo.fa, topo.fb
    new = labels.copy()
    candidates = []
    for detail, gap, garment in roles:
        for comp in np.flatnonzero((colours == gap) & (areas >= 0.1) & (areas <= 60.0)):
            patch = ids == comp
            if protect[patch].any():
                continue
            on_a, on_b = patch[a], patch[b]
            rim = on_a ^ on_b
            first, other = np.where(on_a[rim], a[rim], b[rim]), np.where(on_a[rim], b[rim], a[rim])
            surrounding = labels[other]
            span = topo.elen[rim]
            dark = (surrounding == detail) & (areas[ids[other]] >= 60.0)
            cloth = (surrounding == garment) & (areas[ids[other]] >= 350.0)
            perimeter = span.sum()
            if (perimeter == 0 or (span[dark].sum() + span[cloth].sum()) < 0.98 * perimeter
                    or min(span[dark].sum(), span[cloth].sum()) < 0.12 * perimeter):
                continue

            # The area-to-perimeter ratio bounds the width and rejects broad
            # skin panels even if their neighbours happen to share these colours.
            if 2 * areas[comp] / perimeter > 1.2:
                continue
            active = np.flatnonzero(patch)
            pos = np.full(len(f), -1, dtype=np.int32)
            pos[active] = np.arange(len(active), dtype=np.int32)
            interior = on_a & on_b
            left, right = a[interior], b[interior]
            angle = np.arccos(np.clip(np.einsum("ij,ij->i", topo.normal[left], topo.normal[right]), -1, 1))
            valley = np.einsum("ij,ij->i", topo.cen[right] - topo.cen[left], topo.normal[left]) > 0
            crease = np.where(valley, 1 - np.exp(-angle / np.deg2rad(18.0)), 0.0)
            cost = topo.elen[interior] * (1 - 0.90 * crease) + 1e-8
            source = np.bincount(pos[first[dark]], weights=span[dark], minlength=len(active))
            sink = np.bincount(pos[first[cloth]], weights=span[cloth], minlength=len(active))
            flow = maxflow.Graph[float](len(active), len(left))
            nodes = flow.add_nodes(len(active))
            flow.add_edges(pos[left], pos[right], cost, cost)
            flow.add_grid_tedges(nodes, source, sink)
            if flow.maxflow() >= 0.8 * min(source.sum(), sink.sum()):
                continue
            new[active] = np.where(flow.get_grid_segments(nodes), garment, detail)
            candidates.append(float(areas[comp]))
    changed = new != labels
    return {**arrays, "l": new}, {
        "changed_faces": int(changed.sum()), "filled_areas_mm2": candidates,
        "before": count_islands(topo, labels, protect), "after": count_islands(topo, new, protect),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--roles", type=Path, required=True)
    parser.add_argument("--job", required=True)
    parser.add_argument("--protect", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.target.exists() or args.report.exists():
        parser.error("use fresh output paths")
    profile = json.loads(args.roles.read_text(encoding="utf-8"))[args.job]
    with np.load(args.source) as source:
        arrays = {key: source[key] for key in source.files}
    result, report = apply(arrays, profile, np.load(args.protect) if args.protect else None)
    with args.target.open("xb") as stream:
        np.savez(stream, **result)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
