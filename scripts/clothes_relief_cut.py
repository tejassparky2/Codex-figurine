"""Trim flat cloth-colour spill from a raised garment accent, preserving its relief."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import boundary as B, conforming_cut
from clothes_edge_cut import count_islands, design_lock


def local_fit(topo, patch, cloth, center, radius):
    side = topo.normal[cloth]
    normal = np.average(topo.normal[patch], axis=0, weights=topo.area[patch])
    norm = np.linalg.norm(normal)
    if norm < 0.5:
        return None
    normal /= norm
    cloth = cloth[(side @ normal) > 0.75]
    if len(cloth) < 12:
        return None
    axis = np.eye(3)[np.argmin(np.abs(normal))]
    u = np.cross(normal, axis)
    u /= np.linalg.norm(u)
    frame = np.column_stack((u, np.cross(normal, u), normal))

    def coords(points):
        local = (points - center) @ frame
        x, y, z = local.T
        return np.column_stack((np.ones(len(x)), x, y, x * x, x * y, y * y)), z

    xy, depth = coords(topo.cen[cloth])
    weights = np.sqrt(topo.area[cloth] * np.exp(-np.sum(xy[:, 1:3] ** 2, axis=1) / radius ** 2))
    use = np.ones(len(depth), dtype=bool)
    for _ in range(3):
        if use.sum() < 12:
            return None
        coef = np.linalg.lstsq(xy[use] * weights[use, None], depth[use] * weights[use], rcond=None)[0]
        residual = depth - xy @ coef
        use = np.abs(residual) <= 0.12
    if use.mean() < 0.65:
        return None

    def raised(points):
        xy, depth = coords(points)
        return depth - xy @ coef

    return raised


def apply(arrays, profile, external=None):
    v, f, labels = (arrays[k] for k in ("v", "f", "l"))
    roles = profile.get("relief_pairs", [])
    if not roles:
        return arrays, {"changed_faces": 0, "reason": "no garment accent in the palette roles"}
    protect = design_lock(arrays, external)
    topo = B.Topo(v, f)
    ids, area, colours = B.components(topo, labels)
    border = ids[topo.fa] != ids[topo.fb]
    fa, fb = topo.fa[border], topo.fb[border]
    tree = cKDTree(topo.cen)
    field = np.full(len(v), np.nan)
    candidate = np.zeros(len(f), dtype=bool)
    fill = labels.copy()
    chosen = []
    for detail, shell in roles:
        for i in np.flatnonzero((colours == detail) & (area >= 0.8) & (area <= 15.0)):
            patch = np.flatnonzero(ids == i)
            if protect[patch].any():
                continue
            around = np.r_[labels[fa[ids[fb] == i]], labels[fb[ids[fa] == i]]]
            if not len(around) or np.count_nonzero(around == shell) < 0.95 * len(around):
                continue
            center = np.average(topo.cen[patch], axis=0, weights=topo.area[patch])
            radius = 2.5 + float(np.sqrt(area[i] / np.pi))
            nearby = np.asarray(tree.query_ball_point(center, radius), dtype=np.int64)
            cloth = nearby[(labels[nearby] == shell) & (np.linalg.norm(topo.cen[nearby] - center, axis=1) >= 1.1)]
            fit = local_fit(topo, patch, cloth, center, radius)
            if fit is None:
                continue
            depth = fit(topo.cen[patch])
            inside = depth >= 0.12
            fraction = topo.area[patch[inside]].sum() / area[i]
            if not 0.65 <= fraction < 0.995:
                continue
            corners = np.unique(f[patch])
            if np.isfinite(field[corners]).any():
                continue
            field[corners] = fit(v[corners]) - 0.08
            candidate[patch] = True
            fill[patch] = shell
            chosen.append(float(area[i]))
    if not chosen:
        return arrays, {"changed_faces": 0, "reason": "no supported floor spill"}
    names = [k for k, data in arrays.items() if k not in ("v", "f") and data.shape[:1] == (len(f),)]
    v2, f2, mapped, cuts, diagnostics = conforming_cut.split(
        v, f, field, [arrays[k] for k in names] + [candidate, fill, protect], return_info=True)
    result = {**arrays, **dict(zip(names, mapped)), "v": v2, "f": f2}
    trial, target, locked = mapped[-3:]
    shade = np.r_[field, np.zeros(len(v2) - len(v))][f2[trial]].mean(1)
    changed = np.flatnonzero(trial)[shade < -1e-12]
    result["l"][changed] = target[changed]
    return result, {"changed_faces": len(changed), "cut_faces": cuts, "traced_patch_area_mm2": chosen,
                    "source_cut": diagnostics, "faces_after": len(f2),
                    "before": count_islands(topo, labels, protect),
                    "after": count_islands(B.Topo(v2, f2), result["l"], locked)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("--roles", type=Path, required=True)
    p.add_argument("--job", required=True)
    p.add_argument("--protect", type=Path)
    p.add_argument("--report", type=Path, required=True)
    a = p.parse_args()
    if a.target.exists() or a.report.exists():
        p.error("use fresh output paths")
    roles = json.loads(a.roles.read_text(encoding="utf-8"))[a.job]
    with np.load(a.source) as source:
        old = {key: source[key] for key in source.files}
    result, report = apply(old, roles, np.load(a.protect) if a.protect else None)
    with a.target.open("xb") as stream:
        np.savez(stream, **result)
    a.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
