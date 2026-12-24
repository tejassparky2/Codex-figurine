#!/usr/bin/env python3
"""Plan heads and pause heights for a painted figurine AT THE PRINT TILT.

    python scripts/pause_plan.py model.3mf                      # owner default tilt -34.5
    python scripts/pause_plan.py model.3mf --tilt-x -53 --scale 0.86 --heads 4
    python scripts/pause_plan.py model.3mf --tilt-x 0 --pin 3    # upright, keep slot 3 loaded

Why (owner rule, CLAUDE.md 2026-11-22/27): every figurine prints tilted back
about X, face up, and every pause/head-swap plan must be computed at the TILTED
Z.  Leaning back raises the front and lowers the back, so upright pause heights
are wrong.  Before this script the plan was redone by hand on every job (hiker,
garland, army couple) and twice it only failed after slicing.

What it does, on the exported file (paint decoded per triangle):
  1. Rotates the mesh about X by --tilt-x (same convention as slice_cli.py),
     scales by --scale, drops it onto z = 0.
  2. Per colour slot: the z range of every triangle (vertex extent, not the
     centroid), the core range holding 99.8 % of its area, and the triangles
     that stretch the range beyond the core ("specks").  A speck forces a tool
     change on every layer it touches, so it is reported with its position.
  3. Counts colours present at every --band (default 0.2 mm) with a --margin
     (default 0.3 mm) around each triangle.  More colours than --heads at any
     height = no pause plan exists; the colliding colours, their areas and the
     band are listed with the owner's three options (merge, smaller tilt,
     upright with face supports blocked).
  4. Otherwise assigns colours to heads (interval scheduling; --pin keeps a slot
     on its own head for the whole print, e.g. white for supports and the prime
     tower) and puts each pause in the middle of its gap.  Gaps under --min-gap
     (default 1.0 mm) are flagged: Gemini's method guarantees >= 1 mm.

Writes a JSON plan (-o) and prints a readable one.  It plans; it does not edit.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mesh3mf  # noqa: E402
import paintcodes  # noqa: E402


def _transform(item_transform: str) -> np.ndarray:
    m = np.array([float(x) for x in item_transform.split()]).reshape(4, 3)
    return m


def load_painted(path: Path):
    """All meshes of a 3MF in build space: (V, F, slot per face)."""
    tm = mesh3mf.read_3mf(path)
    Vs, Fs, Ss = [], [], []
    off = 0
    xf = {b["objectid"]: _transform(b["transform"]) for b in tm.build_items}
    for m in tm.meshes:
        v = np.asarray(m.vertices, dtype=np.float64)
        # projects keep meshes in 3D/Objects and place them through a component
        # in the build object, so a single build transform applies to the mesh
        c = getattr(m, "component_transform", None)   # where the part sits inside the object (Orca centres it when a strength box is added)
        if c is not None:
            c = _transform(c)
            v = v @ c[:3] + c[3]
        t = xf.get(m.object_id if getattr(m, "parent_id", None) is None else m.parent_id)
        if t is None and len(tm.build_items) == 1:
            t = _transform(tm.build_items[0]["transform"])
        if t is not None:
            v = v @ t[:3] + t[3]
        Vs.append(v)
        Fs.append(np.asarray(m.triangles, dtype=np.int64) + off)
        off += len(v)
        if m.paint_codes is not None:
            s, _ = paintcodes.face_slots(m.paint_codes)
        elif m.face_color_index is not None:
            s = np.asarray(m.face_color_index, dtype=np.int32) + 1
        else:
            s = np.ones(len(m.triangles), dtype=np.int32)
        Ss.append(s)
    hexes = list(tm.filament_colour) or list(tm.colorgroup)
    return np.vstack(Vs), np.vstack(Fs), np.concatenate(Ss), hexes


def tilt(V: np.ndarray, deg: float, scale: float = 1.0) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    out = V.copy() * scale
    y, z = out[:, 1].copy(), out[:, 2].copy()
    out[:, 1] = y * c - z * s
    out[:, 2] = y * s + z * c
    out[:, 2] -= out[:, 2].min()
    return out


def face_area(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]],
                                         V[F[:, 2]] - V[F[:, 0]]), axis=1)


def slot_ranges(V, F, S, core_frac=0.998):
    zf = V[F][:, :, 2]
    lo, hi = zf.min(1), zf.max(1)
    area = face_area(V, F)
    cen = V[F].mean(1)
    out = {}
    for k in np.unique(S):
        idx = np.flatnonzero(S == k)
        a = area[idx]
        order = np.argsort(cen[idx, 2])
        cum = np.cumsum(a[order]) / a.sum()
        tail = (1 - core_frac) / 2
        core_lo = float(lo[idx][order][np.searchsorted(cum, tail)])
        core_hi = float(hi[idx][order][min(np.searchsorted(cum, 1 - tail),
                                             len(order) - 1)])
        full_lo, full_hi = float(lo[idx].min()), float(hi[idx].max())
        specks = []
        for side, sel in (("below", lo[idx] < core_lo - 0.5),
                          ("above", hi[idx] > core_hi + 0.5)):
            if sel.any():
                j = idx[sel]
                specks.append({
                    "side": side, "faces": int(sel.sum()),
                    "area_mm2": round(float(area[j].sum()), 3),
                    "z_mm": [round(float(lo[j].min()), 2), round(float(hi[j].max()), 2)],
                    "at_xyz": [round(float(x), 1) for x in cen[j].mean(0)],
                })
        # empty height bands inside the slot's range: a head carrying this slot
        # can swap filament there (bindi above the clothes, gold->black ...)
        ivs = np.stack([lo[idx], hi[idx]], 1)
        ivs = ivs[np.argsort(ivs[:, 0])]
        # reach before face i = running max of the tops of faces 0..i-1 (vectorised 2026-12-05: the Python loop
        # took 10.9 s of a 42 s couple export; same gaps, same order)
        reach = np.maximum.accumulate(ivs[:, 1])[:-1]
        g = np.flatnonzero(ivs[1:, 0] > reach)
        gaps = [[round(float(reach[i]), 2), round(float(ivs[i + 1, 0]), 2)] for i in g]
        gaps = [g for g in gaps if g[1] - g[0] >= 1.0]
        out[int(k)] = {"area_mm2": round(float(a.sum()), 1), "faces": int(len(idx)),
                       "z": [round(full_lo, 2), round(full_hi, 2)],
                       "core_z": [round(core_lo, 2), round(core_hi, 2)],
                       "specks": specks, "gaps": gaps}
    return out, lo, hi


def band_counts(lo, hi, S, band, margin, zmax):
    nb = int(math.ceil(zmax / band)) + 1
    slots = np.unique(S)
    present = np.zeros((nb, len(slots)), dtype=bool)
    for j, k in enumerate(slots):
        sel = S == k
        a = np.clip(((lo[sel] - margin) / band).astype(int), 0, nb - 1)
        b = np.clip(((hi[sel] + margin) / band).astype(int), 0, nb - 1)
        diff = np.zeros(nb + 1, dtype=np.int64)
        np.add.at(diff, a, 1)
        np.add.at(diff, b + 1, -1)
        present[:, j] = np.cumsum(diff)[:nb] > 0
    return slots, present


def assign_heads(ranges, heads, margin, pin=()):
    """Interval scheduling: colours sharing a head never overlap (with margin)."""
    iv = sorted(((r["z"][0] - margin, r["z"][1] + margin, k)
                 for k, r in ranges.items() if k not in pin))
    plan = [[k] for k in pin]
    ends = [math.inf] * len(pin)
    for _ in range(heads - len(pin)):
        plan.append([])
        ends.append(-math.inf)
    for lo, hi, k in iv:
        free = [h for h in range(len(pin), heads) if ends[h] <= lo]
        if not free:
            return None
        # an empty head costs no pause; reuse a head (= a pause) only when none
        # is empty, then pick the one that freed up last (best fit)
        empty = [h for h in free if not plan[h]]
        h = empty[0] if empty else max(free, key=lambda h: ends[h])
        plan[h].append(k)
        ends[h] = hi
    return plan


def segments_of(ranges, min_gap):
    """Split each colour's height range at its empty gaps (>= min_gap): one colour can then
    share a head with others between its own segments (white trousers -> gold -> white eyes)."""
    segs = []
    for k, r in ranges.items():
        lo, hi = r["z"]
        cuts = [g for g in r.get("gaps", []) if g[1] - g[0] >= min_gap]
        start = lo
        for g0, g1 in cuts:
            segs.append((start, g0, k))
            start = g1
        segs.append((start, hi, k))
    return sorted(segs)


def assign_heads_segments(ranges, heads, margin, min_gap=1.0, pin=()):
    """Interval scheduling over colour SEGMENTS.  A head keeps a colour across its gaps when it
    can (no pause), takes an empty head next, else the head that freed up last.  Returns, per
    head, the list of (lo, hi, slot) segments it prints in order, or None if no plan exists."""
    plan = [[] for _ in range(heads)]
    ends = [-math.inf] * heads
    pinned = {}
    for i, k in enumerate(pin):
        pinned[k] = i
        ends[i] = math.inf
        for s in segments_of({k: ranges[k]}, min_gap):
            plan[i].append(s)
    for lo, hi, k in segments_of({k: r for k, r in ranges.items() if k not in pin}, min_gap):
        lo_m, hi_m = lo - margin, hi + margin
        free = [h for h in range(len(pin), heads) if ends[h] <= lo_m]
        if not free:
            return None
        same = [h for h in free if plan[h] and plan[h][-1][2] == k]
        empty = [h for h in free if not plan[h]]
        h = same[0] if same else (empty[0] if empty else max(free, key=lambda h: ends[h]))
        plan[h].append((lo, hi, k))
        ends[h] = hi_m
    return plan


def count_pauses(plan):
    """Filament swaps in a head plan: a head changing colour between two of its segments."""
    return sum(1 for segs in plan for a, b in zip(segs[:-1], segs[1:]) if a[2] != b[2])


def count_stops(plan, margin=0.3):
    """Printer STOPS, not swaps: swaps whose height windows overlap are done at one stop (grandma 2026-12-03: three
    swaps, two stops).  Minimum number of heights hitting every swap window (interval stabbing, greedy by window end).
    Returns (n, [(lo, hi, [swap index, ...]), ...]) with each stop's common window."""
    wins = sorted((a[1] + margin, b[0] - margin, i) for i, (a, b) in
                  enumerate((a, b) for segs in plan for a, b in zip(segs[:-1], segs[1:]) if a[2] != b[2]))
    stops = []
    for lo, hi, i in sorted(wins, key=lambda w: w[1]):
        if stops and lo <= stops[-1][1]:
            s = stops[-1]
            stops[-1] = (max(s[0], lo), s[1], s[2] + [i])
        else:
            stops.append((lo, hi, [i]))
    return len(stops), stops


def assign_heads_min_pauses(ranges, heads, margin, min_gap=1.0, pin=(), node_cap=200_000):
    """Same plan shape as assign_heads_segments, but searched (branch and bound) for the FEWEST pauses;
    ties go to the plan whose narrowest pause gap is widest.  The owner tilts only when the tilted print
    needs 0-1 pause (2026-12-03), so the count must not be inflated by the greedy order: on the family 70th
    boy at -45 deg the greedy plan had 2 pauses where 1 is enough.  Returns None if no plan exists; after
    node_cap nodes it returns the best plan found so far (never worse than the greedy one)."""
    greedy = assign_heads_segments(ranges, heads, margin, min_gap, pin)
    if greedy is None:
        return None
    segs_all = segments_of({k: r for k, r in ranges.items() if k not in pin}, min_gap)
    plan = [[] for _ in range(heads)]
    ends = [-math.inf] * heads
    for i, k in enumerate(pin):
        ends[i] = math.inf
        plan[i].extend(segments_of({k: ranges[k]}, min_gap))

    def narrowest(p):
        g = [b[0] - a[1] for segs in p for a, b in zip(segs[:-1], segs[1:]) if a[2] != b[2]]
        return min(g) if g else math.inf

    best = {"plan": greedy, "key": (count_pauses(greedy), -narrowest(greedy))}
    nodes = [0]

    def rec(i, pauses, gmin):
        nodes[0] += 1
        if nodes[0] > node_cap:
            return
        if (pauses, -gmin) >= best["key"]:
            return
        if i == len(segs_all):
            best["plan"] = [list(s) for s in plan]
            best["key"] = (pauses, -gmin)
            return
        lo, hi, k = segs_all[i]
        cand, seen_empty = [], False
        for h in range(len(pin), heads):
            if ends[h] > lo - margin:
                continue
            if not plan[h]:
                if seen_empty:          # empty heads are interchangeable
                    continue
                seen_empty = True
                cand.append((1, h, 0, gmin))
            elif plan[h][-1][2] == k:
                cand.append((0, h, 0, gmin))
            else:
                cand.append((2, h, 1, min(gmin, lo - plan[h][-1][1])))
        for _, h, add, g in sorted(cand, key=lambda c: (c[0], -c[3])):
            old = ends[h]
            plan[h].append((lo, hi, k))
            ends[h] = hi + margin
            rec(i + 1, pauses + add, g)
            plan[h].pop()
            ends[h] = old

    rec(0, 0, math.inf)
    return best["plan"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", type=Path)
    ap.add_argument("--tilt-x", type=float, default=-34.5,
                    help="degrees about X (owner default -34.5; 0 = upright)")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--heads", type=int, default=4)
    ap.add_argument("--band", type=float, default=0.2, help="layer band, mm")
    ap.add_argument("--margin", type=float, default=0.3, help="mm around each triangle")
    ap.add_argument("--min-gap", type=float, default=1.0)
    ap.add_argument("--pin", type=int, nargs="*", default=[],
                    help="slots kept on their own head all print (e.g. white)")
    ap.add_argument("-o", "--output", type=Path)
    a = ap.parse_args(argv)

    V, F, S, hexes = load_painted(a.model)
    Vt = tilt(V, a.tilt_x, a.scale)
    ranges, lo, hi = slot_ranges(Vt, F, S)
    zmax = float(Vt[:, 2].max())
    slots, present = band_counts(lo, hi, S, a.band, a.margin, zmax)
    count = present.sum(1)

    def name(k):
        return f"slot {k}" + (f" {hexes[k - 1]}" if 0 < k <= len(hexes) else "")

    print(f"{a.model.name}: tilt {a.tilt_x:+.1f} deg, scale {a.scale}, "
          f"height {zmax:.2f} mm, {len(slots)} colours, {a.heads} heads")
    for k, r in sorted(ranges.items()):
        print(f"  {name(k):<22} z {r['z'][0]:7.2f} - {r['z'][1]:7.2f}  "
              f"(core {r['core_z'][0]:.2f} - {r['core_z'][1]:.2f})  "
              f"{r['area_mm2']:9.1f} mm2")
        for sp in r["specks"]:
            print(f"      speck {sp['side']}: {sp['faces']} faces, {sp['area_mm2']} mm2, "
                  f"z {sp['z_mm']}, at {sp['at_xyz']}")
        for g in r["gaps"]:
            print(f"      absent {g[0]:.2f} - {g[1]:.2f} mm (gap {g[1] - g[0]:.1f}): its head "
                  f"can swap filament at z {(g[0] + g[1]) / 2:.2f} if the part above "
                  f"is a different colour")

    result = {"model": str(a.model), "tilt_x": a.tilt_x, "scale": a.scale,
              "height_mm": round(zmax, 2), "heads": a.heads, "band_mm": a.band,
              "margin_mm": a.margin, "slots": ranges,
              "palette": hexes, "max_colours_at_one_height": int(count.max())}

    over = np.flatnonzero(count > a.heads)
    if over.size:
        # contiguous runs of over-full bands
        runs, start = [], over[0]
        for i, j in zip(over[:-1], over[1:]):
            if j != i + 1:
                runs.append((start, i))
                start = j
        runs.append((start, over[-1]))
        coll = []
        for s0, s1 in runs:
            ks = [int(slots[j]) for j in range(len(slots)) if present[s0:s1 + 1, j].any()]
            coll.append({"z_mm": [round(s0 * a.band, 2), round((s1 + 1) * a.band, 2)],
                         "colours": ks})
        result["feasible"] = False
        result["collisions"] = coll
        print(f"\n  NO PAUSE PLAN at {a.tilt_x:+.1f} deg: up to {int(count.max())} colours "
              f"at one height with {a.heads} heads.")
        for c in coll[:8]:
            ks = sorted(c["colours"], key=lambda k: ranges[k]["area_mm2"])
            print(f"    z {c['z_mm'][0]:.1f}-{c['z_mm'][1]:.1f} mm: "
                  + ", ".join(f"{name(k)} ({ranges[k]['area_mm2']:.0f} mm2)" for k in ks))
        print("  Options for the owner: (a) merge the smallest colliding colour into one "
              "loaded at that height; (b) a smaller tilt; (c) upright with face "
              "supports blocked.  Re-run with --tilt-x to compare.")
    else:
        plan = assign_heads_min_pauses(ranges, a.heads, a.margin, a.min_gap, tuple(a.pin))
        if plan is None:
            result["feasible"] = False
            print("  no assignment found with these pins")
        else:
            result["feasible"] = True
            heads, pauses = [], []
            for h, segs in enumerate(plan):
                heads.append({"tool": f"T{h}", "slots": [k for _, _, k in segs],
                              "segments": [[round(lo, 2), round(hi, 2), k] for lo, hi, k in segs]})
                for (lo1, hi1, k1), (lo2, hi2, k2) in zip(segs[:-1], segs[1:]):
                    if k1 == k2:
                        continue                         # same filament across its own gap: no pause
                    gap = lo2 - hi1
                    z = round((hi1 + lo2) / 2, 2)
                    warn = []
                    if gap < a.min_gap:
                        warn.append(f"gap {gap:.2f} mm < {a.min_gap} mm")
                    pauses.append({"tool": f"T{h}", "from_slot": k1, "to_slot": k2,
                                   "pause_z_mm": z, "gap_mm": round(gap, 2), "warnings": warn})
            result["heads_plan"] = heads
            result["pauses"] = pauses
            print("\n  Head plan:")
            for hd in heads:
                print(f"    {hd['tool']}: " + " -> ".join(f"{name(k)} [{lo:.1f}-{hi:.1f}]" for lo, hi, k in hd["segments"]))
            if pauses:
                print("  Pauses (swap the filament on that head, at this tilt):")
                for p in sorted(pauses, key=lambda p: p["pause_z_mm"]):
                    w = ("   WARNING: " + "; ".join(p["warnings"])) if p["warnings"] else ""
                    print(f"    z {p['pause_z_mm']:.2f} mm: {p['tool']} "
                          f"{name(p['from_slot'])} -> {name(p['to_slot'])} "
                          f"(gap {p['gap_mm']:.2f} mm){w}")
            else:
                print("  No pauses needed.")
    if a.output:
        a.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return 0 if result["feasible"] else 2


if __name__ == "__main__":
    sys.exit(main())
