import time

from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from traces import *

start = time.monotonic()
SKIN, BLACK, WHITE = 0, 1, 2
LASH, SCLERA, IRIS, OUTSIDE = 1, 2, 3, 4
DIST_PER_PIXEL = 2 * HALF / W
ATTR = ("l", "rgb", "parent", "kind", "protect")


def log(*msg):
    print(f"{time.monotonic() - start:6.1f}s", *msg, flush=True)


def areas(V, F):
    return np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) * 0.5


def fit_old_circle(V, F, L, name):
    """Fit only the already-cut black/white seam on the visible disc arc."""
    eye = EYES[name]
    expected = np.asarray(eye["iris_c_ab"])
    nominal = eye["iris_r"]
    d = V - O
    ab = np.stack((d @ U, d @ B), axis=1)
    nr = np.linalg.norm(ab - expected, axis=1)
    ok = (nr > nominal - 0.24) & (nr < nominal + 0.24) & ((d @ N) > -2)
    take = np.isin(L, [BLACK, WHITE]) & ok[F].any(axis=1)
    f = F[take]
    ec = np.concatenate((f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]))
    labels = np.tile(L[take], 3)
    ec.sort(axis=1)
    keys = ec[:, 0].astype(np.int64) * len(V) + ec[:, 1]
    order = np.argsort(keys)
    keys, labels, ec = keys[order], labels[order], ec[order]
    seam = ec[:-1][(keys[:-1] == keys[1:]) & (labels[:-1] != labels[1:])]
    p = ab[seam].mean(axis=1)
    v = p - expected
    radius = np.linalg.norm(v, axis=1)
    # Exclude the upper arc where the iris meets the black liner and the
    # undershoot near the bottom lid where there may be no white pixels.
    keep = (np.abs(radius - nominal) < 0.095) & (v[:, 1] < 0.56 * nominal) & (v[:, 1] > -0.94 * nominal)
    points = p[keep]
    center = expected.copy()
    r = nominal
    for tol in (0.07, 0.045, 0.025):
        q = points[np.abs(np.linalg.norm(points - center, axis=1) - r) < tol]
        if len(q) < 30:
            raise ValueError(f"{name}: too few iris seam samples: {len(q)}")
        # Fit a local circle so the solved numbers stay well scaled.
        x = q - expected
        a = np.column_stack([2 * x, np.ones(len(x))])
        b = np.square(x).sum(axis=1)
        v = np.linalg.lstsq(a, b, rcond=None)[0]
        center = expected + v[:2]
        r = np.sqrt(v[2] + v[:2] @ v[:2])
    dev = np.abs(np.linalg.norm(q - center, axis=1) - r)
    log(name, "existing iris", center, r, "seam n / p95 mm", len(q), np.percentile(dev, 95))
    return center, r


def sample(array, p, default):
    return ndi.map_coordinates(array, (p[:, 1], p[:, 0]), order=1, mode="constant", cval=default)


class Eye:
    def __init__(self, name, V, F, L, look):
        self.name = name
        self.front_cam = rv.cam_at(O - 3 * B, 17, 0, 0, 1100, 900)
        self.cam = eye_camera(name, YAW[name])
        _, ids = render_at(look, self.cam)
        P, depth = visible_geometry(self.cam, ids, V, F)
        self.front = np.where(np.isfinite(depth), depth, 0.0)
        trace = TRACES[name]
        rim = as_mask(closed_spline(trace["rim"]))
        aperture = as_mask(closed_spline(trace["open"]))
        self.rim = ndi.gaussian_filter(sdf(rim), 0.95)
        self.aperture = ndi.gaussian_filter(sdf(aperture), 0.95)
        yaw_alt, alt_points = SECOND[name]
        self.side = eye_camera(name, yaw_alt)
        _, ids_alt = render_at(look, self.side)
        _, front_alt = visible_geometry(self.side, ids_alt, V, F)
        self.front_alt = np.where(np.isfinite(front_alt), front_alt, 0.0)
        self.rim_alt = ndi.gaussian_filter(sdf(as_mask(closed_spline(alt_points))), 0.95)
        self.high = []
        for yaw, rim, aperture, bounds in HIGH[name]:
            c = eye_camera(name, yaw)
            _, side_ids = render_at(look, c)
            _, front = visible_geometry(c, side_ids, V, F)
            so = ndi.gaussian_filter(sdf(as_mask(closed_spline(rim))), 0.9)
            sa = ndi.gaussian_filter(sdf(as_mask(closed_spline(aperture))), 0.9) if aperture else None
            self.high.append((c, np.nan_to_num(front), so, sa, bounds))
        self.center, self.radius = fit_old_circle(V, F, L, name)
        self.catch_center = np.asarray(EYES[name]["iris_c_ab"]) + 0.42 * EYES[name]["iris_r"]
        self.catch_radius = float(EYES[name]["catch_r"])
        # Fit and visualize the pre-existing iris, independently of the
        # outline picked in the clay view.
        local = np.stack(((P - O) @ U, (P - O) @ B), axis=-1)
        c = np.linalg.norm(local - self.center, axis=-1) - self.radius
        old = Image.open(DIAG / f"{name}_{YAW[name]}_a10.png")
        old = mix(old, (c > -0.018) & (c < 0.018), (0, 210, 240), 0.90)
        old.save(DIAG / f"{name}_iris_fit.png")

    def field(self, points):
        p = self.cam.project(points)
        rim = sample(self.rim, p, 20.0)
        aperture = sample(self.aperture, p, 20.0)
        behind = p[:, 2] - sample(self.front, p, 0.0)
        q = self.side.project(points)
        alternate = q[:, 2] - sample(self.front_alt, q, 0.0)
        side_rim = sample(self.rim_alt, q, 20.0)
        # Lift the two clay traces by agreeing with the view that actually
        # sees the wall at each point. Smooth confidence across the overlap.
        if self.name == "eye_L":
            wing = np.clip((307.0 - p[:, 0]) / 44.0, 0.0, 1.0)
        else:
            wing = np.clip((p[:, 0] - 332.0) / 57.0, 0.0, 1.0)
        wing *= np.clip((480.0 - p[:, 1]) / 30.0, 0.0, 1.0)
        clear_a = np.clip(behind - 0.025, 0.0, 8.0)
        clear_b = np.clip(alternate - 0.025, 0.0, 8.0)
        a = np.exp(-clear_a / 0.115)
        b = np.exp(-clear_b / 0.115) * wing * 0.96
        rim_sum, rim_weight = a * rim + b * side_rim, a + b
        ap_sum, ap_weight = a * aperture, a.copy()
        seen = np.minimum(behind, alternate + (1 - wing) * 2.0)
        ap_seen = behind.copy()
        for cam, front, rim_h, ap_h, limit in self.high:
            qh = cam.project(points)
            gap = qh[:, 2] - sample(front, qh, 0.0)
            x0, y0, x1, y1 = limit
            taper = np.minimum.reduce((qh[:, 0] - x0, x1 - qh[:, 0], qh[:, 1] - y0, y1 - qh[:, 1]))
            trust = np.clip(taper / 24, 0.0, 1.0)
            # A slightly negative depth is the visibility map interpolating
            # across a sharp silhouette, not higher confidence than a direct hit.
            positive = np.clip(gap - 0.018, 0.0, 8.0)
            weight = np.exp(-positive / 0.09) * trust * 3.8
            rim_sum += weight * sample(rim_h, qh, 20.0)
            rim_weight += weight
            seen = np.minimum(seen, gap + (1 - trust) * 1.65)
            if ap_h is not None:
                if self.name == "eye_R":
                    use_ap = np.minimum(np.clip((242 - qh[:, 0]) / 40, 0, 1),
                                        np.clip((qh[:, 1] - 223) / 26, 0, 1))
                else:
                    use_ap = np.minimum(np.clip((qh[:, 0] - 423) / 32, 0, 1),
                                        np.clip((qh[:, 1] - 335) / 30, 0, 1))
                ap_sum += weight * use_ap * sample(ap_h, qh, 20.0)
                ap_weight += weight * use_ap
                ap_seen = np.minimum(ap_seen, gap + (1 - trust * use_ap) * 1.65)
        rim = rim_sum / rim_weight
        aperture = ap_sum / ap_weight
        fdepth = seen - 0.95
        opening = np.maximum(aperture, ap_seen - 0.97)
        outer = np.minimum(np.maximum(rim, fdepth), opening)
        # This spot is the flat skin visible between the outer spike and
        # the hair in the owner's front view. The oblique traces overlap
        # its projection, so clear it only on the original cheek surface.
        fxy = self.front_cam.project(points)
        if self.name == "eye_R":
            mx, my, rx, ry, d = 918.0, 304.0, 6.7, 5.9, 329.23
        else:
            mx, my, rx, ry, d = 306.0, 236.0, 2.7, 2.7, 0.0
        patch = (np.hypot((fxy[:, 0] - mx) / rx, (fxy[:, 1] - my) / ry) - 1) * rx * 0.031
        if d:
            patch = np.maximum(patch, np.abs(fxy[:, 2] - d) - 0.68)
        outer = np.maximum(outer, -patch)
        return outer, opening, seen

    def radial(self, points):
        d = points - O
        ab = np.stack((d @ U, d @ B), axis=1)
        rd = np.linalg.norm(ab - self.center, axis=1) - self.radius
        catch = np.linalg.norm(ab - self.catch_center, axis=1)
        return rd, catch

    def regions(self, V, F, L):
        P = V[F].astype(np.float32).mean(axis=1)
        outer, ap, depth = self.field(P)
        p = self.cam.project(P)
        projected = sample(np.minimum(self.rim, self.aperture), p, 20.0)
        near = ((projected < 0.97) | (outer < 0.65)) & (depth < 1.10) & (p[:, 1] < 560)
        rd, catch = self.radial(P)
        # Leave the old iris rim as cut where it already separates from white.
        # At its former merge with the stray black patch, use the circle fit.
        preserve = ((rd < -0.019) | ((rd < 0.019) & (L == BLACK)))
        front = self.front_cam.project(P)
        cx, cy, d = (374, 332, 321.6) if self.name == "eye_L" else (793, 352, 325.4)
        on_glint = ((front[:, 0] - cx)**2 + (front[:, 1] - cy)**2 < 31**2
                    ) & (np.abs(front[:, 2] - d) < 2.0)
        catch_keep = on_glint & (catch < self.catch_radius + 0.16) & (rd < -0.08) & (L == WHITE)
        out = np.zeros(len(F), np.uint8)
        out[near] = OUTSIDE
        out[outer < 0] = LASH
        out[ap < 0] = SCLERA
        out[((ap < 0) & preserve) | catch_keep] = IRIS
        return out, catch_keep


def measure(a, regions, L):
    return {
        "skin inside ring": float(a[np.isin(regions, [SCLERA, IRIS]) & (L == SKIN)].sum(dtype=np.float64)),
        "skin or white inside lash": float(a[(regions == LASH) & np.isin(L, [SKIN, WHITE])].sum(dtype=np.float64)),
        "off-iris black inside ring": float(a[(regions == SCLERA) & (L == BLACK)].sum(dtype=np.float64)),
        "sclera area": float(a[regions == SCLERA].sum(dtype=np.float64)),
        "lash area": float(a[regions == LASH].sum(dtype=np.float64)),
    }


def edge_stats(F, nv):
    keys = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        keys.append(np.minimum(F[:, a], F[:, b]).astype(np.int64) * nv + np.maximum(F[:, a], F[:, b]))
    _, counts = np.unique(np.concatenate(keys), return_counts=True)
    return {"open": int((counts == 1).sum()), "nonmanifold": int((counts > 2).sum())}


def local_faces(eye, V, F):
    pv = eye.cam.project(V)
    p = pv[F]
    near = ((p[..., 0].max(axis=1) >= 28) & (p[..., 0].min(axis=1) <= 596)
            & (p[..., 1].max(axis=1) >= 58) & (p[..., 1].min(axis=1) <= 545)
            & (p[..., 2].min(axis=1) < 873) & (p[..., 2].max(axis=1) > 838))
    return near


def tidy_components(eye, V, F, labels, regions):
    """Drop isolated crumbs near a spike, and fill small enclosed lash pinholes."""
    edges = np.concatenate((F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]))
    edges.sort(axis=1)
    keys = edges[:, 0].astype(np.int64) * len(V) + edges[:, 1]
    idx = np.argsort(keys)
    same = keys[idx[:-1]] == keys[idx[1:]]
    a, b = idx[:-1][same] % len(F), idx[1:][same] % len(F)
    triangles = V[F].astype(np.float32)
    measure_a = areas(V, F)
    q = eye.cam.project(triangles.mean(axis=1))
    keep_upper = q[:, 1] < (407 if eye.name == "eye_L" else 435)
    override = np.zeros(len(F), np.int8)
    for target, flip, max_area in ((BLACK, SKIN, 0.075), (SKIN, BLACK, 0.055), (WHITE, BLACK, 0.055)):
        eligible = (labels == target) & np.isin(regions, [LASH, OUTSIDE]) & keep_upper
        link = eligible[a] & eligible[b]
        graph = coo_matrix((np.ones(link.sum()), (a[link], b[link])), shape=(len(F), len(F)))
        count, groups = connected_components(graph, directed=False)
        combined = np.bincount(groups[eligible], measure_a[eligible], minlength=count)
        good = (combined > 0) & (combined < max_area)
        for x, y in ((a, b), (b, a)):
            touches = eligible[x] & ~eligible[y] & (labels[y] != flip)
            good[groups[x[touches]]] = False
        take = eligible & good[groups]
        # A component can only be reassigned if its entire boundary is on
        # the opposite material, including at the border of the local patch.
        edge_faces = np.where(np.bincount(np.r_[a, b], minlength=len(F)) < 3)[0]
        good[groups[edge_faces[eligible[edge_faces]]]] = False
        take = eligible & good[groups]
        override[take] = OUTSIDE if flip == SKIN else LASH
    return override


def apply(z, eyes):
    V, F = z["v"].astype(float), z["f"]
    specs = [z[k] for k in ATTR]
    src = np.arange(len(F), dtype=np.int32)
    specs.append(src)
    info = {}
    regions_last = {}
    for eye in eyes:
        name = eye.name
        mask = local_faces(eye, V, F)
        old_triangles = F[mask]
        old_l = specs[0][mask]
        reg, _ = eye.regions(V, old_triangles, old_l)
        after = {"before": measure(areas(V, old_triangles), reg, old_l), "cuts": []}
        for which in (0, 1, 2):
            select = local_faces(eye, V, F)
            ix = np.unique(F[select])
            fields = eye.field(V[ix])
            if which == 2:
                rd, _ = eye.radial(V[ix])
                # Only extend the iris boundary through the eyeball region.
                field = np.maximum(rd, fields[1] - 0.09)
            else:
                field = fields[which]
            scalar = np.full(len(V), np.nan)
            scalar[ix] = field
            V, F, specs, ncut = conforming_cut.split(V, F, scalar, specs, tmin=0.005)
            log(name, ("outer lash foot", "aperture", "iris continuation")[which], ncut)
            after["cuts"].append(ncut)
        select = np.flatnonzero(local_faces(eye, V, F))
        L = specs[0]
        base = z["l"][specs[-1][select]]
        reg, catch = eye.regions(V, F[select], base)
        local = L[select].copy()
        local[(reg == OUTSIDE) & (local == BLACK)] = SKIN
        if name == "eye_L":
            # An old white island is on the skin below the outer wing. Its
            # clay patch is visible in the second view, between the lash and hair.
            p = eye.side.project(V[F[select]].astype(np.float32).mean(axis=1))
            fleck = (((p[:, 0] - 91) / 14) ** 2 + ((p[:, 1] - 352) / 25) ** 2 < 1
                     ) & (p[:, 2] - sample(eye.front_alt, p, 0.0) < 0.21)
            local[(reg != LASH) & (reg != SCLERA) & (reg != IRIS) & fleck & (local == WHITE)] = SKIN
        local[(reg == LASH) & np.isin(local, [SKIN, BLACK, WHITE])] = BLACK
        local[reg == SCLERA] = WHITE
        local[(reg == IRIS) & ~catch] = BLACK
        local[(reg == IRIS) & catch] = WHITE
        fixes = tidy_components(eye, V, F[select], local, reg)
        local[fixes == OUTSIDE] = SKIN
        local[fixes == LASH] = BLACK
        reg[fixes != 0] = fixes[fixes != 0]
        regions_last[name] = (V[F[select[fixes != 0]]].astype(np.float32).mean(axis=1), fixes[fixes != 0])
        after["local_crumbs_mm2"] = float(areas(V, F[select[fixes != 0]]).sum())
        diff = local != L[select]
        L[select] = local
        specs[4][select[diff]] = True
        after["changed_faces"] = int(diff.sum())
        after["catchlight_changed_faces"] = int((diff & catch & (reg == IRIS)).sum())
        a = areas(V, F[select])
        after["area_recoloured"] = float(a[diff].sum())
        after["after"] = measure(a, reg, local)
        log(name, after)
        info[name] = after
    return V, F, specs, info, regions_last


def render_output(V, F, L):
    staff = np.load(WORK / "staff_a5.npz")
    fl = L.copy()
    fl[fl == 5] = 3
    sl = staff["l"].copy()
    sl[np.isin(staff["kind"], [2, 3])] = 3
    look = rv.Look(np.vstack((V, staff["v"])), np.vstack((F, staff["f"] + len(V))), np.r_[fl, sl])
    front, _ = look.shot(O - 3 * B, 17, yaw=0, elev=0, W=1100, Hh=900, mode="lit")
    front.save(HERE / "face_front.png")
    for name in EYES:
        im, _ = render_at(look, eye_camera(name, YAW[name]), "lit")
        im.save(DIAG / f"{name}_final_camera.png")
    check = []
    for name in EYES:
        iris = EYES[name]["iris_c_ab"]
        p = O + iris[0] * U + iris[1] * B + 0.5 * N
        tiles = []
        for mode in ("grey", "lit", "flat"):
            for yaw in (0, -35, 35, -60, 60, -90, 90, 180):
                im, _ = look.shot(p, 6.4, yaw, 0, W=340, Hh=290, mode=mode, ss=2)
                tiles.append(rv.label(im, f"{name}  {mode}  yaw {yaw:+d}"))
        rv.grid(tiles, 8).save(DIAG / f"{name}_yaw_check.png")
        check.extend(tiles[:8])
    art_path = WORK / "renders/a3_art_eyes.png"
    art = Image.open(art_path).convert("RGB")
    eye_box = (123, 197, 947, 529)
    model = front.crop(eye_box)
    src = Image.open(WORK / "renders/a10_face_front.png").convert("RGB").crop(eye_box)
    grey, _ = look.shot(O - 3 * B, 17, yaw=0, elev=0, W=1100, Hh=900, mode="grey")
    clay = grey.crop(eye_box)
    w, tile_h = 1080, 520
    board = Image.new("RGB", (w, tile_h * 4), (249, 249, 247))
    draw = ImageDraw.Draw(board)
    title = ImageFont.truetype("arial.ttf", 26)
    for i, (im, label) in enumerate(((art, "Approved art"), (clay, "Clay sculpt"), (src, "A10 before"), (model, "Codex after"))):
        y = i * tile_h
        im = im.copy()
        im.thumbnail((w - 32, tile_h - 48), Image.Resampling.LANCZOS)
        if im.width < w - 32 and im.height < tile_h - 48:
            ratio = min((w - 32) / im.width, (tile_h - 48) / im.height)
            im = im.resize(tuple(round(ratio * t) for t in im.size), Image.Resampling.LANCZOS)
        draw.text((16, y + 6), label, fill=(15, 20, 23), font=title)
        board.paste(im, ((w - im.width) // 2, y + 42))
    board.save(HERE / "art_vs_model.png")


def main():
    data = np.load(WORK / "figure_a10.npz")
    z = {k: data[k] for k in data.files}
    look = rv.Look(z["v"], z["f"], z["l"])
    eyes = [Eye(n, z["v"], z["f"], z["l"], look) for n in EYES]
    del look
    V, F, attr, info, regions_last = apply(z, eyes)
    V = V.astype(np.float32)
    F = F.astype(np.int32)
    x = dict(zip(ATTR, attr))
    info["topology"] = {
        "before": edge_stats(z["f"], len(z["v"])),
        "after": edge_stats(F, len(V)),
        "before_vertices": len(z["v"]),
        "before_triangles": len(z["f"]),
        "after_vertices": len(V),
        "after_triangles": len(F),
        "old_vertices_unchanged": bool(np.array_equal(z["v"], V[:len(z["v"])])),
        "zero_area_before": int((areas(z["v"], z["f"]) == 0).sum()),
        "zero_area_after": int((areas(V, F) == 0).sum()),
    }
    assert info["topology"]["before"] == info["topology"]["after"] == {"open": 0, "nonmanifold": 0}
    assert info["topology"]["old_vertices_unchanged"]
    for eye in eyes:
        # Re-read the classification on the actual float32 output triangles,
        # using the original label lineage only to identify the retained iris/rim.
        sel = np.flatnonzero(local_faces(eye, V, F))
        source_label = z["l"][attr[-1][sel]]
        places, catch = eye.regions(V, F[sel], source_label)
        new_label = x["l"][sel]
        anchors, categories = regions_last[eye.name]
        if len(anchors):
            from scipy.spatial import cKDTree
            d, i = cKDTree(V[F[sel]].mean(axis=1)).query(anchors)
            assert np.all(d == 0), "The other eye changed these triangles"
            places[i] = categories
        result = measure(areas(V, F[sel]), places, new_label)
        assert all(result[k] == 0 for k in ("skin inside ring", "skin or white inside lash", "off-iris black inside ring")), result
        assert np.all(new_label[catch & (places == IRIS)] == source_label[catch & (places == IRIS)])
        info[eye.name]["saved_mesh_check"] = result
    log("topology", info["topology"])
    np.savez(HERE / "figure_codex.npz", v=V, f=F, **x)
    (DIAG / "checks.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    render_output(V, F, x["l"])
    log("rendered output")


if __name__ == "__main__":
    main()







