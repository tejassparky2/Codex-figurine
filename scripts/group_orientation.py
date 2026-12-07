"""Plan one intact mesh across a bounded turn and tilt search."""
import numpy as np

import pause_plan


def turn(vertices, degrees):
    """Rotate the whole model about Z without moving its members separately."""
    angle = np.deg2rad(degrees)
    c, s = np.cos(angle), np.sin(angle)
    return np.asarray(vertices) @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])


def plan(vertices, faces, labels, yaw, tilt, heads, margin, gap, layer, normals, face_centres=None):
    oriented = pause_plan.tilt(turn(vertices, yaw), tilt)
    corner_z = oriented[:, 2][faces]
    lo, hi = corner_z.min(1), corner_z.max(1)
    ranges = {}
    for label in np.unique(labels):
        selected = labels == label
        low, high = lo[selected], hi[selected]
        order = np.argsort(low)
        low, high = low[order], high[order]
        reach = np.maximum.accumulate(high)[:-1]
        holes = np.column_stack((reach, low[1:]))
        holes = holes[holes[:, 1] - holes[:, 0] >= 1.]
        ranges[int(label)] = {"z": [float(low[0]), float(high.max())],
                              "gaps": holes.tolist()}
    slots, active = pause_plan.band_counts(lo, hi, labels, layer, margin, float(oriented[:, 2].max()))
    if active.sum(1).max() > heads:
        return None
    allocation = pause_plan.assign_heads_min_pauses(ranges, heads, margin, gap)
    if allocation is None:
        return None
    stops, windows = pause_plan.count_stops(allocation, margin)
    width = min((high - low for low, high, _ in windows), default=float("inf"))
    angle = np.deg2rad(tilt)
    vertical = np.array([0.0, np.sin(angle), np.cos(angle)])
    upness = turn(normals, yaw) @ vertical
    face_up = float(upness.min() if face_centres is None else upness[(turn(face_centres, yaw) @ vertical).argmin()])
    return {"turn": yaw, "tilt": tilt, "stops": stops, "windows": windows,
            "face_up": face_up, "width": width, "plan": allocation,
            "height_mm": float(oriented[:, 2].max()), "colours": slots.tolist()}


def scan(vertices, faces, labels, *, heads=4, margin=0.3, gap=1.0, layer=0.16, cap=2,
         turns=range(-40, 41, 10), tilts=range(-60, -29, 5), face_normals=((0., -1., 0.),),
         face_centres=None):
    """Rank stops, lowest face up-ness, and the tightest stop window."""
    normals = np.asarray(face_normals, dtype=float)
    lengths = np.linalg.norm(normals, axis=1)
    if np.any(lengths == 0) or not np.isfinite(normals).all():
        raise ValueError("face normals must be finite nonzero directions")
    normals = normals / lengths[:, None]
    if face_centres is not None:
        face_centres = np.asarray(face_centres, dtype=float)
        if face_centres.shape != normals.shape or not np.isfinite(face_centres).all():
            raise ValueError("each face normal needs one finite centre in model millimetres")
    best = None
    attempted = []
    for yaw in turns:
        for tilt in tilts:
            candidate = plan(vertices, faces, labels, yaw, tilt, heads, margin, gap, layer, normals, face_centres)
            if candidate is not None and candidate["stops"] <= cap:
                key = (candidate["stops"], -candidate["face_up"], -candidate["width"], abs(yaw), yaw, tilt)
                if best is None or key < best[0]:
                    best = key, candidate
            attempted.append({"turn": yaw, "tilt": tilt, "ok": candidate is not None and candidate["stops"] <= cap,
                              "stops": None if candidate is None else candidate["stops"]})
    return (best[1] if best else None), attempted
