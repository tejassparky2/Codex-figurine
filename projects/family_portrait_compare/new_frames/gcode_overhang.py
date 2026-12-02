"""Overhang and standing check on the real G-code: the check that would have caught the v5 glasses failure
(2026-12-03).  v5 passed the slicer warning, gcode_islands.py (nothing starts in mid-air) and gcode_columns.py (no
thin pins), and still failed on the Bambu A1: the front of each pair stood on edge.  A ring standing on edge grows
sideways almost horizontally just above its contact dot, and closes the same way at the top.  Those layers print
half in the air, curl up, the nozzle hits them, and a tall part on a small contact is levered off the plate.

What it does (0.05 mm grid, every extrusion drawn 0.42 mm wide; brim, skirt and custom G-code left out):
  1. OVERHANG, per layer: model extrusion lying more than OVER x line width beyond everything printed in the layer
     below (model or slicer support; support up to GAP mm below also counts, because support stops under a gap).
     Each unsupported patch gets a reach (how far its farthest point is from anything below) and a kind:
       - bridge: held from both sides (span = 2 x reach);
       - overhang: held from one side only.
     Patches stacked over height are joined into chains: height, sideways run, and the angle from vertical.
  2. STANDING, per stack of islands: everything printed (model + support) is followed up from the plate.  Each
     separate stack has a plate contact (without brim), a narrow width of that contact, and a height.  The stack is
     judged at every layer until it joins a neighbour.

FAIL (exit 1) when any of these is found:
  - a one-sided overhang reaching more than AIR mm in one layer (printed in the air);
  - a chain of overhangs steeper than ANGLE degrees from vertical with a sideways run over RUN mm;
  - a bridge longer than BRIDGE mm;
  - a stack taller than TALL mm standing on less than CONTACT mm2, or taller than SLENDER x its narrow width;
  - an island starting with nothing under it (over 0.3 mm2).
Exit 0 = PASS.  Use it with gcode_columns.py (thin pins); both must pass.

usage: python gcode_overhang.py plate_1.gcode [--json out.json] [--png out.png] [options]
"""
import argparse
import json
import math
import re
import sys

import numpy as np
from scipy import ndimage
from skimage.draw import line

PX = 0.05
SUPPORT_FEATURES = ("Support", "Support interface", "Support transition")
SKIP_FEATURES = ("Custom", "Brim", "Skirt")
_num = re.compile(r"([XYZEFIJ])(-?\d*\.?\d+)")


def parse(path):
    """-> list of [z, layer height, (model_segments, support_segments, brim_segments)], one per '; Z_HEIGHT:' block,
    sorted by z; a segment is (x0, y0, x1, y1).  With independent support layer height the slicer writes blocks
    that hold only support, at heights between the model's layers: everything below is therefore found by z."""
    layers, cur, x, y, feat = [], None, 0.0, 0.0, ""
    for ln in open(path, encoding="utf-8", errors="replace"):
        if ln.startswith("; Z_HEIGHT:"):
            cur = ([], [], [])
            layers.append([float(ln.split(":")[1]), None, cur])
            continue
        if ln.startswith("; LAYER_HEIGHT:") and layers:
            layers[-1][1] = float(ln.split(":")[1])
            continue
        if ln.startswith("; FEATURE:"):
            feat = ln.split(":", 1)[1].strip()
            continue
        if not ln.startswith(("G1 ", "G0 ", "G2 ", "G3 ")):
            continue
        d = dict((k, float(v)) for k, v in _num.findall(ln.split(";")[0]))
        nx, ny = d.get("X", x), d.get("Y", y)
        if d.get("E", 0) > 0 and cur is not None and (nx != x or ny != y) and feat != "Custom":
            dst = cur[2] if feat in ("Brim", "Skirt") else cur[1] if feat in SUPPORT_FEATURES else cur[0]
            if ln[1] in "23" and ("I" in d or "J" in d):                 # arc: cut into chords
                cx, cy = x + d.get("I", 0.0), y + d.get("J", 0.0)
                a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                if ln[1] == "2" and a1 >= a0:
                    a1 -= 2 * math.pi
                if ln[1] == "3" and a1 <= a0:
                    a1 += 2 * math.pi
                r = math.hypot(x - cx, y - cy)
                n = max(2, int(abs(a1 - a0) * r / 0.2) + 1)
                px_, py_ = x, y
                for t in np.linspace(a0, a1, n)[1:]:
                    qx, qy = cx + r * math.cos(t), cy + r * math.sin(t)
                    dst.append((px_, py_, qx, qy))
                    px_, py_ = qx, qy
            else:
                dst.append((x, y, nx, ny))
        x, y = nx, ny
    layers = sorted([l for l in layers if l[2][0] or l[2][1]], key=lambda l: l[0])
    for i, l in enumerate(layers):
        if l[1] is None:
            l[1] = l[0] - (layers[i - 1][0] if i else 0.0)
    return layers


def narrow_width(ii, jj):
    """smallest extent of a set of grid cells over all directions, mm (the width a part would tip over)"""
    if len(ii) < 2:
        return PX
    if len(ii) > 4000:
        s = np.random.default_rng(0).choice(len(ii), 4000, replace=False)
        ii, jj = ii[s], jj[s]
    a = np.radians(np.arange(0, 180, 5))
    p = np.outer(ii, np.cos(a)) + np.outer(jj, np.sin(a))
    return float((p.max(0) - p.min(0)).min() * PX + PX)


def analyse(path, width=0.42, over=0.5, gap=0.3, min_patch=0.05, progress=False):
    layers = parse(path)
    if not layers:
        raise SystemExit("no layers found (is this a Bambu / Orca G-code with '; Z_HEIGHT:' comments?)")
    allseg = np.array([s for _, _, c in layers for part in c for s in part])
    lo = np.r_[allseg[:, [0, 2]].min(), allseg[:, [1, 3]].min()] - 1.5
    hi = np.r_[allseg[:, [0, 2]].max(), allseg[:, [1, 3]].max()] + 1.5
    shape = tuple(((hi - lo) / PX).astype(int) + 1)
    st4 = ndimage.generate_binary_structure(2, 1)
    S8 = np.ones((3, 3), bool)
    rad = int(round(width / 2 / PX))
    tol = over * width

    def raster(segs):
        g = np.zeros(shape, bool)
        for x0, y0, x1, y1 in segs:
            r, c = line(int((x0 - lo[0]) / PX), int((y0 - lo[1]) / PX), int((x1 - lo[0]) / PX), int((y1 - lo[1]) / PX))
            g[r, c] = True
        return ndimage.binary_dilation(g, st4, iterations=rad) if segs else g

    def xy(i, j):
        return round(float(lo[0] + i * PX), 2), round(float(lo[1] + j * PX), 2)

    Z = [l[0] for l in layers]
    patches = []                       # every unsupported patch
    chains = []                        # open and closed chains
    open_ch = []                       # (chain index, mask of its last patch)
    hist = []                          # (z, model raster, support raster) of the blocks just below
    # standing: union-find over islands
    parent, info = {}, {}              # info[root] = dict(base cells, area, ...)
    worst_stack = {}
    floating = []
    lab_hist = []                      # (labels, node ids) of the last few layers

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    hmap = np.zeros(shape, np.float32)   # for the picture: summed overhang reach
    first = np.zeros(shape, bool)
    for k, (z, lh, (mseg, sseg, bseg)) in enumerate(layers):
        if progress and k % 20 == 0:
            print(f"   layer {k + 1}/{len(layers)} z {z:.2f}", file=sys.stderr)
        M, S = raster(mseg), raster(sseg)
        solid = M | S
        on_plate = z - lh < 0.05
        if on_plate:
            first |= solid
        # ---------------- overhang
        new_open = []
        if not on_plate and mseg:
            below = np.zeros(shape, bool)
            for zj, Mj, Sj in hist:                        # the model layer under this one, and support under a gap
                if zj < z - 1e-6 and zj >= z - lh - 0.03:
                    below |= Mj
                if zj < z - 1e-6 and zj >= z - lh - gap - 0.03:
                    below |= Sj
            d = ndimage.distance_transform_edt(~below) * PX
            U = M & (d > tol)
            lab, n = ndimage.label(U, structure=S8)
            if n:
                objs = ndimage.find_objects(lab)
                for i in range(1, n + 1):
                    sl = tuple(slice(max(0, s_.start - 6), s_.stop + 6) for s_ in objs[i - 1])
                    m = lab[sl] == i
                    area = float(m.sum() * PX * PX)
                    if area < min_patch:
                        continue
                    dd = np.where(m, d[sl], 0)
                    reach = float(dd.max())
                    pi, pj = np.unravel_index(np.argmax(dd), dd.shape)
                    # anchors: this layer's supported model right next to the patch
                    anc = ndimage.binary_dilation(m, S8, iterations=3) & M[sl] & ~U[sl]
                    ai, aj = np.nonzero(anc)
                    kind = "overhang"
                    if len(ai):
                        ang = np.sort(np.arctan2(aj - pj, ai - pi))
                        gaps = np.diff(np.r_[ang, ang[0] + 2 * np.pi])
                        if gaps.max() < np.pi * 0.72:           # anchors on both sides of the farthest point
                            kind = "bridge"
                    else:
                        kind = "island"
                    ii, jj = np.nonzero(m)
                    cx, cy = xy(ii.mean() + sl[0].start, jj.mean() + sl[1].start)
                    rec = {"layer": k + 1, "z": round(z, 2), "x": cx, "y": cy, "area_mm2": round(area, 2),
                           "reach_mm": round(reach, 2), "kind": kind,
                           "angle_deg": round(math.degrees(math.atan2(reach, lh)), 1)}
                    patches.append(rec)
                    if kind != "bridge":
                        hmap[sl][m] += reach
                    # chain: does it sit on (next to) an open patch of the layer below?
                    full = np.zeros(shape, bool)
                    full[sl] = m
                    grown = ndimage.binary_dilation(m, S8, iterations=int(round((tol + 0.15) / PX)))
                    hit = None
                    for ci, pm in open_ch:
                        if (pm[sl] & grown).any():
                            hit = ci
                            break
                    if hit is None or kind == "bridge" or chains[hit]["kind"] == "bridge":
                        chains.append({"kind": kind, "z0": round(z - lh, 2), "z1": round(z, 2), "layers": 1,
                                       "run_mm": reach, "max_reach_mm": reach, "area_mm2": area, "x": cx, "y": cy,
                                       "x_at_max": cx, "y_at_max": cy, "z_at_max": round(z, 2)})
                        hit = len(chains) - 1
                    else:
                        c = chains[hit]
                        c["z1"] = round(z, 2)
                        c["layers"] += 1
                        c["run_mm"] += reach
                        c["area_mm2"] += area
                        if reach > c["max_reach_mm"]:
                            c["max_reach_mm"], c["x_at_max"], c["y_at_max"], c["z_at_max"] = reach, cx, cy, round(z, 2)
                    new_open.append((hit, full))
        open_ch = new_open
        # ---------------- standing
        lab, n = ndimage.label(solid, structure=S8)
        ids = {}
        objs = ndimage.find_objects(lab)
        for i in range(1, n + 1):
            node = (k, i)
            parent[node] = node
            sl = objs[i - 1]
            m = lab[sl] == i
            below_ids, below_map = [], None
            for zj, plab, pids in reversed(lab_hist):       # the layer below, else through a support gap
                if on_plate or zj >= z - 1e-6 or zj < z - lh - gap - 0.03:
                    continue
                below_ids = [b for b in np.unique(plab[sl][m]) if b > 0]
                if below_ids:
                    below_map = pids
                    break
            if not below_ids:
                ii, jj = np.nonzero(m)
                a = float(m.sum() * PX * PX)
                info[node] = {"cells": (ii + sl[0].start, jj + sl[1].start), "area": a if on_plate else 0.0,
                              "z0": z - lh, "air": not on_plate}
                if not on_plate and a >= 0.3:
                    cx, cy = xy(ii.mean() + sl[0].start, jj.mean() + sl[1].start)
                    floating.append({"z": round(z, 2), "x": cx, "y": cy, "area_mm2": round(a, 2)})
            else:
                roots = {find(below_map[b]) for b in below_ids}
                r0 = roots.pop()
                parent[node] = r0
                for r in roots:                                   # stacks join here: merge their bases
                    parent[r] = r0
                    a_, b_ = info[r0], info.pop(r)
                    a_["cells"] = (np.r_[a_["cells"][0], b_["cells"][0]], np.r_[a_["cells"][1], b_["cells"][1]])
                    a_["area"] += b_["area"]
                    a_["z0"] = min(a_["z0"], b_["z0"])
                    a_.pop("w", None)
            ids[i] = node
        for r in {find(v) for v in ids.values()}:
            b = info[r]
            if "w" not in b:
                b["w"] = narrow_width(*b["cells"])
                b["key"] = (int(b["cells"][0].min()), int(b["cells"][1].min()), len(b["cells"][0]))
            h = z - b["z0"]
            key = b["key"]
            cx, cy = xy(b["cells"][0].mean(), b["cells"][1].mean())
            rec = {"height_mm": round(h, 2), "contact_mm2": round(b["area"], 1), "narrow_mm": round(b["w"], 2),
                   "slender": round(h / b["w"], 2), "x": cx, "y": cy, "from_z": round(b["z0"], 2)}
            if key not in worst_stack or h > worst_stack[key]["height_mm"]:
                worst_stack[key] = rec
        lab_hist.append((z, lab, ids))
        hist.append((z, M, S))
        while hist and hist[0][0] < z - 1.0:
            hist.pop(0)
            lab_hist.pop(0)
    for c in chains:
        hgt = max(c["z1"] - c["z0"], 1e-6)
        c["height_mm"] = round(hgt, 2)
        c["angle_deg"] = round(math.degrees(math.atan2(c["run_mm"], hgt)), 1)
        for f in ("run_mm", "max_reach_mm", "area_mm2"):
            c[f] = round(c[f], 2)
    return {"layers": len(layers), "z_top": Z[-1], "patches": patches, "chains": chains,
            "stacks": sorted(worst_stack.values(), key=lambda s: -s["slender"]), "floating": floating,
            "first_layer_mm2": round(float(first.sum() * PX * PX), 1),
            "_hmap": hmap, "_first": first, "_lo": lo}


def verdict(res, a):
    fails = []
    for c in res["chains"]:
        if c["kind"] == "bridge":
            if 2 * c["max_reach_mm"] > a.bridge:
                fails.append(("bridge", f"bridge {2 * c['max_reach_mm']:.1f} mm long at x {c['x_at_max']} y "
                              f"{c['y_at_max']} z {c['z_at_max']} (limit {a.bridge})", c))
            continue
        if c["max_reach_mm"] > a.air:
            fails.append(("air", f"printed in the air: {c['max_reach_mm']:.2f} mm past the layer below at x "
                          f"{c['x_at_max']} y {c['y_at_max']} z {c['z_at_max']} (limit {a.air})", c))
        elif c["angle_deg"] > a.angle and c["run_mm"] > a.run:
            fails.append(("overhang", f"overhang {c['angle_deg']:.0f} deg from vertical for {c['layers']} layers, z "
                          f"{c['z0']}-{c['z1']}, {c['run_mm']:.2f} mm sideways, {c['area_mm2']:.1f} mm2, at x "
                          f"{c['x_at_max']} y {c['y_at_max']} (limits {a.angle} deg, {a.run} mm)", c))
    for s in res["stacks"]:
        if s["height_mm"] <= a.tall:
            continue
        if s["contact_mm2"] < a.contact:
            fails.append(("contact", f"stack {s['height_mm']:.1f} mm tall on {s['contact_mm2']:.1f} mm2 of plate "
                          f"(narrow width {s['narrow_mm']:.1f} mm) at x {s['x']} y {s['y']} (limit {a.contact} mm2)", s))
        elif s["slender"] > a.slender:
            fails.append(("slender", f"stack {s['height_mm']:.1f} mm tall on a contact only {s['narrow_mm']:.1f} mm "
                          f"wide ({s['contact_mm2']:.0f} mm2), height/width {s['slender']:.1f} at x {s['x']} y "
                          f"{s['y']} (limit {a.slender})", s))
    for f in res["floating"]:
        fails.append(("floating", f"island of {f['area_mm2']} mm2 starts with nothing under it at x {f['x']} y "
                      f"{f['y']} z {f['z']}", f))
    return fails


def picture(res, fails, out):
    from PIL import Image, ImageDraw
    h = res["_hmap"]
    img = np.full(h.shape + (3,), 255, np.uint8)
    img[res["_first"]] = (205, 205, 205)
    t = np.clip(h / 2.0, 0, 1)
    on = h > 0
    img[on] = np.c_[255 * np.ones(on.sum()), 200 * (1 - t[on]), 40 * (1 - t[on])].astype(np.uint8)
    im = Image.fromarray(np.transpose(img, (1, 0, 2))[::-1])
    dr = ImageDraw.Draw(im)
    lo = res["_lo"]
    for kind, _msg, c in fails:
        x = c.get("x_at_max", c.get("x"))
        y = c.get("y_at_max", c.get("y"))
        px, py = (x - lo[0]) / PX, im.size[1] - (y - lo[1]) / PX
        col = {"air": (200, 0, 0), "overhang": (200, 0, 0), "bridge": (160, 0, 160)}.get(kind, (0, 60, 200))
        dr.ellipse([px - 40, py - 40, px + 40, py + 40], outline=col, width=5)
    im.save(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gcode")
    ap.add_argument("--width", type=float, default=0.42, help="line width, mm (default 0.42)")
    ap.add_argument("--over", type=float, default=0.5, help="unsupported = more than this x line width past the "
                    "layer below (default 0.5)")
    ap.add_argument("--air", type=float, default=1.0, help="FAIL: one-sided reach in one layer over this, mm (1.0)")
    ap.add_argument("--angle", type=float, default=55.0, help="FAIL: chain steeper than this from vertical (55)")
    ap.add_argument("--run", type=float, default=1.5, help="... with a sideways run over this, mm (1.5)")
    ap.add_argument("--bridge", type=float, default=10.0, help="FAIL: bridge longer than this, mm (10)")
    ap.add_argument("--tall", type=float, default=3.0, help="standing check applies above this height, mm (3)")
    ap.add_argument("--contact", type=float, default=25.0, help="FAIL: tall stack on less plate than this, mm2 (25)")
    ap.add_argument("--slender", type=float, default=2.5, help="FAIL: height over narrow contact width above this "
                    "(2.5)")
    ap.add_argument("--gap", type=float, default=0.3, help="support up to this far under a layer still holds it, mm "
                    "(0.3)")
    ap.add_argument("--json", help="write the full result here")
    ap.add_argument("--png", help="write a map: grey first layer, yellow-red overhang, circles on the failures")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    res = analyse(a.gcode, a.width, a.over, a.gap, progress=a.verbose)
    fails = verdict(res, a)
    ch = [c for c in res["chains"] if c["kind"] != "bridge"]
    br = [c for c in res["chains"] if c["kind"] == "bridge"]
    area = sum(c["area_mm2"] for c in ch)
    print(f"{res['layers']} layers to z {res['z_top']:.2f} mm; first layer {res['first_layer_mm2']:.0f} mm2 without brim")
    print(f"unsupported overhang (over {a.over} x {a.width} mm past the layer below): {len(ch)} chain(s), "
          f"{area:.1f} mm2 summed over height; bridges: {len(br)}, longest "
          f"{max([2 * c['max_reach_mm'] for c in br], default=0):.1f} mm")
    for c in sorted(ch, key=lambda c: -c["area_mm2"])[:12]:
        print(f"   z {c['z0']:5.2f}-{c['z1']:5.2f} ({c['layers']:2d} layers): {c['angle_deg']:4.0f} deg from vertical, run "
              f"{c['run_mm']:5.2f} mm, worst layer {c['max_reach_mm']:.2f} mm, {c['area_mm2']:5.1f} mm2 at x "
              f"{c['x_at_max']} y {c['y_at_max']}")
    print(f"stacks standing on the plate: {len(res['stacks'])}; the most slender:")
    for s in res["stacks"][:8]:
        print(f"   {s['height_mm']:5.2f} mm tall on {s['contact_mm2']:6.1f} mm2, narrow width {s['narrow_mm']:5.2f} mm, "
              f"height/width {s['slender']:.2f}, at x {s['x']} y {s['y']}")
    print(f"islands starting in mid-air: {len(res['floating'])}")
    if a.png:
        picture(res, fails, a.png)
    if a.json:
        out = {k: v for k, v in res.items() if not k.startswith("_")}
        out["fails"] = [{"kind": k, "msg": m} for k, m, _ in fails]
        out["limits"] = {k: getattr(a, k) for k in ("width", "over", "air", "angle", "run", "bridge", "tall",
                                                    "contact", "slender")}
        json.dump(out, open(a.json, "w"), indent=1)
    if fails:
        print(f"FAIL: {len(fails)} problem(s)")
        for _k, m, _c in fails[:40]:
            print("   - " + m)
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
