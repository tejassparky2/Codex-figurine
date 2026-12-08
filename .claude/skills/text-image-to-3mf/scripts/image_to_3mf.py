#!/usr/bin/env python3
"""image_to_3mf: flat-colour artwork (logo, name art, cartoon keychain) -> multi-colour RELIEF 3MF, flat back, no supports.

    python image_to_3mf.py art.png -o keychain.3mf --width 60 --palette "#1A1A1A,#F5F5F5,#D62828" [--hole 6,6,4.5]

The art becomes a height field: a flat plate in the outline of the art, each colour region rising from its own edge
with a rounded (circular-cap) profile, so it looks moulded instead of a stack of flat pancakes, and narrow strokes
stay lower than broad shapes. Everything comes from the image; nothing is "AI 3D", so letters stay exactly as drawn.

How it decides things (each rule came from a failure, see ../SKILL.md "Lessons"):
  * background = pixels close to the border colour AND connected to the image border. A plain "is it white?" test
    punched holes through near-white parts of the art.
  * enclosed background areas >= --min-hole mm2 stay open (the keyring hole in the art); smaller ones are filled.
  * every pixel snaps to the nearest --palette colour (or --colors N, k-means), then specks < --min-area mm2 merge
    into their surroundings: a 0.2 mm island cannot print in its own filament.
  * the colour on the outline (most common at the silhouette edge) is the PLATE colour: no raise. Every other colour
    is raised --raise mm over --radius mm; override per colour with --heights "#hex:raise:radius,...".
  * corner-only pixel contacts are opened out (they make non-manifold edges after meshing).
Output: one closed body, flat back at z = 0, per-triangle paint_color (opens coloured in Bambu / Orca / Snapmaker
Orca); a top-down preview PNG next to it. Needs numpy, scipy, Pillow."""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
from parts_to_3mf import PAINT, open_edges, write_3mf  # noqa: E402


def hex2rgb(h):
    h = h.strip().lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def kmeans(px, k, it=20, seed=0):
    rng = np.random.default_rng(seed)
    c = px[rng.choice(len(px), k, replace=False)].astype(float)
    for _ in range(it):
        lab = np.argmin(((px[:, None, :] - c[None]) ** 2).sum(2), 1)
        c = np.array([px[lab == i].mean(0) if (lab == i).any() else c[i] for i in range(k)])
    return c


def depinch(m):
    m = m.copy()
    for _ in range(8):
        a = m[:-1, :-1] & m[1:, 1:] & ~m[:-1, 1:] & ~m[1:, :-1]
        b = m[:-1, 1:] & m[1:, :-1] & ~m[:-1, :-1] & ~m[1:, 1:]
        if not (a.any() or b.any()):
            break
        m[:-1, 1:] |= a
        m[:-1, :-1] |= b
    return m


def write_stl(path, v, f):
    """binary STL, one solid"""
    tri = v[f].astype(np.float32)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(f), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"] = n; rec["v"] = tri
    with open(path, "wb") as fh:
        fh.write(b"image_to_3mf colour part".ljust(80, b" ")); fh.write(np.uint32(len(f)).tobytes()); fh.write(rec.tobytes())


def colour_solids(obj, col, plate_c, nh, XY, floor):
    """One CLOSED solid per colour, for slicers that do not read painted 3MFs (PrusaSlicer, Cura, ...).
    Pocket + plug on the same node grid: the plate colour fills everything up to its own top, and up to `floor` under
    the other colours; every other colour is a column from `floor` to its top. The walls between them coincide, so the
    volumes add up exactly to the single painted body. Walls are split at `floor` so every edge is shared."""
    H, W = obj.shape; NN = (H + 1) * (W + 1)
    xy = XY.reshape(-1, 2)
    V = np.vstack([np.c_[xy, nh.ravel()], np.c_[xy, np.full(NN, floor)], np.c_[xy, np.zeros(NN)]])
    TOP, FLO, BAK = 0, NN, 2 * NN
    nid = lambda i, j: i * (W + 1) + j
    pad = np.full((H + 2, W + 2), -1); pad[1:-1, 1:-1] = np.where(obj, col, -1)
    dirs = {(0, -1): ((0, 0), (1, 0), (-1, 0)), (0, 1): ((0, 1), (1, 1), (1, 0)),
            (-1, 0): ((0, 0), (0, 1), (0, 1)), (1, 0): ((1, 0), (1, 1), (0, -1))}

    def quads(m, layer, up):
        ci, cj = np.nonzero(m)
        tl, tr, bl, br = nid(ci, cj), nid(ci, cj + 1), nid(ci + 1, cj), nid(ci + 1, cj + 1)
        t = [np.stack([bl, br, tr], 1), np.stack([bl, tr, tl], 1)]
        return [(x if up else x[:, ::-1]) + layer for x in t]

    def walls(m, nbr_ok, lo, hi):
        """walls round the cells of m on every side whose neighbour fails nbr_ok, from layer lo up to layer hi"""
        out = []
        ci, cj = np.nonzero(m)
        for (di, dj), (a, b, o) in dirs.items():
            ex = ~nbr_ok(pad[ci + 1 + di, cj + 1 + dj])
            if not ex.any():
                continue
            p = nid(ci[ex] + a[0], cj[ex] + a[1]); q = nid(ci[ex] + b[0], cj[ex] + b[1])
            for t in (np.stack([p + hi, q + hi, q + lo], 1), np.stack([p + hi, q + lo, p + lo], 1)):
                nrm = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
                bad = nrm[:, 0] * o[0] + nrm[:, 1] * o[1] < 0; t[bad] = t[bad][:, ::-1]
                out.append(t)
        return out

    plate = obj & (col == plate_c); under = obj & (col != plate_c)
    F = quads(plate, TOP, True) + quads(under, FLO, True) + quads(obj, BAK, False)
    F += walls(obj, lambda n: n >= 0, BAK, FLO)                              # outline, lower band
    F += walls(plate, lambda n: n == plate_c, FLO, TOP)                      # plate's upper band, outline + pockets
    solids = {plate_c: np.concatenate(F)}
    for c in np.unique(col[under]):
        m = under & (col == c)
        solids[int(c)] = np.concatenate(quads(m, TOP, True) + quads(m, FLO, False) + walls(m, lambda n: n == c, FLO, TOP))
    res = {}
    for c, f in solids.items():
        used = np.unique(f); remap = np.full(len(V), -1); remap[used] = np.arange(len(used))
        res[c] = (V[used], remap[f])
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image"); ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--width", type=float, required=True, help="finished width, mm")
    ap.add_argument("--palette", default=None, help="comma list of filament hexes; pixels snap to the nearest")
    ap.add_argument("--colors", type=int, default=4, help="without --palette: k-means to this many colours")
    ap.add_argument("--cell", type=float, default=0.12, help="grid cell, mm (0.1-0.15 is plenty for a 0.4 nozzle)")
    ap.add_argument("--plate", type=float, default=3.0, help="plate thickness, mm (>= 3 for a keychain)")
    ap.add_argument("--raise", dest="raise_", type=float, default=1.2, help="default raise of non-plate colours, mm")
    ap.add_argument("--radius", type=float, default=0.8, help="default run of the rounded edge, mm")
    ap.add_argument("--heights", default="", help='per colour "#hex:raise:radius,..." (raise 0 = flush)')
    ap.add_argument("--bg-tol", type=float, default=40, help="RGB distance from the border colour that counts as background")
    ap.add_argument("--min-hole", type=float, default=4.0, help="enclosed background kept open if >= this mm2")
    ap.add_argument("--min-area", type=float, default=0.3, help="colour islands below this mm2 merge into neighbours")
    ap.add_argument("--snap-tol", type=float, default=60, help="RGB distance under which a pixel surely is a palette colour")
    ap.add_argument("--min-width", type=float, default=0.45, help="thinnest stroke kept in its own colour, mm")
    ap.add_argument("--swap-step", type=float, default=0, help="SINGLE-NOZZLE mode: each palette colour (in order, "
                    "base first) is a flat layer this many mm higher; prints the heights to change filament (0 = off)")
    ap.add_argument("--ring-wall", type=float, default=2.0, help="solid plate kept round every hole, mm (0 = as drawn)")
    ap.add_argument("--hole", default=None, help="punch a round hole: x,y,d in mm from the TOP-LEFT of the art")
    ap.add_argument("--glb", default=None, help="also write a coloured GLB (browser / phone / AR / Blender preview)")
    ap.add_argument("--stl-dir", default=None, help="also write ONE closed STL PER COLOUR here (PrusaSlicer, Cura, any "
                    "slicer: load them together as one multi-part object and give each part its filament)")
    ap.add_argument("--inlay-depth", type=float, default=0.6, help="with --stl-dir: how deep each colour goes into the "
                    "plate, mm (0.6 = 3 layers at 0.2)")
    g = ap.parse_args(argv)
    if g.stl_dir and g.swap_step:
        ap.error("--stl-dir is for multi-material printers; single-nozzle --swap-step needs only the 3MF and the heights")
    if g.stl_dir and not 0 < g.inlay_depth < g.plate:
        ap.error("--inlay-depth must be between 0 and --plate")

    im = Image.open(g.image).convert("RGBA")
    W0, H0 = im.size
    mm_px = g.width / W0
    step = max(1, int(round(g.cell / mm_px)))
    im = im.resize((max(2, W0 // step), max(2, H0 // step)), Image.LANCZOS)
    a = np.asarray(im).astype(float); rgb, alpha = a[..., :3], a[..., 3]
    H, W = rgb.shape[:2]; mm = g.width / W

    # 1. silhouette: background by colour AND connectivity to the border; transparent pixels are background too
    edge = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    bgc = np.median(edge, 0)
    transp = alpha < 128
    if transp[0].all() and transp[-1].all() and transp[:, 0].all() and transp[:, -1].all():
        # a transparent PNG says exactly what is background. Do not use colour: Pillow's resize turns fully transparent
        # pixels BLACK (premultiplied alpha), and a black plate then vanished as "background" (found in testing)
        near = transp
    else:
        near = (np.linalg.norm(rgb - bgc, axis=2) < g.bg_tol) | transp
    lab, n = ndi.label(near)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    background = np.isin(lab, list(border))
    obj = ~background
    # enclosed background-coloured areas: a real hole (keyring) is big AND really the background colour; near-white
    # parts of the art (a white bag, an eye) are only near it, so they stay solid
    dbg = np.where(transp, 0.0, np.linalg.norm(rgb - bgc, axis=2)) if near is transp else np.linalg.norm(rgb - bgc, axis=2)
    hl, hn = ndi.label(near & ~background)
    if hn:
        sizes = ndi.sum(np.ones_like(hl), hl, range(1, hn + 1)) * mm * mm
        means = ndi.mean(dbg, hl, range(1, hn + 1))
        cut = [i + 1 for i in range(hn) if sizes[i] >= g.min_hole and means[i] < g.bg_tol / 2]
        if g.palette and near is not transp:
            # a WHITE PART on a white background (a white disc, a white letter) is enclosed and near the background
            # too: it is a hole only if its colour is closer to the background than to every filament colour
            pl = np.array([hex2rgb(h) for h in g.palette.split(",")])
            mc = np.stack([ndi.mean(rgb[..., k], hl, range(1, hn + 1)) for k in range(3)], 1)
            to_bg = np.linalg.norm(mc - bgc, axis=1)
            to_pal = np.linalg.norm(mc[:, None] - pl[None], axis=2).min(1)
            kept_solid = [i for i in cut if to_pal[i - 1] < to_bg[i - 1]]
            cut = [i for i in cut if i not in kept_solid]
            if kept_solid:
                print(f"kept {len(kept_solid)} enclosed light area(s) SOLID: closer to a filament colour than to the background")
        obj &= ~np.isin(hl, cut)
        if cut:
            print(f"kept {len(cut)} enclosed hole(s) open: " + ", ".join(f"{sizes[i - 1]:.1f} mm2" for i in cut))
    hole_m = np.isin(hl, cut) if hn else np.zeros_like(obj)
    if g.hole:
        hx, hy, hd = map(float, g.hole.split(","))
        yy, xx = np.mgrid[0:H, 0:W]
        hole_m |= ((xx + 0.5) * mm - hx) ** 2 + ((yy + 0.5) * mm - hy) ** 2 <= (hd / 2) ** 2
    # a keyring hole needs a solid ring round it: art often draws it ~1 mm (snaps). Grow the plate to --ring-wall mm.
    added = np.zeros_like(obj)
    if hole_m.any() and g.ring_wall > 0:
        rr = int(np.ceil(g.ring_wall / mm))
        ring = (ndi.distance_transform_edt(~hole_m) * mm <= g.ring_wall) & ~hole_m
        added = ring & ~obj
        obj = (obj | ring) & ~hole_m
        if added.any():
            print(f"ring wall thickened to {g.ring_wall} mm round the hole(s): +{added.sum() * mm * mm:.1f} mm2")
    lab, n = ndi.label(obj)
    if n > 1:                                   # keep the biggest piece; floating bits cannot print attached
        sz = ndi.sum(obj, lab, range(1, n + 1)); obj = lab == (1 + int(np.argmax(sz)))
        print(f"kept the largest of {n} pieces ({sz.max() * mm * mm:.0f} mm2); dropped {(sz.sum() - sz.max()) * mm * mm:.1f} mm2")
    obj = depinch(obj)

    # 2. colours
    if g.palette:
        pal = np.array([hex2rgb(h) for h in g.palette.split(",")])
        if len(pal) > len(PAINT):
            sys.exit(f"{len(pal)} colours: the 3MF paint format holds {len(PAINT)}; merge some colours")
    else:
        pal = kmeans(rgb[obj], g.colors)
    dist = np.sqrt(((rgb[..., None, :] - pal[None, None]) ** 2).sum(3))
    col = np.argmin(dist, 2)
    # anti-aliased edge pixels (a grey between black and white) sit far from every palette colour and would snap to a
    # third colour (red) as a thin line round every letter: they take the colour of the nearest CONFIDENT pixel instead
    sure = (dist.min(2) < g.snap_tol) & obj
    if sure.any():
        idx = ndi.distance_transform_edt(~sure, return_distances=False, return_indices=True)
        col = np.where(sure, col, col[idx[0], idx[1]])
    # strokes thinner than --min-width cannot print in their own filament: give them to the neighbouring colour
    rpx = max(1, int(round(g.min_width / 2 / mm)))
    disk = np.hypot(*np.mgrid[-rpx:rpx + 1, -rpx:rpx + 1]) <= rpx
    keep = np.zeros_like(obj)
    for c in range(len(pal)):
        keep |= ndi.binary_opening((col == c) & obj, structure=disk)
    thin = obj & ~keep
    if thin.any() and keep.any():
        idx = ndi.distance_transform_edt(~keep, return_distances=False, return_indices=True)
        col = np.where(thin, col[idx[0], idx[1]], col)
        print(f"thin strokes under {g.min_width} mm given to their neighbours: {thin.sum() * mm * mm:.1f} mm2")
    min_px = g.min_area / (mm * mm)
    for _ in range(3):                          # merge specks into the surrounding colour
        changed = 0
        for c in range(len(pal)):
            l, k = ndi.label((col == c) & obj)
            if not k:
                continue
            sz = ndi.sum(np.ones_like(l), l, range(1, k + 1))
            small = np.isin(l, 1 + np.flatnonzero(sz < min_px))
            if small.any():
                ring = ndi.binary_dilation(small) & ~small & obj
                fill = np.bincount(col[ring], minlength=len(pal)); fill[c] = 0
                if fill.any():
                    col[small] = int(np.argmax(fill)); changed += int(small.sum())
        if not changed:
            break
    rim = obj & ~ndi.binary_erosion(obj)
    plate_c = 0 if g.swap_step else int(np.bincount(col[rim & ~added], minlength=len(pal)).argmax())
    col[added] = plate_c
    hexes = ["#%02X%02X%02X" % tuple(int(round(x)) for x in p) for p in pal]
    spec = {}
    for item in filter(None, g.heights.split(",")):
        hx, r, rad = item.split(":"); spec["#" + hx.strip().lstrip("#").upper()] = (float(r), float(rad))

    # 3. heights: plate + rounded cap per colour region
    z = np.full((H, W), g.plate)
    if g.swap_step:                             # single-nozzle printers: colour k is a flat plateau k steps up
        z = g.plate + col * g.swap_step         # (palette order = bottom to top); swap filament at each step
        z = np.where(obj, z, 0.0)
    for c, hx in enumerate([] if g.swap_step else hexes):
        if c == plate_c:
            continue
        r, rad = spec.get(hx, (g.raise_, g.radius))
        m = (col == c) & obj
        if r <= 0 or not m.any():
            continue
        t = np.clip(ndi.distance_transform_edt(m) * mm / rad, 0, 1)
        z += r * np.sqrt(1 - (1 - t) ** 2)
    if not g.swap_step:
        z = ndi.gaussian_filter(z, 0.6)
    z[~obj] = 0

    # 4. mesh: top + flat back + side walls on one node grid (watertight by construction)
    acc = np.zeros((H + 1, W + 1)); cnt = np.zeros((H + 1, W + 1))
    for di in (0, 1):
        for dj in (0, 1):
            acc[di:di + H, dj:dj + W] += z * obj; cnt[di:di + H, dj:dj + W] += obj
    nh = np.where(cnt > 0, acc / np.maximum(cnt, 1), 0)
    NN = (H + 1) * (W + 1); gi, gj = np.mgrid[0:H + 1, 0:W + 1]
    V = np.zeros((2 * NN, 3)); V[:NN, 0] = V[NN:, 0] = (gj * mm).ravel(); V[:NN, 1] = V[NN:, 1] = ((H - gi) * mm).ravel()
    V[:NN, 2] = nh.ravel()
    # smooth the pixel staircase: outline nodes and colour-edge nodes slide toward their own kind's neighbours (XY only,
    # top and back together, so the mesh stays closed); a few gentle passes move a node < 1 cell
    pc = np.full((H + 2, W + 2), -1); pc[1:-1, 1:-1] = np.where(obj, col, -1)
    q = [pc[:-1, :-1], pc[:-1, 1:], pc[1:, :-1], pc[1:, 1:]]                 # the 4 cells round each node
    outline = (cnt > 0) & (cnt < 4)
    cedge = (cnt == 4) & ~((q[0] == q[1]) & (q[0] == q[2]) & (q[0] == q[3]))
    XY = np.stack([gj * mm, (H - gi) * mm], -1).astype(float)
    for kind in (outline, cedge):
        k = kind.astype(float)
        for _ in range(4):
            num = ndi.convolve(XY * k[..., None], np.ones((3, 3, 1)), mode="constant") - XY * k[..., None]
            den = ndi.convolve(k, np.ones((3, 3)), mode="constant") - k
            avg = num / np.maximum(den, 1)[..., None]
            m = kind & (den >= 2)
            XY[m] = 0.5 * XY[m] + 0.5 * avg[m]
    V[:NN, :2] = V[NN:, :2] = XY.reshape(-1, 2)
    ci, cj = np.nonzero(obj); nid = lambda i, j: i * (W + 1) + j
    tl, tr, bl, br = nid(ci, cj), nid(ci, cj + 1), nid(ci + 1, cj), nid(ci + 1, cj + 1)
    cc = col[ci, cj]
    F = [np.stack([bl, br, tr], 1), np.stack([bl, tr, tl], 1), np.stack([bl + NN, tr + NN, br + NN], 1),
         np.stack([bl + NN, tl + NN, tr + NN], 1)]
    C = [cc, cc, np.full(len(ci), plate_c), np.full(len(ci), plate_c)]
    pad = np.zeros((H + 2, W + 2), bool); pad[1:-1, 1:-1] = obj
    for (di, dj), (na, nb, out) in {(0, -1): ((ci, cj), (ci + 1, cj), (-1, 0)), (0, 1): ((ci, cj + 1), (ci + 1, cj + 1), (1, 0)),
                                    (-1, 0): ((ci, cj), (ci, cj + 1), (0, 1)), (1, 0): ((ci + 1, cj), (ci + 1, cj + 1), (0, -1))}.items():
        ex = ~pad[ci + 1 + di, cj + 1 + dj]
        if not ex.any():
            continue
        p, q = nid(na[0][ex], na[1][ex]), nid(nb[0][ex], nb[1][ex])
        for t in (np.stack([p, q, q + NN], 1), np.stack([p, q + NN, p + NN], 1)):
            nrm = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
            bad = nrm[:, 0] * out[0] + nrm[:, 1] * out[1] < 0; t[bad] = t[bad][:, ::-1]
            F.append(t); C.append(cc[ex])                     # a wall takes its own cell's colour
    f = np.concatenate(F); fc = np.concatenate(C)
    used = np.zeros(len(V), bool); used[f.ravel()] = True
    remap = np.full(len(V), -1); remap[used] = np.arange(used.sum()); v = V[used]; f = remap[f]

    if g.swap_step:                             # colour every face by its height band = what the printer lays down
        zc = v[f].mean(1)[:, 2]
        fc = np.clip(np.ceil((zc - g.plate) / g.swap_step - 1e-6), 0, len(pal) - 1).astype(int)
    order = [plate_c] + [c for c in range(len(pal)) if c != plate_c]      # plate colour = filament slot 1
    slot = {c: i for i, c in enumerate(order)}
    paint = [PAINT[slot[c]] if slot[c] else "" for c in fc]
    write_3mf(g.out, v, f, paint, [hexes[c] for c in order], Path(g.out).stem)
    if g.glb:
        from export_glb import write_glb
        n = write_glb(g.glb, v, f, np.array([slot[c] for c in fc]), [hexes[c] for c in order], Path(g.glb).stem)
        print(f"-> {g.glb}: GLB {n / 1e6:.2f} MB")
    oe = open_edges(f); ext = v.max(0) - v.min(0)
    if g.stl_dir:
        Path(g.stl_dir).mkdir(parents=True, exist_ok=True)
        tot = 0.0
        print(f"-> {g.stl_dir}: one STL per colour (inlay depth {g.inlay_depth} mm)")
        for c, (sv, sf) in sorted(colour_solids(obj, col, plate_c, nh, XY, g.plate - g.inlay_depth).items(),
                                  key=lambda kv: slot[kv[0]]):
            sp = Path(g.stl_dir) / f"{Path(g.out).stem}_{slot[c] + 1}_{hexes[c].lstrip('#')}.stl"
            write_stl(sp, sv, sf)
            a, b, cc = sv[sf[:, 0]], sv[sf[:, 1]], sv[sf[:, 2]]
            vol = float(np.einsum("ij,ij->i", a, np.cross(b, cc)).sum() / 6); tot += vol
            soe = open_edges(sf); oe = max(oe, soe)
            print(f"   {sp.name:34s} open edges {soe}  volume {vol:9.1f} mm3")
        print(f"   parts add up to {tot:.1f} mm3")
    area = obj.sum()
    print(f"-> {g.out}: {ext[0]:.2f} x {ext[1]:.2f} x {ext[2]:.2f} mm, {len(f)} tri, open edges {oe}, cell {mm:.3f} mm")
    for c in order:
        r = (c * g.swap_step if g.swap_step else 0 if c == plate_c else spec.get(hexes[c], (g.raise_, g.radius))[0])
        print(f"   slot {slot[c] + 1}  {hexes[c]}  {100 * ((col == c) & obj).sum() / area:5.1f} % of the top"
              + ("  (plate)" if c == plate_c else f"  raised {r:g} mm"))
    if g.swap_step:
        print("   single nozzle: change filament (pause / M600) at the START of the layer above each height:")
        for k in range(1, len(pal)):
            print(f"     Z {g.plate + (k - 1) * g.swap_step:.2f} mm -> {hexes[k]}")
    shade = np.clip(0.5 + 0.5 * z / max(z.max(), 1e-6), 0, 1)[..., None]
    prev = np.where(obj[..., None], pal[col] * shade, 255).astype(np.uint8)
    Image.fromarray(prev).save(Path(g.out).with_suffix(".png"))
    return 0 if oe == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
