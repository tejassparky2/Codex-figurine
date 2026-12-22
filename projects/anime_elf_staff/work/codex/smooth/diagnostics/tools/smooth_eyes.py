"""Refine and smooth the eye colour contours without moving the A10 sculpt."""
from pathlib import Path
import sys
import shutil
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from scipy.sparse import csr_matrix

OUT = Path(__file__).resolve().parents[2]
PRIOR = OUT.parent
sys.path.insert(0, str(PRIOR / "diagnostics/tools"))
import recolour as base
from front_trace import FrontTrace
from recolour import (ATTR, BLACK, IRIS, LASH, OUTSIDE, SKIN, SCLERA, WHITE, areas,
                      conforming_cut, edge_stats, local_faces, measure, rv, sample)
from decal_refine import refine

WORK = PRIOR.parent
DIAG = OUT / "diagnostics"
DIAG.mkdir(exist_ok=True)
log = base.log


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def clay_fields(eye, points):
    outer, aperture, depth = eye.field(points)
    p = eye.cam.project(points)
    # The broad lower edge in the art is white against skin. Keep the black
    # on the discrete protruding lashes, and taper away the old outlined rim.
    if eye.name == "eye_L":
        no_rim = smoothstep((p[:, 0] - 230.0) / 38.0) * smoothstep((p[:, 1] - 457.0) / 22.0)
    else:
        no_rim = smoothstep((350.0 - p[:, 0]) / 36.0) * smoothstep((p[:, 1] - 445.0) / 25.0)
    outer = outer + no_rim * (aperture - outer)
    # The near-profile clay trace sees the sides of the three lower bumps.
    # Include their footprints where the frontal trace cannot see the wall.
    side, surface, rim, _, _ = eye.high[0]
    q = side.project(points)
    seen = q[:, 2] - sample(surface, q, 0.0)
    if eye.name == "eye_L":
        bulbs = ((208, 403, 22, 14), (220, 450, 19, 12), (236, 485, 14, 13))
    else:
        bulbs = ((448, 455, 21, 15), (397, 485, 19, 15), (344, 515, 15, 15))
    clip = np.minimum.reduce([
        (np.hypot((q[:, 0] - x) / sx, (q[:, 1] - y) / sy) - 1.0) * 0.3
        for x, y, sx, sy in bulbs
    ])
    footprint = np.maximum.reduce((sample(rim, q, 10.0) + 0.005, clip, seen - 0.30))
    outer = np.minimum(outer, footprint)
    return outer, aperture, depth


def front_fields(eye, points):
    rim, aperture, trust = eye.front_fit.values(eye, points)
    x, y = eye.front_cam.project(points)[:, :2].T
    if eye.name == "eye_L":
        no_rim = smoothstep((x - 235.0) / 30.0) * smoothstep((y - 427.0) / 15.0)
    else:
        no_rim = smoothstep((815.0 - x) / 35.0) * smoothstep((y - 438.0) / 19.0)
    rim = rim + no_rim * (aperture - rim)
    return rim, aperture, trust


def gather(eye, vertices, faces):
    keep = np.flatnonzero(local_faces(eye, vertices, faces))
    ids, locator = np.unique(faces[keep], return_inverse=True)
    points = vertices[ids]
    triangles = locator.reshape(-1, 3)
    return keep, ids, points, triangles


def refine_boundaries(V, F, eyes):
    """Shorten coarse clay edges around the contour before cutting them."""
    source = np.arange(len(F), dtype=np.int32)
    counts = []
    for max_edge in (0.145, 0.095, 0.075):
        marked = np.zeros(len(F), bool)
        for eye in eyes:
            face_idx, _, P, T = gather(eye, V, F)
            raw = clay_fields(eye, P)[:2]
            rim, ap, trust = front_fields(eye, P)
            fields = [(1 - trust) * a + trust * f for a, f in zip(raw, (rim, ap))]
            near = np.zeros(len(T), bool)
            for field in fields:
                at = field[T]
                near |= (at.min(axis=1) < 0.13) & (at.max(axis=1) > -0.13)
            Q = P[T]
            long = np.linalg.norm(Q - np.roll(Q, 1, axis=1), axis=-1).max(axis=1) > max_edge
            c = Q.mean(axis=1)
            _, d = eye.radial(c)
            # Avoid subdividing the catchlight and its original round cut.
            marked[face_idx] = near & long & (d > eye.catch_radius + 0.25)
        if marked.any():
            counts.append(int(marked.sum()))
            V, F, source, _ = refine(V, F, source, source, marked)
        log("boundary refinement", max_edge, int(marked.sum()), len(F))
    return V, F, source, counts


def smooth_on_surface(P, T, scalar, sigma, limit):
    """Diffuse the contour along adjacent clay triangles in a narrow band."""
    edges = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    n = len(P)
    keys = np.unique(edges[:, 0].astype(np.int64) * n + edges[:, 1])
    a, b = divmod(keys, n)
    d2 = np.square(P[a] - P[b]).sum(axis=1)
    tri_area = areas(P, T)
    mass = np.bincount(T.ravel(), np.repeat(tri_area / 3, 3), minlength=n)
    x, y = np.r_[a, b], np.r_[b, a]
    lens = np.r_[d2, d2]
    weight = mass[y] / (lens + 0.030**2)
    total = np.bincount(x, weight, minlength=n)
    normalized = weight / np.maximum(total[x], 1e-12)
    avg_d2 = np.bincount(x, normalized * lens, minlength=n)
    G = csr_matrix((normalized, (x, y)), shape=(n, n))
    q = np.clip(scalar, -0.36, 0.36)
    z = q.copy()
    # Steps scale by measured local spacing so dense parts do not get
    # systematically less smoothing than coarse parts.
    band = 1 - smoothstep((np.abs(scalar) - 0.15) / 0.19)
    passes = 54
    step = np.minimum(0.48, 2 * sigma**2 / (passes * np.maximum(avg_d2, 1e-9))) * band
    for _ in range(passes):
        z += step * (G @ z - z)
        z = np.clip(z, q - limit, q + limit)
    return np.where(np.abs(scalar) < 0.34, z, scalar)


def cut_clay(V, F, attributes, eye, kind):
    _, ids, points, triangles = gather(eye, V, F)
    outer, aperture, _ = clay_fields(eye, points)
    if kind == "aperture":
        scalar = smooth_on_surface(points, triangles, aperture, sigma=0.053, limit=0.056)
        _, ap_front, strength = front_fields(eye, points)
        scalar = (1 - strength) * scalar + strength * ap_front
    elif kind == "lash":
        scalar = smooth_on_surface(points, triangles, outer, sigma=0.068, limit=0.067)
        rim_front, _, strength = front_fields(eye, points)
        scalar = (1 - strength) * scalar + strength * rim_front
    else:
        rd, _ = eye.radial(points)
        f = attributes[-2]
        valid = np.zeros(len(V), bool)
        valid[F[f].ravel()] = True
        scalar = np.where(valid[ids], rd, np.nan)
    S = np.full(len(V), np.nan)
    S[ids] = scalar
    n = len(V)
    V, F, attributes, count = conforming_cut.split(V, F, S, attributes, tmin=0.007)
    # A newly introduced vertex is on this cut. Read the side from the
    # interpolated field on the triangle, not a new ray cast at its center.
    # That second ray cast was able to switch signs near steep walls.
    S = np.r_[S, np.zeros(len(V) - n)]
    c = S[F]
    inside = (np.nan_to_num(c).sum(axis=1) < -1e-10) & (np.isfinite(c).sum(axis=1) >= 2)
    return V, F, attributes, inside, count


def apply(A10, eyes):
    original = A10["l"]
    V, F, source, refinement = refine_boundaries(A10["v"].astype(float), A10["f"].astype(np.int64), eyes)
    assert abs(areas(V, F).sum() - areas(A10["v"].astype(float), A10["f"]).sum()) < 0.002
    attrs = [A10[k][source] for k in ATTR] + [source]
    class_names = {}
    measurements = {}
    for eye in eyes:
        V, F, attrs, aperture, cut_a = cut_clay(V, F, attrs, eye, "aperture")
        attrs.append(aperture)
        V, F, attrs, lash, cut_b = cut_clay(V, F, attrs, eye, "lash")
        attrs.append(lash)
        V, F, attrs, disc, cut_c = cut_clay(V, F, attrs, eye, "iris")
        ap, outer = attrs[-2:]
        del attrs[-2:]
        idx = np.flatnonzero(local_faces(eye, V, F))
        triangles = F[idx]
        P = V[triangles].astype(np.float32).mean(axis=1)
        raw_labels = original[attrs[5][idx]]
        rad, _ = eye.radial(P)
        _, catch = eye.regions(V, triangles, raw_labels)
        outside, _, depth = clay_fields(eye, P)
        p = eye.cam.project(P)
        near = (depth < 1.20) & (p[:, 1] < 545) & (outside < 0.90)
        labels = attrs[0]
        selected = labels[idx].copy()
        classes = np.zeros(len(idx), np.uint8)
        classes[near] = OUTSIDE
        classes[outer[idx] & near] = LASH
        classes[ap[idx] & near] = SCLERA
        classes[(ap[idx] & near & disc[idx]) | catch] = IRIS
        selected[(classes == OUTSIDE) & (selected == BLACK)] = SKIN
        if eye.name == "eye_L":
            q = eye.side.project(P)
            fleck = (((q[:, 0] - 91) / 14) ** 2 + ((q[:, 1] - 352) / 25) ** 2 < 1
                     ) & (q[:, 2] - sample(eye.front_alt, q, 0.0) < 0.21)
            selected[(classes <= 0) & fleck & (selected == WHITE)] = SKIN
            selected[(classes == OUTSIDE) & fleck & (selected == WHITE)] = SKIN
        selected[classes == LASH] = BLACK
        selected[classes == SCLERA] = WHITE
        selected[(classes == IRIS) & ~catch] = BLACK
        selected[catch] = WHITE
        tidy = base.tidy_components(eye, V, triangles, selected, classes)
        classes[tidy != 0] = tidy[tidy != 0]
        selected[tidy == LASH] = BLACK
        selected[tidy == OUTSIDE] = SKIN
        touched = selected != labels[idx]
        labels[idx] = selected
        attrs[4][idx[touched]] = True
        # Keep a face-aligned copy of the independently traced destinations
        # through the other eye's cuts for a post-save audit.
        field = np.zeros(len(F), np.uint8)
        field[idx] = classes
        attrs.append(field)
        class_names[eye.name] = len(attrs) - 1
        measurements[eye.name] = {"aperture cuts": cut_a, "lash cuts": cut_b, "iris cuts": cut_c}
        log(eye.name, measurements[eye.name], measure(areas(V, triangles), classes, selected))
    return V, F, attrs, class_names, refinement, measurements


def render(V, F, L, earlier):
    staff = np.load(WORK / "staff_a5.npz")
    sl = staff["l"].copy()
    sl[np.isin(staff["kind"], [2, 3])] = 3

    def make(vertices, faces, labels):
        labels = labels.copy()
        labels[labels == 5] = 3
        return rv.Look(np.vstack([vertices, staff["v"]]), np.vstack([faces, staff["f"] + len(vertices)]), np.r_[labels, sl])

    main = make(V, F, L)
    previous = make(*(earlier[k] for k in ("v", "f", "l")))
    ctr = base.O - 3.0 * base.B
    shot = dict(yaw=0, elev=0, W=1100, Hh=900)
    front, _ = main.shot(ctr, 17, mode="lit", **shot)
    front.save(DIAG / "face_front_original_lighting.png")
    crop = (122, 198, 938, 509)
    grey, _ = main.shot(ctr, 17, mode="grey", **shot)
    before, _ = previous.shot(ctr, 17, mode="flat", **shot)
    after, _ = main.shot(ctr, 17, mode="flat", **shot)
    before.save(DIAG / "before_flat.png")
    after.save(DIAG / "after_flat.png")
    art = Image.open(WORK / "renders/a3_art_eyes.png").convert("RGB")
    tile_w, tile_h = 900, 460
    board = Image.new("RGB", (tile_w * 2, tile_h * 2), (248, 248, 245))
    draw = ImageDraw.Draw(board)
    title = ImageFont.truetype("arial.ttf", 25)
    for i, (im, title_text) in enumerate(((art, "Approved art"), (grey.crop(crop), "Clay sculpt"),
                                           (before.crop(crop), "Previous colour cuts"), (after.crop(crop), "Smoothed colour cuts"))):
        x, y = (i % 2) * tile_w, (i // 2) * tile_h
        im = im.copy()
        ratio = min((tile_w - 26) / im.width, (tile_h - 45) / im.height)
        im = im.resize(tuple(round(ratio * s) for s in im.size), Image.Resampling.LANCZOS)
        draw.text((x + 14, y + 10), title_text, fill=(30, 33, 32), font=title)
        board.paste(im, (x + (tile_w - im.width) // 2, y + 45 + (tile_h - 45 - im.height) // 2))
    board.save(OUT / "art_vs_model.png")
    for name, eye in base.EYES.items():
        x, y = eye["iris_c_ab"]
        p = base.O + x * base.U + y * base.B + 0.5 * base.N
        tiles = []
        for m in ("grey", "flat", "lit"):
            for yaw in (0, -35, 35, -60, 60):
                im, _ = main.shot(p, 6.4, yaw, 0, W=420, Hh=340, mode=m, ss=2)
                tiles.append(rv.label(im, f"{name}  {m}  yaw {yaw:+d}"))
        rv.grid(tiles, 5).save(DIAG / f"{name}_views.png")
    return before, after


def main():
    import json
    original = np.load(WORK / "figure_a10.npz")
    prior = np.load(PRIOR / "figure_codex.npz")
    look = rv.Look(*(original[k] for k in ("v", "f", "l")))
    for name, yaw in base.YAW.items():
        filename = f"{name}_{yaw}_a10.png"
        shutil.copyfile(PRIOR / "diagnostics" / filename, DIAG / filename)
    base.DIAG = DIAG
    eyes = [base.Eye(n, original["v"], original["f"], original["l"], look) for n in base.EYES]
    del look
    pv, pf, pl = (prior[k] for k in ("v", "f", "l"))
    prior_look = rv.Look(pv, pf, pl)
    sc = FrontTrace.SCALE
    prior_ids, _ = prior_look.ids(base.O - 3 * base.B, 17, 0, 0, 1100 * sc, 900 * sc)
    for eye in eyes:
        eye.front_fit = FrontTrace(eye, pv, pf, pl, prior_ids)
    del prior_look, prior_ids
    V, F, attrs, classes, refined, results = apply(original, eyes)
    V = V.astype(np.float32)
    F = F.astype(np.int32)
    topology = edge_stats(F, len(V))
    assert np.array_equal(V[:len(original["v"])], original["v"])
    assert topology == {"open": 0, "nonmanifold": 0}
    assert np.all(areas(V, F) > 0)
    assert abs(areas(V, F).sum(dtype=np.float64) - areas(original["v"], original["f"]).sum(dtype=np.float64)) < 0.025
    for name, idx in classes.items():
        a = measure(areas(V, F), attrs[idx], attrs[0])
        for key in ("skin inside ring", "skin or white inside lash", "off-iris black inside ring"):
            assert a[key] == 0.0, (name, key, a[key])
        results[name].update(a)
    for k in ("rgb", "parent", "kind"):
        assert np.array_equal(attrs[ATTR.index(k)], original[k][attrs[5]])
    np.savez(OUT / "figure_codex.npz", v=V, f=F, **dict(zip(ATTR, attrs[:5])))
    np.savez_compressed(DIAG / "classified_regions.npz", **{n: attrs[i] for n, i in classes.items()})
    results["triangles"] = len(F)
    results["vertices"] = len(V)
    results["topology"] = topology
    results["refined faces by pass"] = refined
    (DIAG / "checks.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    log(results)
    render(V, F, attrs[0], prior)


if __name__ == "__main__":
    main()






