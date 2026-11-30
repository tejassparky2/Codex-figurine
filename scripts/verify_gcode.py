#!/usr/bin/env python3
"""Check a sliced G-code against the painted 3MF it came from.

    python scripts/verify_gcode.py plate_1.gcode                       # tools, pauses
    python scripts/verify_gcode.py plate_1.gcode --model fig.3mf --tilt-x -34.5
    python scripts/verify_gcode.py owner.gcode --model fig.3mf --detect   # find tilt + scale
    python scripts/verify_gcode.py plate_1.gcode --model fig.3mf --expect-pause 120.8

Why (2026-11-30): every delivery said "NOT sliced", and the escapes that cost
reprints were ones only the slicer shows -- a colour on the wrong head, a
missing pause, a colorgroup file importing blank.  The owner also sends his own
G-code; CLAUDE.md asks us to detect his tilt and scale from it and to report any
missing pause.  This reads the G-code itself, not a screenshot.

Reports:
  * per tool: model extrusion (prime tower, support, skirt and brim excluded),
    its Z range, and the number of tool changes;
  * every pause (M600, PAUSE, M0/M1, M601) with its Z and the mounted tool;
  * with --model: the slot -> tool map (filament k prints on T(k-1) unless
    --tool-map says otherwise), each slot's Z range in the mesh at the tilt vs
    the tool's Z range in the G-code, and a PAINT CHECK: outer-wall extrusion is
    mapped back onto the nearest painted triangle, and points printed by a tool
    that is not the triangle's colour are counted and located;
  * --detect: searches tilt (0 to -60 deg) and scale so the per-tool Z ranges
    match the mesh, the way the hiker G-code was matched by hand (0.86 at -53).
  * --expect-pause Z (repeatable): fails if no pause within 0.6 mm.
Exit code 1 if any check fails.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pause_plan  # noqa: E402  (load_painted, tilt, slot_ranges)

NON_MODEL = ("prime tower", "wipe tower", "support", "skirt", "brim", "purge",
             "flush", "custom")
PAUSE_RE = re.compile(r"^(M600|M601|M0|M1|PAUSE|PAUSE_PRINT)\b", re.I)
NUM = r"[-+]?\d*\.?\d+"
AX = {k: re.compile(rf"\b{k}({NUM})") for k in "XYZE"}


def parse_gcode(path: Path, sample_every: float = 0.8):
    """One pass.  Returns per-tool stats, pauses and outer-wall samples."""
    tool = 0
    x = y = z = 0.0
    rel_e = True
    typ = ""
    stats = defaultdict(lambda: {"zmin": math.inf, "zmax": -math.inf,
                                 "e_mm": 0.0, "segments": 0})
    changes = 0
    pauses = []
    samples = []                       # (x, y, z, tool) on outer walls
    bb = [math.inf, math.inf, -math.inf, -math.inf]   # model extrusion XY bbox
    since = 0.0
    with open(path, "r", errors="replace") as fh:
        for line in fh:
            if not line or line[0] in "\n\r":
                continue
            if line[0] == ";":
                if line.startswith(";TYPE:"):
                    typ = line[6:].strip().lower()
                continue
            s = line.split(";", 1)[0].strip()
            if not s:
                continue
            c = s.split(None, 1)[0].upper()
            if c in ("G0", "G1", "G2", "G3"):
                nx = AX["X"].search(s)
                ny = AX["Y"].search(s)
                nz = AX["Z"].search(s)
                ne = AX["E"].search(s)
                px, py = x, y
                if nx:
                    x = float(nx.group(1))
                if ny:
                    y = float(ny.group(1))
                if nz:
                    z = float(nz.group(1))
                if ne and (nx or ny):
                    e = float(ne.group(1))
                    if (rel_e and e > 0) or (not rel_e):
                        if any(k in typ for k in NON_MODEL):
                            continue
                        st = stats[tool]
                        st["zmin"] = min(st["zmin"], z)
                        st["zmax"] = max(st["zmax"], z)
                        st["e_mm"] += e if rel_e else 0.0
                        st["segments"] += 1
                        bb[0] = min(bb[0], x); bb[1] = min(bb[1], y)
                        bb[2] = max(bb[2], x); bb[3] = max(bb[3], y)
                        # visible surface = outer wall AND overhang wall (Orca tags
                        # overhangs separately; on a tilted figure they are a lot)
                        if typ.startswith(("outer wall", "overhang wall")):
                            seg = math.hypot(x - px, y - py)
                            since += seg
                            if since >= sample_every:
                                since = 0.0
                                samples.append(((x + px) / 2, (y + py) / 2, z, tool))
            elif c == "M83":
                rel_e = True
            elif c == "M82":
                rel_e = False
            elif re.fullmatch(r"T\d+", c):
                t = int(c[1:])
                if t != tool:
                    changes += 1
                tool = t
            elif PAUSE_RE.match(s):
                pauses.append({"cmd": c, "z_mm": round(z, 3), "tool": f"T{tool}"})
    return (dict(stats), changes, pauses,
            np.array(samples, dtype=np.float64).reshape(-1, 4), bb)


def mesh_frame(V, deg, scale):
    return pause_plan.tilt(V, deg, scale)


def detect(V, F, S, tool_ranges, slot_to_tool):
    """Grid search tilt and scale so slot Z ranges match tool Z ranges."""
    best = None
    for deg in np.arange(0.0, -60.5, -0.5):
        Vt = pause_plan.tilt(V, deg, 1.0)
        zf = Vt[F][:, :, 2]
        lo, hi = zf.min(1), zf.max(1)
        h = Vt[:, 2].max()
        gz = max(r[1] for r in tool_ranges.values())
        sc = gz / h if h > 0 else 1.0
        err, n = 0.0, 0
        for k, t in slot_to_tool.items():
            if t not in tool_ranges:
                continue
            sel = S == k
            if not sel.any():
                continue
            mlo, mhi = lo[sel].min() * sc, hi[sel].max() * sc
            glo, ghi = tool_ranges[t]
            err += abs(mlo - glo) + abs(mhi - ghi)
            n += 2
        if n and (best is None or err / n < best[0]):
            best = (err / n, float(deg), float(sc))
    return best


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("gcode", type=Path)
    ap.add_argument("--model", type=Path, help="the painted 3MF that was sliced")
    ap.add_argument("--tilt-x", type=float, default=None)
    ap.add_argument("--scale", type=float, default=None)
    ap.add_argument("--detect", action="store_true", help="find tilt and scale")
    ap.add_argument("--tool-map", default="",
                    help="slot:tool pairs, e.g. '1:0,2:1,3:2,4:3' (default k -> T(k-1))")
    ap.add_argument("--placed", type=Path,
                    help="the slicer-exported 3MF (exact placement for the paint "
                         "check; default: sliced.3mf beside the G-code if present)")
    ap.add_argument("--expect-pause", type=float, action="append", default=[])
    ap.add_argument("--max-mismatch", type=float, default=2.0,
                    help="percent of outer-wall samples allowed on the wrong tool")
    ap.add_argument("-o", "--output", type=Path)
    a = ap.parse_args(argv)

    stats, changes, pauses, samples, bb = parse_gcode(a.gcode)
    ok = True
    rep = {"gcode": str(a.gcode), "tool_changes": changes, "pauses": pauses,
           "tools": {}}
    print(f"{a.gcode.name}: {changes} tool changes, {len(pauses)} pauses")
    tool_ranges = {}
    for t in sorted(stats):
        st = stats[t]
        tool_ranges[t] = (st["zmin"], st["zmax"])
        rep["tools"][f"T{t}"] = {"z": [round(st["zmin"], 2), round(st["zmax"], 2)],
                                 "e_mm": round(st["e_mm"], 1),
                                 "segments": st["segments"]}
        print(f"  T{t}: model extrusion z {st['zmin']:7.2f} - {st['zmax']:7.2f} mm, "
              f"{st['e_mm'] / 1000:7.2f} m filament")
    for p in pauses:
        print(f"  pause {p['cmd']} at z {p['z_mm']:.2f} mm with {p['tool']} mounted")
    for zexp in a.expect_pause:
        hit = [p for p in pauses if abs(p["z_mm"] - zexp) <= 0.6]
        if not hit:
            ok = False
            print(f"  FAIL: expected a pause near z {zexp:.2f} mm, none found")
        else:
            print(f"  ok: pause near z {zexp:.2f} mm")

    if a.model:
        V, F, S, hexes = pause_plan.load_painted(a.model)
        slot_to_tool = {k: k - 1 for k in np.unique(S).tolist()}
        if a.tool_map:
            for pair in a.tool_map.split(","):
                k, t = pair.split(":")
                slot_to_tool[int(k)] = int(t)
        deg, sc = a.tilt_x, a.scale
        if a.detect or deg is None:
            best = detect(V, F, S, tool_ranges, slot_to_tool)
            if best:
                err, ddeg, dsc = best
                print(f"  detected tilt {ddeg:+.1f} deg, scale {dsc:.3f} "
                      f"(mean Z-range error {err:.2f} mm)")
                rep["detected"] = {"tilt_x": ddeg, "scale": round(dsc, 4),
                                   "mean_err_mm": round(err, 3)}
                if deg is None:
                    deg = ddeg
                if sc is None:
                    sc = dsc
        deg = 0.0 if deg is None else deg
        if sc is None:
            h = pause_plan.tilt(V, deg, 1.0)[:, 2].max()
            sc = max(r[1] for r in tool_ranges.values()) / h
        Vt = mesh_frame(V, deg, sc)
        ranges, lo, hi = pause_plan.slot_ranges(Vt, F, S)
        print(f"  mesh at tilt {deg:+.1f} deg, scale {sc:.3f}:")
        rep["slots"] = {}
        for k, r in sorted(ranges.items()):
            t = slot_to_tool.get(k)
            g = tool_ranges.get(t)
            nm = f"slot {k}" + (f" {hexes[k - 1]}" if 0 < k <= len(hexes) else "")
            if g is None:
                ok = False
                print(f"    FAIL {nm}: mapped to T{t}, which prints no model extrusion")
                continue
            d = (g[0] - r["z"][0], g[1] - r["z"][1])
            flag = "ok " if max(abs(d[0]), abs(d[1])) <= 0.6 else "CHECK"
            print(f"    {flag} {nm:<22} mesh z {r['z'][0]:7.2f}-{r['z'][1]:7.2f}   "
                  f"T{t} z {g[0]:7.2f}-{g[1]:7.2f}")
            rep["slots"][k] = {"tool": t, "mesh_z": r["z"],
                               "gcode_z": [round(g[0], 2), round(g[1], 2)]}

        # paint check on outer walls ---------------------------------------
        if len(samples):
            from scipy.spatial import cKDTree
            pts = samples[:, :3].copy()
            pts[:, 2] -= 0.1                       # layer top -> mid-layer
            placed = a.placed
            if placed is None and (a.gcode.parent / "sliced.3mf").exists():
                placed = a.gcode.parent / "sliced.3mf"
            if placed is not None:
                # exact: the slicer's own placed mesh (it may rotate about Z
                # when arranging; 15.3 deg on the family v10 test)
                Vp, Fp, Sp, _ = pause_plan.load_painted(placed)
                cen, Sc = Vp[Fp].mean(1), Sp
                tree = cKDTree(cen)
                d, j = tree.query(pts, k=1)
                how = f"placement from {placed.name}"
            else:
                # owner G-code only: align XY bbox centres, then search the
                # rotation about Z that puts the walls on the surface
                cen, Sc = Vt[F].mean(1), S
                tree = cKDTree(cen)
                gmean = pts[:, :2].mean(0)
                sub = pts[:: max(1, len(pts) // 3000)]

                def fit(ang, iters=8):
                    """Rotate the G-code points about their centroid by `ang`,
                    then ICP the XY shift (translation only)."""
                    c, s = np.cos(np.radians(ang)), np.sin(np.radians(ang))
                    R = np.array([[c, -s], [s, c]])
                    q = sub.copy()
                    q[:, :2] = (sub[:, :2] - gmean) @ R.T
                    t = cen[:, :2].mean(0) - q[:, :2].mean(0)
                    for _ in range(iters):
                        q2 = q.copy()
                        q2[:, :2] += t
                        d, j = tree.query(q2)
                        keep = d < np.percentile(d, 70)
                        t += np.median(cen[j[keep], :2] - q2[keep, :2], axis=0)
                    q2 = q.copy()
                    q2[:, :2] += t
                    return float(np.median(tree.query(q2)[0])), R, t
                coarse = min(np.arange(0, 360, 10.0), key=lambda g: fit(g, 4)[0])
                best = min(np.arange(coarse - 10, coarse + 10.01, 0.5),
                           key=lambda g: fit(g, 6)[0])
                _, R, t = fit(best, 10)
                q = pts.copy()
                q[:, :2] = (pts[:, :2] - gmean) @ R.T + t
                d, j = tree.query(q, k=1)
                how = f"rotation + shift fit ({best:.1f} deg about Z)"
            print(f"  paint check alignment: {how}; median distance {np.median(d):.3f} mm")
            near = d < 1.0
            want = np.array([slot_to_tool.get(int(s), -1) for s in Sc[j]])
            got = samples[:, 3].astype(int)
            bad = near & (want != got)
            pct = 100.0 * bad.sum() / max(near.sum(), 1)
            print(f"  paint check: {near.sum()} outer-wall samples on the surface, "
                  f"{bad.sum()} on the wrong tool ({pct:.2f} %)")
            rep["paint_check"] = {"samples": int(near.sum()), "wrong": int(bad.sum()),
                                  "wrong_pct": round(pct, 3)}
            if bad.any():
                zb = np.round(pts[bad, 2] / 2) * 2
                vals, cnt = np.unique(zb, return_counts=True)
                top = sorted(zip(cnt, vals), reverse=True)[:6]
                print("    worst heights: " + ", ".join(f"z~{v:.0f} mm ({c})" for c, v in top))
                rep["paint_check"]["worst_z"] = [[float(v), int(c)] for c, v in top]
            if pct > a.max_mismatch:
                ok = False
                print(f"  FAIL: more than {a.max_mismatch} % of the outer wall is on the "
                      f"wrong tool")
    rep["ok"] = ok
    if a.output:
        a.output.write_text(json.dumps(rep, indent=2, default=float), encoding="utf-8")
    print("RESULT: " + ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
