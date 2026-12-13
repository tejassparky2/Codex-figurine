"""As-printed prediction for the lash coupon: which tool's VISIBLE path covers each band / dot, from the sliced G-code.

For every centreline sample of every band (coupon_layout.json, model mm) -> print frame (export offset + READY build
transform) -> nearest visible extrusion point (Outer wall, Overhang wall, Top surface, Gap infill, Bridge; sampled every
0.04 mm along each path, at the layer's mid height) -> its tool.  A sample "survives" when that tool is the band's
tool.  The nearest-path rule is a Voronoi model of the beads (equal widths assumed); it ignores squish, ooze and
layer-to-layer flow, so it predicts dropouts from path planning, not the printer's real limits.

Cross sections every 0.25 mm across each band (step 0.02 mm) give a predicted printed width (run of the band's tool
through the centre).  Dots: the tool at the centre and the predicted area (tangent-plane grid, 0.02 mm cells).

usage: gcode_predict.py READY.3mf export.3mf.placement.json coupon_layout.json plate_1.gcode OUT.json OUT.md
"""
import json
import re
import sys
import zipfile

import numpy as np
from scipy.spatial import cKDTree

ready, place, layout, gcode, out_json, out_md = sys.argv[1:7]
VISIBLE = {"Outer wall", "Overhang wall", "Top surface", "Gap infill", "Bridge"}
TOOL = {0: 3, 1: 0, 2: 1}                      # label -> G-code tool (skin T3, black T0, white T1)
NAME = {0: "black", 1: "white", 2: "unused", 3: "skin"}

# ---- model -> print transform
z = zipfile.ZipFile(ready)
root = z.read("3D/3dmodel.model").decode()
M = np.array([float(x) for x in re.search(r'<item objectid="\d+"[^>]*transform="([^"]+)"', root).group(1).split()])
R, t = M[:9].reshape(3, 3), M[9:]
off = np.array(json.load(open(place))["offset"])


def to_print(p):
    return (np.asarray(p, float) + off) @ R + t


def dir_print(d):
    return np.asarray(d, float) @ R


# ---- G-code: visible extrusion points
pts, tools = [], []
tool, typ, zc, lh, x, y, rel = 0, None, 0.0, 0.16, None, None, True
for ln in open(gcode, encoding="utf-8", errors="replace"):
    if ln.startswith(";TYPE:"):
        typ = ln[6:].strip(); continue
    if ln.startswith(";Z:"):
        zc = float(ln[3:]); continue
    if ln.startswith(";HEIGHT:"):
        lh = float(ln[8:]); continue
    if ln.startswith("M82"):
        rel = False
    if ln[:1] == "T" and ln[1:2].isdigit():
        tool = int(re.match(r"T(\d+)", ln).group(1)); continue
    if ln.startswith("G1 ") or ln.startswith("G0 ") or ln.startswith("G2 ") or ln.startswith("G3 "):
        mx = re.search(r" X(-?[\d.]+)", ln); my = re.search(r" Y(-?[\d.]+)", ln); me = re.search(r" E(-?[\d.]+)", ln)
        nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
        if me and float(me.group(1)) > 0 and typ in VISIBLE and x is not None and (mx or my):
            L = np.hypot(nx - x, ny - y)
            k = max(2, int(L / 0.04) + 1)
            s = np.linspace(0, 1, k)
            pts.append(np.stack([x + (nx - x) * s, y + (ny - y) * s, np.full(k, zc - lh / 2)], 1))
            tools.append(np.full(k, tool, np.int8))
        x, y = nx, ny
P = np.vstack(pts); TL = np.concatenate(tools)
tree = cKDTree(P)
print(f"visible path points {len(P):,}; tools {np.bincount(TL)}")


INSET = 0.2   # path centrelines sit ~half a line width inside the surface: query there, along -normal


def tool_at(Q, n=None):
    if n is not None:
        Q = Q - INSET * np.asarray(n) * np.array([1.0, 1.0, 0.0])   # horizontal inset only (walls); 0 on tops
    d, j = tree.query(Q)
    return TL[j], d


lay = json.load(open(layout))
res = []
for f in lay["features"]:
    lab = f["label"]; want = TOOL[lab]
    kind = f.get("kind")
    if kind in ("stripe", "disc"):
        continue
    C = np.asarray(f["centre"], float)
    if "radius" in f:                       # dot
        c = to_print(C)[0]; n = dir_print(np.asarray(f["normal"], float))[0]
        a = np.cross(n, [1, 0, 0]); a /= np.linalg.norm(a); b = np.cross(n, a)
        g = np.arange(-1.5, 1.5001, 0.02)
        U, Vv = np.meshgrid(g, g)
        Q = c + U.ravel()[:, None] * a + Vv.ravel()[:, None] * b
        tl, _ = tool_at(Q, n)
        ctr_tool, dist = tool_at(c[None], n)
        area = float((tl == want).sum() * 0.02 * 0.02) if lab == 1 else float(((tl == want) & (np.hypot(U, Vv).ravel() < 0.95)).sum() * 0.0004)
        res.append(dict(id=f["id"], kind=f["kind"], row=f["row"], area_design=f["area"], slope=f["slope_print_deg"][1],
                        centre_tool=NAME[int(ctr_tool[0])], ok=bool(ctr_tool[0] == want),
                        area_pred=round(area, 3), path_dist=round(float(dist[0]), 3)))
        continue
    Pp = to_print(C)
    if kind == "lash":
        # centreline of the lash = rim pushed out by w/2 along the surface, away from the eye centre
        cen = Pp.mean(0)
        out = Pp - cen
        nrm = dir_print(np.array([0, 0, 1.0]))
        out -= np.outer(out @ nrm, nrm); out /= np.linalg.norm(out, axis=1, keepdims=True)
        Pp = Pp + out * f["width"] / 2
        Tn = np.gradient(Pp, axis=0); Tn /= np.linalg.norm(Tn, axis=1, keepdims=True)
        Mm = out
        Nn = np.repeat(nrm[None], len(Pp), 0)
    else:
        Nn = dir_print(np.asarray(f["normal"], float)); Tn = dir_print(np.asarray(f["tangent"], float))
        Mm = np.cross(Nn, Tn); Mm /= np.linalg.norm(Mm, axis=1, keepdims=True)
    tl, dist = tool_at(Pp, Nn)
    hit = tl == want
    # longest run of misses (samples are 0.05 mm apart)
    run, best = 0, 0
    for h in hit:
        run = 0 if h else run + 1; best = max(best, run)
    seg = np.diff(Pp, axis=0); step = float(np.median(np.linalg.norm(seg, axis=1))) if len(seg) else 0.05
    breaks = int(((~hit[1:]) & hit[:-1]).sum())
    # predicted printed width: cross sections every ~0.25 mm
    widths = []
    every = max(1, int(round(0.25 / max(step, 1e-3))))
    off_ = np.arange(-1.0, 1.0001, 0.02)
    for i in range(0, len(Pp), every):
        Q = Pp[i] + off_[:, None] * Mm[i]
        tq, _ = tool_at(Q, Nn[i])
        h = tq == want
        c0 = len(off_) // 2
        if not h[c0]:
            widths.append(0.0); continue
        lo = c0
        while lo > 0 and h[lo - 1]: lo -= 1
        hi = c0
        while hi < len(h) - 1 and h[hi + 1]: hi += 1
        widths.append((hi - lo + 1) * 0.02)
    widths = np.array(widths)
    zr = Pp[:, 2]
    res.append(dict(id=f["id"], kind=kind, row=f.get("row"), direction=f.get("direction"), width=f["width"],
                    slope=f["slope_print_deg"], survive=round(float(hit.mean()), 3),
                    longest_gap_mm=round(best * step, 2), breaks=breaks,
                    width_pred_median=round(float(np.median(widths)), 3) if len(widths) else None,
                    width_pred_p10=round(float(np.percentile(widths, 10)), 3) if len(widths) else None,
                    z_span=[round(float(zr.min()), 2), round(float(zr.max()), 2)],
                    path_dist_med=round(float(np.median(dist)), 3)))
json.dump(res, open(out_json, "w"), indent=1)

# ---- markdown table
rows = {r[0]: r for r in lay["rows"]}
lines = ["| Row (print slope) | colour | dir | " + " | ".join(f"{w:g}" for w in lay["widths"]) + " |",
         "|---|---|---|" + "---|" * len(lay["widths"])]
for rn, phi, kind in lay["rows"]:
    for d in ("H", "V"):
        cells = []
        sl = None
        for w in lay["widths"]:
            r = next((x for x in res if x.get("row") == rn and x.get("direction") == d and abs(x["width"] - w) < 1e-6
                      and x["kind"] in ("black", "white")), None)
            if r is None:
                cells.append("-"); continue
            sl = r["slope"][1]
            cells.append(f"{r['survive'] * 100:.0f}% gap {r['longest_gap_mm']:.2f} w {r['width_pred_median']:.2f}")
        lines.append(f"| {rn} ({sl:.0f} deg) | {'black on skin' if kind == 'black' else 'white on black'} | {d} | " + " | ".join(cells) + " |")
lines += ["", "| Feature | slope | centre tool | design area mm2 | predicted area mm2 |", "|---|---|---|---|---|"]
for r in res:
    if "area_design" in r:
        lines.append(f"| {r['id']} | {r['slope']:.0f} | {r['centre_tool']}{'' if r['ok'] else ' (WRONG)'} | {r['area_design']:g} | {r['area_pred']:.2f} |")
lines += ["", "| Lash | width | survive | longest gap mm | predicted width median / p10 |", "|---|---|---|---|---|"]
for r in res:
    if r["kind"] == "lash":
        lines.append(f"| {r['id']} | {r['width']:g} | {r['survive'] * 100:.0f}% | {r['longest_gap_mm']:.2f} | {r['width_pred_median']:.2f} / {r['width_pred_p10']:.2f} |")
open(out_md, "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
