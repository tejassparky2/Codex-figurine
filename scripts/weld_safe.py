"""Repair slicer-weld slivers in a painted NPZ without changing face-row attributes.

Collapse the short edge under the link condition and split a neighbouring edge (or one
same-material face), reusing the old vertex and both face rows. Leave ambiguous
patches unresolved and withhold output if the complete mesh fails validation.
"""
from __future__ import annotations

import argparse
from itertools import combinations
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
from scipy.spatial import cKDTree

import export_paint
import meshops

SPLIT_MM = 0.00035
MIN_AREA_MM2 = 1e-12
MAX_LOCAL_AREA_DRIFT_MM2 = 0.0002


def _frames(vertices, bed):
    return vertices, np.round(export_paint.placed_vertices(vertices, bed), 6)


def _audit(vertices, faces, bed):
    _, _, indexed = meshops.unique_edges(faces, len(vertices))
    report = {"indexed": {"open": int((indexed == 1).sum()), "nonmanifold": int((indexed > 2).sum())}}
    for tag, points in zip(("model", "plate"), _frames(vertices, bed)):
        ids, deg = meshops.slicer_weld(points, faces)
        _, _, uses = meshops.unique_edges(ids[faces[~deg]], int(ids.max()) + 1)
        report[tag] = {"degenerate": int(deg.sum()), "open": int((uses == 1).sum()),
                       "nonmanifold": int((uses > 2).sum())}
    return report


def _bad_edges(v, f, bed):
    edges = []
    for points in _frames(v, bed):
        ids, deg = meshops.slicer_weld(points, f)
        for face in f[deg]:
            edges.extend(tuple(sorted((a, b))) for a, b in combinations(map(int, face), 2)
                         if a != b and ids[a] == ids[b])
    return sorted(set(edges))


def _normals(vertices, faces):
    points = vertices[faces]
    return np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])


def _directed(face, a, b):
    for i in range(3):
        if face[i] == a and face[(i + 1) % 3] == b:
            return int(face[(i + 2) % 3])
    return None


class _Repair:
    def __init__(self, arrays, edges):
        self.v = np.asarray(arrays["v"], np.float64).copy()
        self.f = arrays["f"].copy()
        self.l = arrays["l"]
        self.tags = np.column_stack([self.l, *[arrays[key] for key in ("cap", "protect") if key in arrays]])
        endpoints = np.asarray(edges).ravel()
        near = self.f[np.isin(self.f, endpoints).any(axis=1)]
        self.inc = {int(v): set() for v in np.unique(near)}
        around = np.flatnonzero(np.isin(self.f, list(self.inc)).any(axis=1))
        for i in around:
            for v in self.f[i]:
                if v in self.inc:
                    self.inc[v].add(int(i))
        self.changed = set()
        self.original_positions = cKDTree(self.v, copy_data=True)

    def apply(self, rows, triangles):
        for row, tri in zip(rows, triangles):
            for v in self.f[row]:
                if v in self.inc:
                    self.inc[v].discard(row)
            self.f[row] = tri
            for v in tri:
                if v in self.inc:
                    self.inc[v].add(row)
            self.changed.add(row)

    def split_point(self, anchor, direction, drop):
        """Insert clear of existing vertices in either translated weld grid."""
        for step in (1, 2, 3):
            distance = step * SPLIT_MM
            if distance * 2 > np.linalg.norm(direction):
                break
            point = anchor + distance * direction / np.linalg.norm(direction)
            near = self.original_positions.query_ball_point(point, 0.0014)
            others = [i for i in near if i != drop]
            if others and (np.max(np.abs(self.v[others] - point), axis=1) <= 0.00011).any():
                continue
            return point
        return None

    def split_edge(self, v, keep, drop, remaining, lost):
        # Try an edge starting at the retained endpoint first. Recreate each lost
        # row on the same material and protection class, keeping the new sliver local.
        for i, face in remaining.items():
            for b in sorted(set(face) - {keep}):
                d = v[b] - v[keep]
                length = np.linalg.norm(d)
                if length < 2 * SPLIT_MM:
                    continue
                c = _directed(face, keep, b)
                a = keep
                if c is None:
                    a, b = b, keep
                    c = _directed(face, a, b)
                for j, second in remaining.items():
                    if i == j:
                        continue
                    e = _directed(second, b, a)
                    if e is None:
                        continue
                    x, y = lost
                    if not np.array_equal(self.tags[i], self.tags[x]):
                        x, y = y, x
                    if np.array_equal(self.tags[i], self.tags[x]) and np.array_equal(self.tags[j], self.tags[y]):
                        point = self.split_point(v[keep], d, drop)
                        if point is None:
                            continue
                        v[drop] = point
                        if a == keep:
                            return {i: [drop, b, c], j: [b, drop, e], x: [a, drop, c], y: [drop, a, e]}
                        return {i: [a, drop, c], j: [drop, a, e], x: [drop, b, c], y: [b, drop, e]}
        return None

    def collapse(self, keep, drop, i, j, c, d):
        affected = self.inc[keep] | self.inc[drop]
        n1 = set(self.f[sorted(self.inc[keep])].ravel()) - {keep, drop}
        n2 = set(self.f[sorted(self.inc[drop])].ravel()) - {keep, drop}
        if n1 & n2 != {c, d}:
            return False
        rows = sorted(affected - {i, j})
        old = self.f[rows]
        collapsed = np.where(old == drop, keep, old)
        old_normals = _normals(self.v, old)
        collapsed_normals = _normals(self.v, collapsed)
        if (np.einsum("ij,ij->i", old_normals, collapsed_normals) <= 0).any():
            return False
        remaining = dict(zip(rows, collapsed))
        original = self.v[drop].copy()
        split = self.split_edge(self.v, keep, drop, remaining, (i, j))
        if split is None and np.array_equal(self.tags[i], self.tags[j]):
            for row, tri in remaining.items():
                if not np.array_equal(self.tags[row], self.tags[i]):
                    continue
                a, b, c = np.roll(tri, -int(np.flatnonzero(tri == keep)[0]))
                delta = self.v[[b, c]].mean(axis=0) - self.v[a]
                point = self.split_point(self.v[a], delta, drop)
                if point is not None:
                    self.v[drop] = point
                    split = {row: [b, c, drop], i: [a, b, drop], j: [c, a, drop]}
                    break
        if split is not None:
            remaining.update(split)
            ids = sorted(affected)
            trial = np.asarray([remaining[row] for row in ids])
            old_a = np.r_[np.linalg.norm(old_normals, axis=1), np.linalg.norm(
                _normals_with_vertex(self.v, self.f[[i, j]], drop, original), axis=1)] * 0.5
            new_a = np.linalg.norm(_normals(self.v, trial), axis=1) * 0.5
            l0, l1 = self.l[[*rows, i, j]], self.l[ids]
            drift = np.bincount(l1, weights=new_a, minlength=int(l1.max()) + 1) - np.bincount(
                l0, weights=old_a, minlength=int(l1.max()) + 1)
            if (new_a > MIN_AREA_MM2).all() and np.abs(drift).sum() <= MAX_LOCAL_AREA_DRIFT_MM2:
                self.apply(ids, trial)
                return True
        self.v[drop] = original
        return False

    def repair(self, a, b):
        if np.linalg.norm(self.v[a] - self.v[b]) > 0.000175:
            return None
        shared = sorted(self.inc[a] & self.inc[b])
        if len(shared) != 2:
            return None
        i, j = shared
        c, d = _directed(self.f[i], a, b), _directed(self.f[j], b, a)
        if c is None or d is None:
            i, j = j, i
            c, d = _directed(self.f[i], a, b), _directed(self.f[j], b, a)
        if c is None or d is None:
            return None
        if self.collapse(a, b, i, j, c, d) or self.collapse(b, a, i, j, c, d):
            return "collapses"
        return None


def _normals_with_vertex(vertices, faces, vertex, old):
    points = vertices[faces]
    points[faces == vertex] = old
    return np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])


def _separate_weld_groups(arrays, bed, fallback=None, expand_fallback=None):
    """Try simultaneous sub-micron separation at pinches with valid indexed triangles."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    v = np.asarray(arrays["v"], np.float64).copy()
    f, labels = arrays["f"], arrays["l"]
    used = np.bincount(f.ravel(), minlength=len(v)) > 0
    links = []
    for frame in _frames(v, bed):
        ids, _ = meshops.slicer_weld(frame, f)
        order = np.flatnonzero(used)
        order = order[np.argsort(ids[order], kind="stable")]
        same = ids[order[1:]] == ids[order[:-1]]
        links.append(np.column_stack((order[:-1][same], order[1:][same])))
    collision = np.concatenate(links)
    if not len(collision):
        return arrays, {"groups": 0, "separated": 0, "zero_area_groups": 0, "oversize_groups": 0}
    active, inv = np.unique(collision, return_inverse=True)
    pairs = inv.reshape(-1, 2)
    _, same_position = connected_components(coo_matrix((np.ones(len(pairs)), pairs.T), shape=(len(active),) * 2),
                                             directed=False)
    index = np.full(len(v), -1, dtype=np.int64)
    index[active] = np.arange(len(active))
    local = index[f]
    def adjacent(a, b):
        valid = (local[:, a] >= 0) & (local[:, b] >= 0)
        return local[valid][:, [a, b]]

    touching = np.concatenate([adjacent(0, 1), adjacent(1, 2), adjacent(2, 0)])
    patches = np.concatenate((pairs, touching))
    _, patch = connected_components(coo_matrix((np.ones(len(patches)), patches.T), shape=(len(active),) * 2),
                                     directed=False)
    slots = np.flatnonzero(local.ravel() >= 0)
    order = np.argsort(local.ravel()[slots], kind="stable")
    local_incident = slots[order] // 3
    offsets = np.r_[0, np.cumsum(np.bincount(local.ravel()[slots], minlength=len(active)))]
    report = {"groups": int(patch.max()) + 1, "separated": 0, "zero_area_groups": 0, "oversize_groups": 0}
    tree = cKDTree(v.copy())
    packing = np.array([0.26726124, 0.53452248, 0.80178373])
    for members in np.split(np.argsort(patch, kind="stable"), np.cumsum(np.bincount(patch))[:-1]):
        if len(members) > 64:
            report["oversize_groups"] += 1
            continue
        changed = active[members]
        old = v[changed].copy()
        rows = np.unique(np.concatenate([local_incident[offsets[i]:offsets[i + 1]] for i in members]))
        adjacent = f[rows]
        old_n = _normals(v, adjacent)
        old_a = 0.5 * np.linalg.norm(old_n, axis=1)
        if (old_a <= MIN_AREA_MM2).any():
            report["zero_area_groups"] += 1
            if fallback is None:
                continue
        known = tree.query_ball_point(old, 0.0015)
        nearby = np.setdiff1d(np.unique(np.concatenate(known)), changed)
        nearby = nearby[used[nearby]]
        for amount in (0.00014, 0.00021, 0.00032):
            offsets_trial = np.zeros_like(old)
            for k in np.unique(same_position[members]):
                ix = np.flatnonzero(same_position[members] == k)
                centred = old[ix] - old[ix].mean(axis=0)
                span = np.linalg.norm(centred, axis=1)
                direction = centred[span.argmax()] / span.max() if span.max() > 1e-12 else packing
                ix = ix[np.argsort(centred @ direction, kind="stable")]
                rank = np.arange(len(ix)) - (len(ix) - 1) / 2
                offsets_trial[ix] = (rank * amount)[:, None] * direction
            if np.linalg.norm(offsets_trial, axis=1).max() > 0.001:
                continue
            trial = old + offsets_trial
            rest = np.r_[trial, v[nearby]]
            distance = np.max(np.abs(trial[:, None] - rest[None]), axis=2)
            distance[np.arange(len(trial)), np.arange(len(trial))] = np.inf
            if np.any(distance <= 0.000101):
                continue
            v[changed] = trial
            nn = _normals(v, adjacent)
            area_delta = 0.5 * np.linalg.norm(nn, axis=1) - old_a
            drift = np.bincount(labels[rows], weights=area_delta)
            if (np.einsum("ij,ij->i", old_n, nn) > 0).all() and np.abs(drift).sum() <= MAX_LOCAL_AREA_DRIFT_MM2:
                report["separated"] += 1
                break
            v[changed] = old
        else:
            if fallback is not None:
                trial = fallback(v, changed, nearby, adjacent, labels[rows])
                if trial is not None:
                    v[changed] = trial
                    report["optimized"] = report.get("optimized", 0) + 1
                    continue
            if expand_fallback is not None:
                # Let the last pinches redistribute motion to the incident
                # ring, including faces on its far side in the constraints.
                neighbours = np.setdiff1d(np.unique(adjacent), changed)
                distance = cKDTree(v[changed]).query(v[neighbours])[0]
                order = np.argsort(distance, kind="stable")
                expanded = np.r_[changed, neighbours[order[:6]]]
                enlarged_rows = np.flatnonzero(np.isin(f, expanded).any(axis=1))
                close = tree.query_ball_point(v[expanded], 0.003)
                nearby = np.setdiff1d(np.unique(np.concatenate(close)), expanded)
                trial = expand_fallback(v, expanded, nearby[used[nearby]], f[enlarged_rows], labels[enlarged_rows])
                if trial is not None:
                    v[expanded] = trial
                    report["expanded"] = report.get("expanded", 0) + 1
    return {**arrays, "v": v}, report



def repair(arrays, bed=export_paint.DEFAULT_BED, clusters=True):
    original = np.asarray(arrays["v"], np.float64)
    faces = arrays["f"]
    report = {"before": _audit(original, faces, bed), "collapses": 0}
    if not any(any(x.values()) for x in report["before"].values()):
        report.update(after=report["before"], changed_faces=[], area_by_label_mm2={}, ok=True)
        return arrays, report
    updated = arrays
    for _ in range(4):
        edges = _bad_edges(updated["v"], updated["f"], bed)
        if not edges:
            break
        edit = _Repair(updated, edges)
        for a, b in edges:
            result = edit.repair(a, b)
            if result:
                report[result] += 1
        if not edit.changed:
            break
        updated = {**updated, "v": edit.v, "f": edit.f}
    after = _audit(updated["v"], updated["f"], bed)
    if clusters and any(any(item.values()) for item in after.values()):
        updated, report["cluster_attempt"] = _separate_weld_groups(updated, bed)
        after = _audit(updated["v"], updated["f"], bed)
    report["after"] = after
    moved_v = np.any(updated["v"] != original, axis=1)
    changed = np.flatnonzero(np.any(updated["f"] != faces, axis=1) | np.any(moved_v[updated["f"]], axis=1))
    a = np.linalg.norm(_normals(original, faces[changed]), axis=1) / 2
    b = np.linalg.norm(_normals(updated["v"], updated["f"][changed]), axis=1) / 2
    labels = arrays["l"][changed]
    report["area_by_label_mm2"] = {
        str(k): {"net": float((b[labels == k] - a[labels == k]).sum()),
                 "absolute_row_delta": float(np.abs(b[labels == k] - a[labels == k]).sum())}
        for k in np.unique(labels)
    }
    report["changed_faces"] = changed.tolist()
    report["max_vertex_move_mm"] = float(np.linalg.norm(updated["v"][moved_v] - original[moved_v], axis=1).max(initial=0))
    report["ok"] = not any(any(x.values()) for x in after.values())
    return updated if report["ok"] else arrays, report


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("--report", type=Path)
    p.add_argument("--bed", type=float, nargs=2, default=export_paint.DEFAULT_BED)
    p.add_argument("--clusters", action=argparse.BooleanOptionalAction, default=True,
                   help="try simultaneous separation when local collapses stall")
    a = p.parse_args(argv)
    path = a.report or a.target.with_suffix(".weld.json")
    if a.target.exists() or path.resolve() in (a.source.resolve(), a.target.resolve()):
        p.error("use a fresh output path")
    with np.load(a.source) as source:
        arrays = {key: source[key] for key in source.files}
    out, report = repair(arrays, a.bed, clusters=a.clusters)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"{a.source.name}: {report['before']} -> {report['after']}")
    if not report["ok"]:
        print("Ambiguous topology remains. Output withheld.")
        return 1
    with NamedTemporaryFile(dir=a.target.parent, suffix=".npz", delete=False) as stream:
        temp = Path(stream.name)
    try:
        np.savez_compressed(temp, **out)
        temp.replace(a.target)
    finally:
        temp.unlink(missing_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
