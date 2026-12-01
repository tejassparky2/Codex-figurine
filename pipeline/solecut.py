"""Flat soles: an exact plane cut through the bottom of a standing model (RULES 5.7, owner 2026-11-30).

Figures glued to a base need flat soles: curved soles print on supports and will not glue (army couple: 306 mm2
within 0.6 mm of the floor).  The cut splits the triangles that cross z = h (shared edge points, so the result stays
watertight), drops everything below, and closes the section with a flat cap triangulated on the section's own
vertices (manifold3d.triangulate adds none).  No vertex is welded or moved; `parent` maps every face back to the
input face (-1 on the cap), so labels and any other per-face array carry over exactly.

Cut the WHOLE model before the per-person split, so every person stands on the same floor.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from . import rules as R

_SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))
import meshops  # noqa: E402

MAX_CUT_MM = 1.5            # owner 2026-11-30: plane-cut the bottom 1-1.5 mm
SNAP_MM = 1e-6


def _edge_points(V, d, a, b):
    """Point of edge a-b on the plane d = 0 (a kept, b dropped).  One id per undirected edge; an `a` that lies ON
    the plane is reused, so no duplicate vertex appears."""
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    key = lo.astype(np.int64) * (len(V) + 1) + hi
    uk, inv = np.unique(key, return_inverse=True)
    ulo, uhi = uk // (len(V) + 1), uk % (len(V) + 1)
    t = d[ulo] / (d[ulo] - d[uhi])
    P = V[ulo] + (V[uhi] - V[ulo]) * t[:, None]
    ids = len(V) + np.arange(len(uk))
    on = np.where(d[ulo] == 0, ulo, np.where(d[uhi] == 0, uhi, -1))
    ids = np.where(on >= 0, on, ids)
    return P, ids[inv], ids


def plane_cut(V, F, h, axis=2):
    """Keep the part of a closed mesh with coordinate >= h.  Returns dict(v, f, parent, cap, loops, open_before)."""
    import manifold3d as m3
    V = np.asarray(V, float)
    F = np.asarray(F, np.int64)
    d = V[:, axis] - h
    d[np.abs(d) < SNAP_MM] = 0.0
    inside = d >= 0
    k = inside[F].sum(1)
    keep = np.flatnonzero(k == 3)
    tris, par = [F[keep]], [keep]
    newP = np.zeros((0, 3))
    one, two = np.flatnonzero(k == 1), np.flatnonzero(k == 2)
    if len(one) or len(two):
        f1 = F[one]
        r1 = np.argmax(inside[f1], 1)                                   # the kept vertex first
        f1 = np.take_along_axis(f1, (r1[:, None] + np.arange(3)) % 3, 1)
        f2 = F[two]
        r2 = np.argmin(inside[f2], 1)                                   # the dropped vertex last
        f2 = np.take_along_axis(f2, (r2[:, None] + 1 + np.arange(3)) % 3, 1)
        ea = np.r_[f1[:, 0], f1[:, 0], f2[:, 1], f2[:, 0]]
        eb = np.r_[f1[:, 1], f1[:, 2], f2[:, 2], f2[:, 2]]
        newP, pid, _ = _edge_points(V, d, ea, eb)
        n1, n2 = len(f1), len(f2)
        pab, pac = pid[:n1], pid[n1:2 * n1]
        pbc, pca = pid[2 * n1:2 * n1 + n2], pid[2 * n1 + n2:]
        tris += [np.c_[f1[:, 0], pab, pac], np.c_[f2[:, 0], f2[:, 1], pbc], np.c_[f2[:, 0], pbc, pca]]
        par += [one, two, two]
    V2 = np.vstack([V, newP])
    F2 = np.vstack(tris)
    parent = np.concatenate(par)
    ok = (F2[:, 0] != F2[:, 1]) & (F2[:, 1] != F2[:, 2]) & (F2[:, 2] != F2[:, 0])
    F2, parent = F2[ok], parent[ok]
    # ---- the section: open half-edges of what is left, walked into loops
    he = np.vstack([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]])
    key = he[:, 0] * (len(V2) + 1) + he[:, 1]
    rkey = he[:, 1] * (len(V2) + 1) + he[:, 0]
    openh = he[~np.isin(key, rkey)]
    on_plane = np.abs(V2[openh, axis] - h).max(1) < 1e-5 if len(openh) else np.zeros(0, bool)
    open_before = int((~on_plane).sum())                               # holes the input already had
    sec = openh[on_plane]
    nxt = {}
    for u, v in sec[:, ::-1].tolist():                                 # cap half-edges run the other way
        nxt.setdefault(u, []).append(v)
    loops = []
    while nxt:
        s = next(iter(nxt))
        lp, u = [s], s
        while True:
            w = nxt[u].pop()
            if not nxt[u]:
                del nxt[u]
            if w == s:
                break
            lp.append(w)
            u = w
            if u not in nxt:
                raise ValueError("plane cut: the section does not close (the input mesh is open at the plane)")
        loops.append(np.array(lp))
    cap_f = np.zeros((0, 3), np.int64)
    if loops:
        ax2 = [i for i in range(3) if i != axis]
        polys = [V2[lp][:, ax2] for lp in loops]
        ids = np.concatenate(loops)
        area = sum(0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) for p in polys)
        flip = area < 0                                                # triangulate wants CCW outer loops
        if flip:
            polys = [p[::-1] for p in polys]
            ids = np.concatenate([lp[::-1] for lp in loops])
        tri = np.asarray(m3.triangulate([np.ascontiguousarray(p, np.float64) for p in polys]), np.int64).reshape(-1, 3)
        cap_f = ids[tri]
        if flip:
            cap_f = cap_f[:, ::-1]
    F3 = np.vstack([F2, cap_f])
    cap = np.r_[np.zeros(len(F2), bool), np.ones(len(cap_f), bool)]
    parent = np.r_[parent, np.full(len(cap_f), -1)]
    used = np.unique(F3)
    remap = np.full(len(V2), -1)
    remap[used] = np.arange(len(used))
    return {"v": V2[used], "f": remap[F3], "parent": parent, "cap": cap, "loops": len(loops),
            "open_before": open_before}


def cap_labels(V, F, cap, lab):
    """Cap faces take the label of the nearest real face (the sole colour)."""
    lab = np.asarray(lab).copy()
    if cap.any() and (~cap).any():
        c = V[F].mean(1)
        _, j = cKDTree(c[~cap]).query(c[cap])
        lab[cap] = lab[~cap][j]
    return lab


def contact(V, F, near=0.6, foot=1.5, ppm=4.0):
    """Floor contact of a model standing on z = 0, by rasterising TRIANGLES (a cap has few, large ones): mm2 of
    downward faces within `near` of the floor, over the footprint (downward faces starting within `foot`).  The two
    bands are the ones measured on the army couple (306 mm2 / 546 mm2, would not glue)."""
    import cv2
    P = V[F]
    zmin, zmax = P[:, :, 2].min(1), P[:, :, 2].max(1)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    down = n[:, 2] < -0.5 * np.linalg.norm(n, axis=1)
    lo = V[:, :2].min(0) - 1
    size = np.ceil((V[:, :2].max(0) + 1 - lo) * ppm).astype(int)

    def raster(sel):
        im = np.zeros((size[1], size[0]), np.uint8)
        pts = ((P[sel][:, :, :2] - lo) * ppm).round().astype(np.int32)
        for i in range(0, len(pts), 20000):
            cv2.fillPoly(im, list(pts[i:i + 20000]), 255)
        return im > 0

    footp = raster(down & (zmin < foot))
    touch = raster(down & (zmax <= near)) & footp
    f_mm2, c_mm2 = footp.sum() / ppm ** 2, touch.sum() / ppm ** 2
    return {"footprint_mm2": round(float(f_mm2), 1), "contact_mm2": round(float(c_mm2), 1),
            "contact_share": round(float(c_mm2 / f_mm2), 3) if f_mm2 else 0.0}


def flatten(V, F, arrays=None, cut_mm=None, max_cut=MAX_CUT_MM, target=R.SOLE_CONTACT_MIN, log=print):
    """Cut the soles flat when they are not.  arrays: {name: per-face array} carried through (`l` gets cap labels).
    Returns (dict with v, f, parent, cap + the arrays, report).  report['ok'] is False when the soles are still under
    `target` after the deepest allowed cut: the owner decides (deeper cut, or sand and glue)."""
    from . import intake as IN
    V = np.asarray(V, float).copy()
    V[:, 2] -= V[:, 2].min()
    F = np.asarray(F, np.int64)
    before = contact(V, F)
    before["flat_enough"] = before["contact_share"] >= target
    if not before["flat_enough"]:
        before["cut_mm_for_80pct"] = IN.soles(V, F).get("cut_mm_for_80pct")
    rep = {"before": before, "cut_mm": 0.0}
    arrays = dict(arrays or {})
    rep["forced"] = cut_mm is not None
    if cut_mm is None:
        if before.get("flat_enough"):
            cut_mm = 0.0
        else:
            want = before.get("cut_mm_for_80pct")
            cut_mm = max_cut if want is None else min(float(want), max_cut)
    if cut_mm <= 0:
        out = {"v": V, "f": F, "parent": np.arange(len(F)), "cap": np.zeros(len(F), bool), **arrays}
        rep.update(after=before, ok=bool(before.get("flat_enough")), faces=len(F))
        return out, rep
    forced = rep.get("forced", False)
    while True:                                   # the estimate can fall just short (79.5 %): step deeper, re-measure
        c = plane_cut(V, F, cut_mm)
        v2 = c["v"].copy()
        v2[:, 2] -= cut_mm
        if forced or cut_mm >= max_cut - 1e-9 or contact(v2, c["f"])["contact_share"] >= target:
            break
        cut_mm = min(round(cut_mm + 0.2, 2), max_cut)
    out = {"v": v2, "f": c["f"], "parent": c["parent"], "cap": c["cap"]}
    safe = np.where(c["parent"] >= 0, c["parent"], 0)
    for name, arr in arrays.items():
        arr = np.asarray(arr)
        if len(arr) != len(F):
            out[name] = arr
            continue
        a2 = arr[safe]
        if name == "parent":                                            # compose with an earlier split's parent
            a2 = np.where(c["cap"], -1, a2)
        elif name == "l":
            a2 = cap_labels(v2, c["f"], c["cap"], a2)
        elif a2.dtype == bool:
            a2 = a2 & ~c["cap"]
        else:
            a2 = cap_labels(v2, c["f"], c["cap"], a2)
        out[name] = a2
    if "parent" not in arrays:
        out["parent"] = c["parent"]
    after = contact(v2, c["f"])
    _, area = meshops.face_normals_areas(v2, c["f"])
    rep.update(cut_mm=float(cut_mm), after=after, faces=int(len(c["f"])), cap_faces=int(c["cap"].sum()),
               cap_mm2=round(float(area[c["cap"]].sum()), 1), loops=c["loops"],
               open_edges=meshops.open_edge_count(c["f"], len(v2)), bodies=meshops.body_count(c["f"], len(v2)),
               open_before=c["open_before"])
    rep["ok"] = bool(after.get("contact_share", 0) >= target and rep["open_edges"] == 0)
    log(f"soles: contact {before.get('contact_share')} -> {after.get('contact_share')} after a {cut_mm:.1f} mm cut; "
        f"cap {rep['cap_mm2']} mm2 in {c['loops']} loop(s); open edges {rep['open_edges']}, bodies {rep['bodies']}")
    return out, rep
