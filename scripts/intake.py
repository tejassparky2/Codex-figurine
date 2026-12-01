#!/usr/bin/env python3
"""Intake + measure for any Tripo GLB (Workflow V2 stage S3).  Free, local, no keys.

    python scripts/intake.py model.glb out_dir --height 150 [--job projects/<job>/JOB.yaml]
        [--cache] [--overrides overrides.json] [--no-sheet]

Writes into out_dir:
  mesh.npz            v, f, rgb: welded, Z up, front -Y, mm, standing on z = 0 (the input of every later stage)
  measure.json        everything measured (see pipeline/intake.py): topology, soles, texture, people, head frames,
                      eye openings and mouth traced on the grey sculpt
  sides-texture.png   front / figure's-left / back / figure's-right, one locked scale
  front-clay.png      the grey sculpt (fingers, dots, crumpled bands)
  measure_<id>.png    per head, in the FACE frame at 40 px/mm: texture | grey sculpt | sculpt + traced openings
                      (red), mouth line (blue), corners (yellow), iris seed (green); 1 mm ticks on the top edge
  geom_<sha1>.npz     with --cache: adjacency, edge length, dihedral, concave flag (about 27 bytes per face)
With --job the measured block is also written to JOB.lock.yaml beside JOB.yaml (never typed by hand), and
`fig.py validate` / `plan` then derive the eye sizes from it.

overrides.json (only what a detector got wrong; every entry is a hand-typed number, so keep it short):
  {"turn_deg": 180,                                   the front is on another side
   "ids": ["grandpa", "mom"],                         names for the heads, left to right
   "heads": [{"box": [x0, x1, z0, z1]}],              a head the face detector missed
   "eyes": {"mom": [[x, y, z], [x, y, z]]}}           eye centres, viewer's left first (pick them with circles.py)
Exit code 1 when a head could not be measured or the mesh is not printable as it is; read the lines marked CHECK.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import intake as IN  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src"); ap.add_argument("out_dir")
    ap.add_argument("--height", type=float, default=None, help="mm; default: JOB.yaml height_mm, else 150")
    ap.add_argument("--job"); ap.add_argument("--cache", action="store_true")
    ap.add_argument("--overrides"); ap.add_argument("--no-sheet", action="store_true")
    ap.add_argument("--no-mesh", action="store_true", help="measure only; do not write mesh.npz (about 20 bytes per face)")
    a = ap.parse_args(argv)
    job = None
    if a.job:
        from pipeline import job as JB
        job = JB.load(a.job)
    height = a.height or (job or {}).get("height_mm") or 150.0
    ov = json.loads(Path(a.overrides).read_text(encoding="utf-8")) if a.overrides else {}
    if job and "ids" not in ov and job.get("people"):
        ov["ids"] = [p.get("id") for p in job["people"]]
    rep = IN.run(a.src, a.out_dir, height, a.cache, ov, not a.no_sheet, save_mesh=not a.no_mesh)
    bad = 0
    t = rep
    print(f"{Path(a.src).name}: {t['faces']:,} faces, {t['size_mm'][0]} x {t['size_mm'][1]} x {t['size_mm'][2]} mm, "
          f"open edges {t['open_edges']}, non-manifold {t['nonmanifold_edges']}, bodies {t['bodies']}"
          + ("" if t["printable_as_is"] else "   CHECK: repair needed before printing")
          + ("" if t["bodies"] == 1 else f"   CHECK: {t['bodies']} bodies {t['body_faces']}"))
    bad += not t["printable_as_is"]
    s = t.get("soles") or {}
    if s:
        print(f"soles: {s['contact_mm2']} of {s['footprint_mm2']} mm2 on the floor ({s['contact_share'] * 100:.0f} %)"
              + ("" if s["flat_enough"] else f"   CHECK: plane-cut {s['cut_mm_for_80pct']} mm to reach 80 % (RULES 5.7)"))
    x = t["texture"]
    print(f"texture: {x['dark_share'] * 100:.0f} % shadow-dark, {x['bright_share'] * 100:.0f} % blown out"
          + ("   CHECK: no texture" if x["untextured"] else ""))
    if t["turned_deg"]:
        print(f"front: the model was turned {t['turned_deg']} deg (faces were on that side)")
    if not rep["people"]:
        print("heads: none detected   CHECK: give overrides.heads (statues and idols need no face frame)")
    want = len((job or {}).get("people") or [])
    if want and want != len(rep["people"]):
        print(f"heads: {len(rep['people'])} detected, JOB.yaml lists {want}   CHECK")
        bad += 1
    for p in rep["people"]:
        h = rep["heads"].get(p["id"], {})
        if "eye_l" not in h:
            print(f"{p['id']}: CHECK {h.get('status')}")
            bad += 1
            continue
        el, er, mo = h["eye_l"], h["eye_r"], h["mouth"]
        print(f"{p['id']}: yaw {h['yaw_deg']} roll {h['roll_deg']} deg, eyes {h['interocular_mm']} mm apart; "
              f"openings L {el.get('width_mm')} x {el.get('opening_mm')}  R {er.get('width_mm')} x {er.get('opening_mm')} mm; "
              f"mouth {mo.get('width_mm')} mm, " + (f"teeth opening {mo.get('opening_width_mm')} x {mo.get('opening_height_mm')} mm"
                                                   if mo.get('teeth_seen') else "closed (no teeth seen)")
              + ("" if h["status"] == "ok" else f"   CHECK {h['status']}"))
        bad += h["status"] != "ok"
    if job:
        import yaml
        lock = Path(a.job).with_name("JOB.lock.yaml")
        keep = {k: rep[k] for k in ("source", "sha1", "height_mm", "faces", "size_mm", "open_edges",
                                    "nonmanifold_edges", "bodies", "soles", "people", "heads", "measured")}
        lock.write_text("# written by scripts/intake.py; never typed by hand\n" + yaml.safe_dump(json.loads(json.dumps(keep, default=float)), sort_keys=False),
                        encoding="utf-8")
        print("wrote", lock)
    print(f"wrote {Path(a.out_dir) / 'measure.json'}; look at measure_<id>.png before designing any face")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
