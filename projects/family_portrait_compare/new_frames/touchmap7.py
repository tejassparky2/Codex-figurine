"""Where do the slicer's supports touch a one-piece pair of glasses, and how strong is the frame there?
Reads the REAL G-code of a plate written by export7.py (the plate's .json holds each object's worn->plate transform),
maps every support-interface extrusion back onto the pair (the idea of scripts/fragile_gate.py contacts_check, for
Bambu G-code and a part that has no body), and reports per pair:

  touches   interface samples (every STEP mm of extrusion) with the pair straight above, within REACH mm:
            by face class - back of the rim / arm inside / arm underside (hidden), rim outer edge, lens-opening wall,
            front / arm outside (VISIBLE) - with the touching area (samples x STEP x line width);
  trapped   support of ANY kind (base, interface) that lies inside a lens opening, between the front and the back of
            the rim (more than 0.6 mm in front of the rim's back face there): it has to be levered out through
            the ring.  Must be 0 mm;
  section   the local frame cross-section at every touch: rim -> rim_sections.py of the build's voxel file;
            arm -> the arm's section at that depth (same voxels);
  lever     the force that breaks the frame at that section when the touch point is pushed with the pair held at the
            nearest hinge block: 30 MPa x section^1.5 / 6 / lever (fragile_gate's lever_break_N; lever = distance
            from the touch to that block, at least LEVER_MIN mm).  With --ref-vox the same touches are also priced
            on an earlier build (v4/v5 voxels) for comparison.
Pictures (--png): the pair in the worn frame from the back, the front and below with the touched faces coloured
(green = hidden, orange = rim edge, red = visible, magenta = trapped), and the plate as it prints from the bed front
and from the side, drawn from the G-code (black glasses, orange trees, red interface).
Exit 1 when a visible or trapped touch is found (above the noise floors).

usage: python touchmap7.py <plate.3mf> <slice_dir> [--json out.json] [--png out.png] [--ref-vox vox4]
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import raycam  # noqa: E402
import export7 as e7  # noqa: E402

STEP, WIDTH = 0.15, 0.42
REACH = 0.75           # the pair starts at most this far above an interface line (top gap 0.2 + up to 4 layers)
SIGMA = 30.0           # MPa, PLA across the layers (fragile_gate.py)
LEVER_MIN = 3.0
INSIDE = 0.6           # a support counts as inside a lens ring when it is this far in front of the rim's back there
NOISE_MM2 = 0.3        # a visible / trapped touch under this area is mapping noise
_num = re.compile(r"([XYZEFIJ])(-?\d*\.?\d+)")


def parse(path):
    """-> list of (z, feature, x0, y0, x1, y1) for every extruding move; arcs cut into chords."""
    out, x, y, z, feat = [], 0.0, 0.0, 0.0, ""
    for ln in open(path, encoding="utf-8", errors="replace"):
        if ln.startswith("; Z_HEIGHT:"):
            z = float(ln.split(":")[1])
            continue
        if ln.startswith("; FEATURE:"):
            feat = ln.split(":", 1)[1].strip()
            continue
        if not ln.startswith(("G1 ", "G0 ", "G2 ", "G3 ")):
            continue
        d = dict((k, float(v)) for k, v in _num.findall(ln.split(";")[0]))
        nx, ny = d.get("X", x), d.get("Y", y)
        if d.get("E", 0) > 0 and (nx != x or ny != y) and feat != "Custom":
            if ln[1] in "23" and ("I" in d or "J" in d):
                cx, cy = x + d.get("I", 0.0), y + d.get("J", 0.0)
                a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                if ln[1] == "2" and a1 >= a0:
                    a1 -= 2 * math.pi
                if ln[1] == "3" and a1 <= a0:
                    a1 += 2 * math.pi
                r = math.hypot(x - cx, y - cy)
                px_, py_ = x, y
                for t in np.linspace(a0, a1, max(2, int(abs(a1 - a0) * r / 0.2) + 1))[1:]:
                    qx, qy = cx + r * math.cos(t), cy + r * math.sin(t)
                    out.append((z, feat, px_, py_, qx, qy))
                    px_, py_ = qx, qy
            else:
                out.append((z, feat, x, y, nx, ny))
        x, y = nx, ny
    return out


def samples(segs):
    """points every STEP mm along the segments: (n, 3) with z"""
    pts = []
    for z, _f, x0, y0, x1, y1 in segs:
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / STEP + 0.5))
        t = (np.arange(n) + 0.5) / n
        pts.append(np.c_[x0 + t * (x1 - x0), y0 + t * (y1 - y0), np.full(n, z)])
    return np.vstack(pts) if pts else np.zeros((0, 3))


def arm_sections(vox, name):
    """arm cross-section (mm2) by depth for each side: {-1: (gt, area), +1: ...}; and the hinge-block depth"""
    q = np.load(H / f"{vox}_{name}.npz")
    keep, gx, gt = q["keep"], q["gx"], q["gt"]
    vx = float(gx[1] - gx[0])
    xm = 0.5 * (gx[0] + gx[-1])
    return {s: (gt, keep[(np.sign(gx - xm) == s)].sum((0, 1)) * vx * vx) for s in (-1, 1)}


def rim_table(vox, name):
    import rim_sections
    return rim_sections.sections(H / f"{vox}_{name}.npz", H / f"masks2_{name}.npz")


def section_at(W, cls, rim, arms):
    """local frame section (mm2) at worn points W (n,3) with face classes cls"""
    out = np.zeros(len(W))
    for i, (w, c) in enumerate(zip(W, cls)):
        if c in (e7.ARM_IN, e7.ARM_OUT, e7.ARM_UNDER, e7.ARM_TOP) and w[1] > e7.YCUT + 1.0:
            gt, a = arms[1 if w[0] > 0 else -1]
            out[i] = float(np.interp(w[1], gt, a))
        else:
            k = np.argmin((rim[:, 0] - w[0]) ** 2 + (rim[:, 1] - w[2]) ** 2)
            out[i] = rim[k, 4]
    return out


def lever_of(W, xmax):
    """distance from the touch to the nearest hinge block (the rim ends at |x| = xmax, y about YCUT)"""
    blk = np.c_[np.sign(W[:, 0]) * xmax, np.full(len(W), e7.YCUT), W[:, 2]]
    return np.maximum(np.hypot(W[:, 0] - blk[:, 0], W[:, 1] - blk[:, 1]), LEVER_MIN)


def run(plate, slice_dir, ref_vox=None, png=None, log=print):
    meta = json.load(open(str(plate) + ".json"))
    segs = parse(Path(slice_dir) / "plate_1.gcode")
    model = [s for s in segs if not s[1].startswith(("Support", "Brim", "Skirt"))]
    sup_i = [s for s in segs if s[1] == "Support interface"]
    sup_all = [s for s in segs if s[1].startswith("Support")]
    mxy = np.array([[s[2], s[3]] for s in model] + [[s[4], s[5]] for s in model])
    res = {"plate": str(plate), "orientation": meta["orientation"], "support_interface_mm": 0.0, "pairs": {}}
    Pi, Pa = samples(sup_i), samples(sup_all)
    res["support_interface_mm"] = round(len(Pi) * STEP, 1)
    res["support_mm"] = round(len(Pa) * STEP, 1)
    pics = []
    # the slicer may shift the whole plate: compare the model extrusion box with the meshes
    boxes = []
    loaded = []
    for o in meta["objects"]:
        L, F = e7.load_pair(o["name"], meta["src"])
        R, t = np.array(o["R"]), np.array(o["t"])
        P = L @ R.T + t
        loaded.append((o, L, F, R, t, P))
        boxes.append(P)
    allp = np.vstack(boxes)
    shift = np.r_[(mxy.min(0) + mxy.max(0)) / 2 - (allp[:, :2].min(0) + allp[:, :2].max(0)) / 2, 0.0]
    res["gcode_minus_plate_mm"] = [round(float(v), 3) for v in shift[:2]]
    seen = {}
    for o, L, F, R, t, P in loaded:
        name = o["name"]
        key = name if name not in seen else f"{name}#{seen[name] + 1}"
        seen[name] = seen.get(name, 0) + 1
        P = P + shift
        t = t + shift
        cls = e7.classify(L, F, e7.lens_holes(name, meta["vox"]))
        sc = raycam.scene_of(P, F)
        lo, hi = P.min(0) - 1.0, P.max(0) + 1.0
        near = ((Pi[:, :2] > lo[:2]) & (Pi[:, :2] < hi[:2])).all(1)
        Q = Pi[near]
        info = {"interface_mm": round(len(Q) * STEP, 1)}
        tf = np.zeros(len(F), np.int8)                    # 1 hidden, 2 edge, 3 visible, 4 trapped
        if len(Q):
            # the interface line is the TOP of its layer: look up from just under it
            r_ = sc.run((Q - [0, 0, 0.15]).astype(np.float32), np.repeat(np.array([[0, 0, 1.0]], np.float32), len(Q), 0),
                        output=1)
            hit = (r_["geomID"] >= 0) & (r_["tfar"] <= REACH + 0.15)
            prim = r_["primID"][hit].astype(np.int64)
            Wq = (Q[hit] + np.c_[np.zeros(hit.sum()), np.zeros(hit.sum()), r_["tfar"][hit] - 0.15] - t) @ R
            c = cls[prim]
            a1 = STEP * WIDTH
            holes = e7.lens_holes(name, meta["vox"])
            rim, arms = rim_table(meta["vox"], name), arm_sections(meta["vox"], name)
            sec = section_at(Wq, c, rim, arms)
            xmax = np.abs(L[L[:, 1] < e7.YCUT][:, 0]).max()
            lev = lever_of(Wq, xmax)
            brk = SIGMA * sec ** 1.5 / 6.0 / lev
            info["touch_mm2"] = round(float(hit.sum() * a1), 2)
            info["by_class_mm2"] = {e7.CLASS_NAMES[k]: round(float((c == k).sum() * a1), 2) for k in range(8)
                                    if (c == k).any()}
            vis = np.isin(c, e7.VISIBLE)
            info["visible_mm2"] = round(float(vis.sum() * a1), 2)
            info["arm_outside_mm2"] = round(float((c == e7.ARM_OUT).sum() * a1), 2)
            info["lens_wall_mm2"] = round(float((c == e7.LENS).sum() * a1), 2)
            info["hidden_mm2"] = round(float(np.isin(c, e7.HIDDEN).sum() * a1), 2)
            info["edge_mm2"] = round(float((c == e7.EDGE).sum() * a1), 2)
            if hit.any():
                k = int(np.argmin(brk))
                info["section_at_touch_mm2"] = {"min": round(float(sec.min()), 2), "5pct": round(float(np.percentile(sec, 5)), 2),
                                                "median": round(float(np.median(sec)), 2)}
                info["worst_touch"] = {"worn_xyz": [round(float(v), 1) for v in Wq[k]], "class": e7.CLASS_NAMES[c[k]],
                                       "section_mm2": round(float(sec[k]), 2), "lever_mm": round(float(lev[k]), 1),
                                       "break_N": round(float(brk[k]), 2)}
                if ref_vox:
                    rim0, arms0 = rim_table(ref_vox, name), arm_sections(ref_vox, name)
                    sec0 = section_at(Wq, c, rim0, arms0)
                    brk0 = SIGMA * sec0 ** 1.5 / 6.0 / lev
                    k0 = int(np.argmin(brk0))
                    info["ref"] = {"vox": ref_vox, "section_min_mm2": round(float(sec0.min()), 2),
                                   "worst_break_N": round(float(brk0[k0]), 2),
                                   "same_touch_section_mm2": round(float(sec0[k]), 2),
                                   "same_touch_break_N": round(float(brk0[k]), 2)}
            tf[prim[np.isin(c, e7.HIDDEN)]] = 1
            tf[prim[c == e7.EDGE]] = 2
            tf[prim[vis | (c == e7.ARM_OUT)]] = 3
            tf[prim[c == e7.LENS]] = 4
        # trapped: any support inside a lens opening, between the front and the back of the rim
        nearA = ((Pa[:, :2] > lo[:2]) & (Pa[:, :2] < hi[:2])).all(1) & (Pa[:, 2] < hi[2])
        Wa = (Pa[nearA] - t) @ R
        holes = e7.lens_holes(name, meta["vox"])
        inh = e7.in_hole(holes, Wa[:, 0], Wa[:, 2])
        # the rim's own depth range at the nearest point of the ring: a support is INSIDE the ring when it lies
        # between the front and the back of the rim there, more than INSIDE mm in front of the back face (a support
        # that only wraps the rounded back corner pulls out backwards)
        front = L[L[:, 1] < e7.YCUT]
        from scipy.spatial import cKDTree
        tr = cKDTree(front[:, [0, 2]])
        trapped_mm = 0.0
        if inh.any():
            Wh = Wa[inh]
            _, nn = tr.query(Wh[:, [0, 2]])
            nb = tr.query_ball_point(front[nn][:, [0, 2]], 0.8)
            deep = np.array([front[b, 1].max() - w[1] if w[1] > front[b, 1].min() + 0.2 else 0.0 for b, w in zip(nb, Wh)])
            ins = deep > INSIDE
            info["deepest_in_ring_mm"] = round(float(deep.max()), 2)
            trapped_mm = float(ins.sum() * STEP)
            info["trapped_points_worn"] = [[round(float(v), 1) for v in w] for w in Wh[ins][:: max(1, ins.sum() // 6)]][:6]
        info["trapped_support_mm"] = round(trapped_mm, 1)
        res["pairs"][key] = info
        pics.append((key, L, F, tf))
    bad_v = sum(p.get("visible_mm2", 0) for p in res["pairs"].values())
    bad_t = sum(p["trapped_support_mm"] for p in res["pairs"].values())
    res["verdict"] = "PASS" if bad_v <= NOISE_MM2 and bad_t <= 1.0 else "FAIL"
    if png:
        picture(pics, segs, png)
    return res


def picture(pics, segs, out):
    from PIL import Image, ImageDraw, ImageFont
    HEX = ["#3A3A40", "#18B05A", "#F08A24", "#E01818", "#D010D0"]
    try:
        font = ImageFont.truetype("arial.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    tiles = []
    for key, L, F, tf in pics[:2]:
        # make every touched face readable: spread the mark to faces within 0.25 mm
        from scipy.spatial import cKDTree
        cen = L[F].mean(1)
        lab = np.zeros(len(F), np.int64)
        for v in (1, 2, 3, 4):
            if (tf == v).any():
                d, _ = cKDTree(cen[tf == v]).query(cen, distance_upper_bound=0.25)
                lab[np.isfinite(d)] = v
        c = (L.min(0) + L.max(0)) / 2
        row = []
        for cap, view, hw, hh in ((f"{key}: from the BACK (hidden, glued side)", [0, -1, 0], 24, 12),
                                  (f"{key}: from the FRONT", [0, 1, 0], 24, 12),
                                  (f"{key}: from BELOW", [0, 0, 1], 24, 18)):
            img, _, _ = raycam.render(L, F, lab, HEX, view, c, hw, hh, px=hw / 300)
            im = Image.fromarray(img)
            dr = ImageDraw.Draw(im)
            dr.rectangle([0, 0, im.size[0], 30], fill=(240, 240, 240))
            dr.text((8, 5), cap, fill=(10, 10, 10), font=font)
            row.append(im)
        tiles.append(row)
    # the plate as it prints: seen from the bed front (x, z) and from the right side (y, z).  Painter's order: the
    # far lines first, the near ones over them, darker with distance, so the trees read as separate trunks.
    A = np.array([(s[0], s[2], s[3], s[4], s[5]) for s in segs])
    kind = np.array([2 if s[1] == "Support interface" else 1 if s[1].startswith("Support") else 3 if s[1] in ("Brim", "Skirt") else 0
                     for s in segs])
    PX = 0.06
    views = []
    base = {1: np.array([245, 160, 60.0]), 3: np.array([190, 190, 190.0]), 0: np.array([40, 40, 48.0]), 2: np.array([225, 20, 20.0])}
    for cap, ax, dax, near_low in (("as it prints, seen from the bed FRONT", (1, 3), (2, 4), True),
                                   ("as it prints, seen from the bed's RIGHT side", (2, 4), (1, 3), False)):
        lo, hi = A[:, list(ax)].min() - 2, A[:, list(ax)].max() + 2
        Wd, Hd = int((hi - lo) / PX) + 1, int((A[:, 0].max() + 3) / PX) + 1
        img = np.full((Hd, Wd, 3), 245, np.uint8)
        dep = (A[:, dax[0]] + A[:, dax[1]]) / 2
        dn = (dep - dep.min()) / max(np.ptp(dep), 1e-6)
        if not near_low:
            dn = 1 - dn                                        # dn = 0 nearest the viewer
        hz = max(1, int(0.12 / PX))
        for i in np.argsort(-dn):
            z, a0, a1 = A[i, 0], A[i, ax[0]], A[i, ax[1]]
            r1 = Hd - 1 - int(z / PX)
            c0, c1 = sorted((int((a0 - lo) / PX), int((a1 - lo) / PX)))
            sh = 1.0 - 0.45 * dn[i] if kind[i] != 0 else 1.0 + 1.6 * dn[i]
            img[max(0, r1 - hz): r1 + 1, c0: c1 + 1 + int(0.42 / PX)] = np.clip(base[int(kind[i])] * sh, 0, 255)
        im = Image.fromarray(img)
        dr = ImageDraw.Draw(im)
        dr.text((8, 5), cap + ": dark = glasses, orange = tree support, red = interface (the touching layer)",
                fill=(10, 10, 10), font=font)
        views.append(im)
    w = max(sum(t.size[0] for t in row) for row in tiles)
    w = max(w, max(v.size[0] for v in views))
    h = sum(row[0].size[1] for row in tiles) + sum(v.size[1] for v in views) + 40
    sheet = Image.new("RGB", (w, h), "white")
    y = 0
    for row in tiles:
        x = 0
        for t in row:
            sheet.paste(t, (x, y))
            x += t.size[0]
        y += max(t.size[1] for t in row)
    ImageDraw.Draw(sheet).text((8, y + 8), "touch map: green = support touches a hidden face, orange = rim outer edge, "
                               "red = a VISIBLE face, magenta = wall of a lens opening", fill=(10, 10, 10), font=font)
    y += 40
    for v in views:
        sheet.paste(v, (0, y))
        y += v.size[1]
    sheet.save(out, quality=88)


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0)
    a = sys.argv

    def opt(k):
        return a[a.index(k) + 1] if k in a else None
    res = run(Path(a[1]), Path(a[2]), opt("--ref-vox"), opt("--png"))
    if opt("--json"):
        json.dump(res, open(opt("--json"), "w"), indent=1)
    print(f"{Path(a[1]).name} ({res['orientation']}): support {res['support_mm']:.0f} mm of line, interface "
          f"{res['support_interface_mm']:.0f} mm; G-code shift {res['gcode_minus_plate_mm']}")
    for k, p in res["pairs"].items():
        print(f"  {k}: touching {p.get('touch_mm2', 0)} mm2: hidden {p.get('hidden_mm2', 0)}, rim edge {p.get('edge_mm2', 0)}, "
              f"VISIBLE {p.get('visible_mm2', 0)}, lens wall {p.get('lens_wall_mm2', 0)}; trapped support in a lens "
              f"opening {p['trapped_support_mm']} mm")
        if "by_class_mm2" in p:
            print("     ", p["by_class_mm2"])
        if "worst_touch" in p:
            w = p["worst_touch"]
            print(f"      section at the touches: min {p['section_at_touch_mm2']['min']} / median "
                  f"{p['section_at_touch_mm2']['median']} mm2; worst touch {w['class']} at worn {w['worn_xyz']}: "
                  f"{w['section_mm2']} mm2, lever {w['lever_mm']} mm -> breaks at {w['break_N']} N"
                  + (f"  (ref {p['ref']['vox']}: {p['ref']['same_touch_section_mm2']} mm2 -> "
                     f"{p['ref']['same_touch_break_N']} N; ref worst {p['ref']['worst_break_N']} N)" if "ref" in p else ""))
    print(res["verdict"])
    sys.exit(0 if res["verdict"] == "PASS" else 1)
