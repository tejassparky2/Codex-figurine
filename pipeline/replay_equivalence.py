"""Compare paint on restored replay inputs in their prepared print frame."""
from __future__ import annotations

import hashlib

import numpy as np

# One tenth of the 0.4 mm nozzle in the archived U1 benchmark.
POSITION_MM = 0.04
MAX_PAINT_MM2 = 0.5
MAX_PAINT_FRACTION = 0.001
MAX_UNMATCHED_FRACTION = 0.001
BARYCENTRIC = np.array([[2/3, 1/6, 1/6], [1/6, 2/3, 1/6], [1/6, 1/6, 2/3]])


def paint_hash(path):
    """Fingerprint prepared geometry and label values regardless of NPZ packing."""
    digest = hashlib.sha256()
    with np.load(path) as arrays:
        for name, dtype in (("v", "<f8"), ("f", "<i8"), ("l", "<i8")):
            value = arrays[name]
            digest.update(f"{name}:{value.shape}".encode("ascii"))
            for first in range(0, len(value), 100_000):
                rows = np.ascontiguousarray(value[first:first + 100_000], dtype=dtype)
                digest.update(memoryview(rows).cast("B"))
    return digest.hexdigest()


def _match_surface(scene, points, normals):
    """Probe from both sides at short range before looking past a small offset."""
    count = len(points)
    matched = np.full(count, -1, dtype=np.int64)
    distance = np.full(count, np.inf)
    for offset in (0.0005, POSITION_MM + 0.001):
        unpaired = np.flatnonzero(matched < 0)
        if not len(unpaired):
            break
        expected = normals[unpaired]
        for side in (1, -1):
            toward = expected * side
            start = points[unpaired] - toward * offset
            ray = scene.run(start.astype(np.float32), toward.astype(np.float32), output=1)
            ids = ray["primID"]
            depth = np.abs(ray["tfar"] - offset)
            ray_normal = ray["Ng"]
            cosine = np.einsum("ij,ij->i", ray_normal, expected)
            hit = ((ids >= 0) & (depth <= min(offset, POSITION_MM)) & (depth < distance[unpaired])
                   & (cosine > 0.85 * np.linalg.norm(ray_normal, axis=1)))
            matched[unpaired[hit]] = ids[hit]
            distance[unpaired[hit]] = depth[hit]
    return matched


def directional(source, target):
    """Measure the area assigned to the same material in one direction."""
    from embreex.rtcore_scene import EmbreeScene
    from embreex.mesh_construction import TriangleMesh

    scene = EmbreeScene()
    vertices = np.asarray(target["v"], np.float32)
    faces = np.asarray(target["f"], np.int32)
    TriangleMesh(scene, vertices, faces)
    colors = target["l"]
    total = missing = paint = 0.0
    F, V, L = (source[k] for k in ("f", "v", "l"))
    for start in range(0, len(F), 100_000):
        end = start + 100_000
        tri = V[F[start:end]].astype(np.float64)
        normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        length = np.linalg.norm(normals, axis=1)
        unit = normals / np.maximum(length, 1e-30)[:, None]
        normals = np.repeat(unit, len(BARYCENTRIC), axis=0)
        points = np.einsum("bi,fij->fbj", BARYCENTRIC, tri).reshape(-1, 3)
        ids = _match_surface(scene, points, normals)
        hit = ids >= 0
        weight = np.repeat(length * (0.5 / len(BARYCENTRIC)), len(BARYCENTRIC))
        same = colors[ids.clip(0)] == np.repeat(L[start:end], len(BARYCENTRIC))
        total += weight.sum()
        missing += weight[~hit].sum()
        paint += weight[hit & ~same].sum()
    if not np.isfinite(total) or total <= 0:
        raise ValueError("cannot match an empty or invalid painted surface")
    return {"area_mm2": float(total), "unmatched_mm2": float(missing), "different_paint_mm2": float(paint)}


def compare(old, new):
    """Allow packaging changes and nearly identical geometry with equivalent paint."""
    with np.load(old) as before, np.load(new) as after:
        a, b = ({k: z[k] for k in ("v", "f", "l")} for z in (before, after))
    if all(np.array_equal(a[k], b[k]) for k in a):
        return {"method": "identical v/f/l arrays", "accepted": True}
    samples = {"old_to_new": directional(a, b), "new_to_old": directional(b, a)}
    accepted = all(
        s["unmatched_mm2"] / s["area_mm2"] <= MAX_UNMATCHED_FRACTION
        and s["different_paint_mm2"] <= min(MAX_PAINT_MM2, MAX_PAINT_FRACTION * s["area_mm2"])
        for s in samples.values()
    )
    return {"method": "three barycentric samples per face, paired normal rays both ways", "accepted": accepted,
            "position_mm": POSITION_MM, "max_unmatched_fraction": MAX_UNMATCHED_FRACTION,
            "max_paint_mm2": MAX_PAINT_MM2, "max_paint_fraction": MAX_PAINT_FRACTION, **samples}
