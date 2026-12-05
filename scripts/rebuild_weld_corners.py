"""Recover archived cuts by collapsing weld-cell corners before keeping triangles."""
from __future__ import annotations

import argparse
from functools import partial
import json
from pathlib import Path

import numpy as np

import meshops
from weld_safe import MAX_LOCAL_AREA_DRIFT_MM2, _audit, _bad_edges, _normals, _separate_weld_groups
from export_paint import DEFAULT_BED


def merge_neighbour_corners(v, f, labels, edges, *, minimum_alignment=0.0):
    """Contract connected corners under the edge-link and paint-area constraints."""
    alive = np.ones(len(f), dtype=bool)
    active = np.zeros(len(v), dtype=bool)
    active[np.asarray(edges).ravel()] = True
    incident = {int(i): set() for i in np.flatnonzero(active)}
    for row in np.flatnonzero(active[f].any(1)):
        for vert in f[row]:
            if vert in incident:
                incident[int(vert)].add(int(row))
    reject = dict(link=0, orientation=0, paint_area=0)
    removed = []

    def check(keep, drop, adjacent):
        changed = sorted(incident[drop] - adjacent)
        old = f[changed]
        replacement = np.where(old == drop, keep, old)
        old_n = _normals(v, old)
        new_n = _normals(v, replacement)
        old_a = np.linalg.norm(old_n, axis=1) * 0.5
        new_a = np.linalg.norm(new_n, axis=1) * 0.5
        normals = np.einsum("ij,ij->i", old_n, new_n)
        if (new_a <= 1e-16).any() or (normals <= minimum_alignment * old_a * new_a).any():
            return "orientation"
        lost = sorted(adjacent)
        lost_area = meshops.face_areas(v, f[lost])
        delta = np.bincount(labels[changed + lost], weights=np.r_[new_a - old_a, -lost_area])
        if np.abs(delta).sum() > MAX_LOCAL_AREA_DRIFT_MM2 or lost_area.sum() > MAX_LOCAL_AREA_DRIFT_MM2:
            return "paint_area"
        for row in lost:
            for vert in f[row]:
                if vert in incident:
                    incident[int(vert)].discard(row)
        incident[keep].update(changed)
        incident[drop].clear()
        alive[lost] = False
        f[changed] = replacement
        removed.extend(lost)
        return None

    pairs = np.asarray(edges, dtype=np.int64)
    lengths = np.linalg.norm(v[pairs[:, 0]] - v[pairs[:, 1]], axis=1)
    for a, b in pairs[np.argsort(lengths, kind="stable")]:
        adj = incident[a] & incident[b]
        if len(adj) != 2:
            reject["link"] += 1
            continue
        opposite = set(f[sorted(adj)].ravel()) - {a, b}
        near_a = set(f[sorted(incident[a])].ravel()) - {a, b}
        near_b = set(f[sorted(incident[b])].ravel()) - {a, b}
        if len(opposite) != 2 or near_a & near_b != opposite:
            reject["link"] += 1
            continue
        failed = check(a, b, adj)
        if failed:
            failed = check(b, a, adj)
        if failed:
            reject[failed] += 1
    return alive, {"contracted": len(removed) // 2, "rejected": reject}


def contract(arrays, bed):
    result, reports = arrays, []
    v = np.asarray(arrays["v"], dtype=np.float64)
    for _ in range(8):
        faces = result["f"]
        edges = _bad_edges(v, faces, bed)
        if not edges:
            break
        new = faces.copy()
        live, test = merge_neighbour_corners(v, new, result["l"], edges)
        reports.append(test)
        if live.all():
            break
        result = {k: field[live] if k != "v" and field.shape[:1] == (len(faces),) else field
                  for k, field in result.items()}
        result["f"] = new[live]
    return result, reports


def material_areas(arrays):
    vertices, triangles, labels = (arrays[k] for k in ("v", "f", "l"))
    total = np.zeros(int(labels.max()) + 1)
    for lo in range(0, len(triangles), 200_000):
        block = slice(lo, lo + 200_000)
        areas = meshops.face_areas(vertices, triangles[block])
        total += np.bincount(labels[block], weights=areas, minlength=len(total))
    return total


def violation_count(audit):
    return sum(value for part in audit.values() for value in part.values())


def recover(arrays, bed=DEFAULT_BED, optimize_clusters=False, extend_ring=False):
    audit = _audit(arrays["v"], arrays["f"], bed)
    result, report = arrays, {"before": audit, "passes": []}
    fallback = expanded = None
    if optimize_clusters:
        from weld_cluster_optimize import optimize
        fallback = optimize
        if extend_ring:
            expanded = partial(optimize, max_step=8.0)
    for step in range(3 if optimize_clusters else 1):
        if violation_count(audit) == 0:
            break
        candidate, contractions = contract(result, bed)
        candidate, separation = _separate_weld_groups(
            candidate, bed, fallback=fallback, expand_fallback=expanded if step > 0 else None
        )
        tested = _audit(candidate["v"], candidate["f"], bed)
        improving = violation_count(tested) < violation_count(audit)
        report["passes"].append({"contractions": contractions, "separation": separation,
                                 "audit": tested, "accepted": improving})
        if not improving:
            break
        result, audit = candidate, tested
    report["after"] = audit
    report["ok"] = violation_count(audit) == 0
    report["rows_before"] = len(arrays["f"])
    report["rows_after"] = len(result["f"])
    if result is not arrays:
        before, after = material_areas(arrays), material_areas(result)
        after = np.pad(after, (0, len(before) - len(after)))
        report["area_by_label_mm2"] = {str(label): float(delta) for label, delta in enumerate(after - before)}
    return result, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--optimize", action="store_true")
    parser.add_argument("--extend-ring", action="store_true")
    args = parser.parse_args()
    if args.target.exists() or args.report.exists():
        parser.error("use fresh output paths")
    with np.load(args.source) as source:
        arrays = {key: source[key] for key in source.files}
    repaired, report = recover(arrays, optimize_clusters=args.optimize or args.extend_ring, extend_ring=args.extend_ring)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report), flush=True)
    if not report["ok"]:
        print("Weld certificate failed. Output withheld.")
        return 1
    with args.target.open("xb") as stream:
        np.savez(stream, **repaired)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
