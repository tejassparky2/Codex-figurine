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
from crease_cut import load_decided
from export_paint import DEFAULT_BED
from weld_safe import _audit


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

    return raised, frame


def round_outline(topo, patch, nearby, height, frame):
    """Trace rays from the relief peak and accept a supported, nearly round foot."""
    centre_heights = height(topo.cen[patch])
    high = patch[centre_heights >= max(0.3, np.quantile(centre_heights, 0.83))]
    if len(high) < 3:
        return None
    peak = np.average(topo.cen[high], weights=topo.area[high], axis=0)
    xy = frame[:, :2]
    nearby = nearby[(topo.normal[nearby] @ frame[:, 2]) > 0.15]
    points = topo.V[topo.F[nearby]]
    centres = (topo.cen[nearby] - peak) @ xy
    angle = np.linspace(0., 2 * np.pi, 40, endpoint=False)
    radius = np.arange(0.30, 1.91, 0.04)
    direction = np.column_stack((np.cos(angle), np.sin(angle)))
    probes = (direction[:, None, :] * radius[None, :, None]).reshape(-1, 2)
    if len(points) < 24:
        return None
    _, index = cKDTree(centres).query(probes, k=24)
    local = (points[index] - peak) @ xy
    ab, ac = local[:, :, 1] - local[:, :, 0], local[:, :, 2] - local[:, :, 0]
    ap = probes[:, None] - local[:, :, 0]

    def determinant(u, v):
        return u[..., 0] * v[..., 1] - u[..., 1] * v[..., 0]

    area = determinant(ab, ac)
    safe = np.where(np.abs(area) > 1e-10, area, 1.)
    beta, gamma = determinant(ap, ac) / safe, determinant(ab, ap) / safe
    inside = (np.abs(area) > 1e-10) & (beta >= -1e-8) & (gamma >= -1e-8) & (beta + gamma <= 1 + 1e-8)
    triangles = points[index]
    xyz = (triangles[:, :, 0] + beta[:, :, None] * (triangles[:, :, 1] - triangles[:, :, 0])
           + gamma[:, :, None] * (triangles[:, :, 2] - triangles[:, :, 0]))
    depth = height(xyz.reshape(-1, 3)).reshape(index.shape)
    lifted = np.max(np.where(inside, depth, -np.inf), axis=1).reshape(len(angle), -1)
    foot = (lifted >= -0.25) & (lifted <= 0.115) & (radius >= 0.55)
    good = foot.any(axis=1) & (lifted[:, :7].max(axis=1) > 0.25)
    hits = radius[foot.argmax(axis=1)][good]
    if len(hits) < 30:
        return None
    median = float(np.median(hits))
    if median > 1.45 or np.ptp(np.quantile(hits, [0.15, 0.85])) > 0.40:
        return None
    return peak, xy, median


def preserve_components(topo, labels, original, origin, candidates):
    """Undo isolated holes and unstable fragments introduced by a floor trim."""
    current, area, colour = B.components(topo, labels)
    old_support = np.bincount(current, weights=(labels == original).astype(float), minlength=len(area)) > 0
    adjusted = labels.copy()
    restored = discarded = 0
    for component, detail, shell in candidates:
        patch = origin == component
        kept = np.unique(current[patch & (labels == detail)])
        largest = kept[area[kept].argmax()] if len(kept) else -1
        fragments = kept[kept != largest]
        holes = np.unique(current[patch & (labels == shell)])
        holes = holes[(colour[holes] == shell) & ~old_support[holes]]
        unstable = np.r_[fragments, holes]
        if largest == -1 or (area[unstable] > 0.4).any():
            adjusted[patch] = detail
            restored += 1
            continue
        adjusted[patch & np.isin(current, holes)] = detail
        adjusted[patch & np.isin(current, fragments)] = shell
        discarded += len(fragments)
    return adjusted, {"patches_restored": restored, "tiny_fragments_removed": discarded}


def apply(arrays, profile, external=None, *, guard_components=False, trace_round=False):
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
    components = []
    traced_radii = []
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
            fitted = local_fit(topo, patch, cloth, center, radius)
            if fitted is None:
                continue
            fit, frame = fitted
            depth = fit(topo.cen[patch])
            inside = depth >= 0.12
            fraction = topo.area[patch[inside]].sum() / area[i]
            trace = round_outline(topo, patch, nearby, fit, frame) if trace_round else None
            if trace is None and not 0.65 <= fraction < 0.995:
                continue
            corners = np.unique(f[patch])
            if np.isfinite(field[corners]).any():
                continue
            value = fit(v[corners]) - 0.08
            if trace is not None:
                anchor, xy, rim = trace
                radial = np.linalg.norm((v[corners] - anchor) @ xy, axis=1)
                value = np.minimum(value, rim - radial)
                traced_radii.append(rim)
            field[corners] = value
            candidate[patch] = True
            fill[patch] = shell
            chosen.append(float(area[i]))
            components.append((int(i), detail, shell))
    if not chosen:
        return arrays, {"changed_faces": 0, "reason": "no supported floor spill"}
    names = [k for k, data in arrays.items() if k not in ("v", "f") and data.shape[:1] == (len(f),)]
    v2, f2, mapped, cuts, diagnostics = conforming_cut.split(
        v, f, field, [arrays[k] for k in names] + [candidate, fill, protect, ids], return_info=True)
    result = {**arrays, **dict(zip(names, mapped)), "v": v2, "f": f2}
    trial, target, locked, origin = mapped[-4:]
    shade = np.r_[field, np.zeros(len(v2) - len(v))][f2[trial]].mean(1)
    changed = np.flatnonzero(trial)[shade < -1e-12]
    original = result["l"].copy()
    result["l"][changed] = target[changed]
    new_topo = B.Topo(v2, f2)
    parts_review = {}
    if guard_components:
        result["l"], parts_review = preserve_components(new_topo, result["l"], original, origin, components)
    if not np.array_equal(result["l"][locked], original[locked]):
        raise RuntimeError("garment contour tried to edit a locked face")
    return result, {"changed_faces": int(np.count_nonzero(original != result["l"])),
                    "cut_faces": cuts, "traced_patch_area_mm2": chosen, "component_guard": parts_review,
                    "round_relief_radii_mm": traced_radii,
                    "source_cut": diagnostics, "faces_after": len(f2),
                    "weld": _audit(v2, f2, DEFAULT_BED),
                    "before": count_islands(topo, labels, protect),
                    "after": count_islands(new_topo, result["l"], locked)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("--roles", type=Path, required=True)
    p.add_argument("--job", required=True)
    p.add_argument("--decided", "--protect", dest="decided", type=Path,
                   help="per-face boolean NPY for decisions by earlier stages")
    p.add_argument("--report", type=Path, required=True)
    p.add_argument("--guard-components", action="store_true")
    p.add_argument("--trace-round", action="store_true")
    p.add_argument("--require-safe", action="store_true", help="keep the input if weld or island counts fail")
    a = p.parse_args()
    if a.target.exists() or a.report.exists():
        p.error("use fresh output paths")
    roles = json.loads(a.roles.read_text(encoding="utf-8"))[a.job]
    with np.load(a.source) as source:
        old = {key: source[key] for key in source.files}
    result, report = apply(old, roles, load_decided(a.decided, len(old["l"])),
                           guard_components=a.guard_components, trace_round=a.trace_round)
    if "weld" in report:
        unsafe_weld = any(value for frame in report["weld"].values() for value in frame.values())
        extra_islands = any(report["after"][key] > report["before"][key] for key in ("unprotected", "crumbs"))
        if a.require_safe and (unsafe_weld or extra_islands):
            result = old
            report["withheld"] = True
    with a.target.open("xb") as stream:
        np.savez(stream, **result)
    a.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
