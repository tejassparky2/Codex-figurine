#!/usr/bin/env python3
"""Will it survive support removal and shipping?  Thin-part and support-contact check on a painted 3MF.

REPLACED by scripts/fragile_gate.py (2026-12-03).  This check said "OK to print" for family #00025 v11, whose
glasses then broke at support removal: it compares wall THICKNESS only, and guesses the support contacts from
downward faces.  It cannot see that a rim stands free of the face or that a support sits inside a lens ring.
Use fragile_gate.py (what holds each thin feature, free span, true cross-section, real G-code support contacts) and
fragile_fix.py.  This file is kept for its thickness map (`thickness()`, the 4-side render), which is still a useful
picture; do not use its verdict.

    python scripts/strength_check.py fig.3mf -o out_dir [--tilt-x -34.5] [--nozzle 0.4]

Why (2026-12-01, owner: "check whether all parts are strong enough to survive support removal and
shipping"): fingers, glasses frames, ear rims, hair locks and raised hands snap when tree supports are
twisted off or in transit.  Nothing measured this before delivery.

Thickness, per face: march inward along the face normal and track the distance from the probe to the
nearest surface sample; inside a wall of thickness T that distance peaks at T/2 (largest inscribed ball
touching this point).  Works for rods AND plates (pymeshlab's GPU SDF overestimated thin plates 3-6x,
measured 2026-12-01).  Capped at --max-t.
Classes (0.4 mm nozzle; Orca default 2 walls = 0.9 mm, 3 walls = 1.3 mm):
  < 0.6 mm  may not print at all / prints as a blob
  < 1.0 mm  very fragile (about 2 lines)  -> snaps on support removal or in a drop
  < 1.5 mm  fragile if it sticks out
Reports thin connected parts with size, location and colour, which of them carry SUPPORT contacts at the
print tilt (downward faces beyond the overhang angle), and renders a thickness map + close-ups.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshops  # noqa: E402
import pause_plan  # noqa: E402


def thickness(V, F, max_t=2.0, step=0.05, log=print):
    """Per-face wall thickness, capped at max_t.  Faces whose probe distance is still rising like t
    once t passes max_t/2 have no opposite wall within max_t: they stop early (most of the surface)."""
    nrm, area = meshops.face_normals_areas(V, F)
    cen = V[F].mean(1)
    tree = cKDTree(np.vstack([cen, V]))
    n = len(F)
    best = np.full(n, max_t)
    peak = np.zeros(n)
    live = np.arange(n)
    t = step
    while len(live) and t <= max_t / 2 + step:
        dist, _ = tree.query(cen[live] - nrm[live] * t, workers=-1)
        pk = np.maximum(peak[live], dist)
        peak[live] = pk
        falling = (dist < pk - 0.5 * step) & (pk > step)
        best[live[falling]] = 2 * pk[falling]
        keep = ~falling
        if t >= 0.85:                      # still rising past 0.85: wall > 1.7 mm, stop (reported as max_t)
            keep &= ~(dist > 0.92 * t)
        live = live[keep]
        log(f"    t {t:.2f} mm: {len(live):,} faces still marching", flush=True)
        t += step
    best[live] = np.minimum(np.maximum(2 * peak[live], best[live]), max_t)
    return np.minimum(best, max_t)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", type=Path)
    ap.add_argument("-o", "--outdir", type=Path, required=True)
    ap.add_argument("--tilt-x", type=float, default=-34.5)
    ap.add_argument("--overhang", type=float, default=30.0,
                    help="Orca support threshold angle (deg from horizontal)")
    ap.add_argument("--max-t", type=float, default=2.0)
    ap.add_argument("--no-render", action="store_true")
    a = ap.parse_args(argv)
    a.outdir.mkdir(parents=True, exist_ok=True)

    V, F, S, hexes = pause_plan.load_painted(a.model)
    nrm, area = meshops.face_normals_areas(V, F)
    print(f"{a.model.name}: {len(F):,} faces, {np.round(np.ptp(V, 0), 2).tolist()} mm")
    T = thickness(V, F, a.max_t)
    np.save(a.outdir / "thickness.npy", T.astype(np.float32))

    # support contacts at the print tilt: faces pointing down more than the overhang angle allows
    Vt = pause_plan.tilt(V, a.tilt_x)
    nt, _ = meshops.face_normals_areas(Vt, F)
    zf = Vt[F][:, :, 2].min(1)
    down = (nt[:, 2] < -np.cos(np.radians(90 - a.overhang))) & (zf > 0.3)

    fa, fb, _ = meshops.face_adjacency(F, len(V))
    cen = V[F].mean(1)
    res = {"model": str(a.model), "tilt_x": a.tilt_x, "faces": int(len(F)),
           "area_mm2": round(float(area.sum()), 1), "classes": {}, "parts": []}
    for lim in (0.6, 1.0, 1.5):
        m = T < lim
        res["classes"][f"<{lim}mm"] = {"area_mm2": round(float(area[m].sum()), 1),
                                        "pct": round(100 * float(area[m].sum() / area.sum()), 2)}
    print("thickness classes:", res["classes"])

    thin = T < 1.0
    both = thin[fa] & thin[fb]
    n, lab = connected_components(coo_matrix((np.ones(both.sum()), (fa[both], fb[both])),
                                             shape=(len(F),) * 2), directed=False)
    comp_area = np.bincount(lab, weights=area * thin, minlength=n)
    order = np.argsort(-comp_area)
    for k in order[:40]:
        if comp_area[k] < 0.5:
            break
        fs = np.flatnonzero((lab == k) & thin)
        p = cen[fs]
        ext = np.ptp(p, 0)
        slots = np.bincount(S[fs], weights=area[fs])
        res["parts"].append({
            "area_mm2": round(float(area[fs].sum()), 2),
            "min_t_mm": round(float(T[fs].min()), 2),
            "median_t_mm": round(float(np.median(T[fs])), 2),
            "length_mm": round(float(ext.max()), 1),
            "at_xyz": [round(float(x), 1) for x in np.average(p, axis=0, weights=area[fs])],
            "slot": int(slots.argmax()),
            "colour": hexes[slots.argmax() - 1] if 0 < slots.argmax() <= len(hexes) else "",
            "support_contact_mm2": round(float(area[fs][down[fs]].sum()), 2),
        })
    print(f"{len(res['parts'])} thin (<1.0 mm) parts over 0.5 mm2; largest:")
    for p in res["parts"][:20]:
        print(f"  {p['area_mm2']:7.2f} mm2  len {p['length_mm']:5.1f}  min {p['min_t_mm']:.2f} med "
              f"{p['median_t_mm']:.2f} mm  {p['colour']:<8} at {p['at_xyz']}  support {p['support_contact_mm2']} mm2")
    (a.outdir / "strength.json").write_text(json.dumps(res, indent=2))

    if not a.no_render:
        import glb_check as g
        col = np.full((len(V), 3), 200.0)
        tv = np.full(len(V), a.max_t)
        for k in range(3):
            np.minimum.at(tv, F[:, k], T)
        col[tv < 1.5] = [255, 200, 0]
        col[tv < 1.0] = [255, 110, 0]
        col[tv < 0.6] = [220, 0, 0]
        ims = g.render(V, F, col, [0, 90, 180, 270], size=900)
        g.strip(ims, ["front  (red <0.6, orange <1.0, yellow <1.5 mm)", "right", "back", "left"],
                a.outdir / "thickness-4-sides.png")
        for i, p in enumerate(res["parts"][:6]):
            c = np.array(p["at_xyz"])
            box = (c - [9, 9, 9], c + [9, 9, 9])
            ims = g.render(V, F, col, [0, 90, 180, 270], size=500, box=box)
            g.strip(ims, [f"part {i+1}: {p['area_mm2']} mm2, min {p['min_t_mm']} mm"] + ["", "", ""],
                    a.outdir / f"thin-part-{i+1}.png")
        print(f"renders in {a.outdir}")


if __name__ == "__main__":
    main()
