#!/usr/bin/env python3
"""Contact boundaries and small objects as DESIGNED shapes: apply contacts.json to a working model.

    python scripts/contacts.py apply contacts.json in.npz out.npz --palette palette.json [--only ID ...]
        [--names skin,black,white,...] [--report rep.json] [--dry-run]
        --names: colour names in the label order of the job's bare hex list (palette.json), so contacts.json needs
                 no palette block; also accepts a=#hex pairs, circles.json / objects.json, or JOB.yaml
    python scripts/contacts.py methods          # what each method is for, and where it failed

    python scripts/contacts.py apply ... --stage pre     # grow / proud / cut, BEFORE the crease cut
    python scripts/contacts.py apply ... --stage post    # primitive / refit, AFTER the crease cut
    python scripts/contacts.py specks in.npz out.npz     # then only this: merge undesigned specks (< 1.5 mm2)

in.npz / out.npz: v, f, l[, parent, designed].  Primitives cut triangles along their outline, so out.npz can have more faces;
`parent` maps every face back to the input's parent (or the input face).  A designed stroke on a smooth surface is erased by a
crease cut that runs after it (family 70th round 12), hence the two stages.

Each contact names its method; there is no default (pipeline/contact.py has the measured record):
  primitive  designed shape (ellipse, rect, frame, crescent, stroke), optionally fitted to the rough piece, applied
             to the whole front shell and cut exactly along its outline       buckle, teeth, brow curve, hairline join
  grow       crease-limited geodesic growth of a feature over its own relief   brows
  proud      faces standing in front of the fitted base surface near a seed    thumb or fist on a garment
  cut        crease-weighted min-cut between the two object cores              ONLY one clear crease (hand in pocket);
             it reverts itself when it makes the edge more ragged
Afterwards check the result:  scripts/object_score.py check ...  and  scripts/circles.py check ...
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import contact as CT  # noqa: E402
from pipeline import model as MD  # noqa: E402


def cmd_apply(a):
    d = CT.load(a.contacts)
    model = MD.load(a.src, a.palette)
    if str(a.src).lower().endswith(".npz"):
        z = np.load(a.src)
        model.designed = z["designed"] if "designed" in z.files else None
    try:
        V, F, L, parent, reps = CT.apply(model, d, set(a.only) if a.only else None, MD.read_names(a.names, a.palette), a.stage)
    except ValueError as e:
        raise SystemExit(f"contacts: {e}")
    for r in reps:
        if "skipped" in r:
            print(f"SKIP  {r['id']}: {r['skipped']}")
        elif "reverted" in r:
            print(f"REVERTED  {r['id']}: {r['reverted']}")
        elif r["method"] == "refit":
            print(f"ok    {r['id']}: refit {r['kind']} {r['piece_mm2']} mm2 rough -> {r['designed_mm2']} mm2 designed"
                  + (f" (grown {r['grown_mm2']} mm2 first)" if "grown_mm2" in r else ""))
        elif r["method"] == "primitive":
            fit = f", fitted {r['fitted']}" if "fitted" in r else ""
            print(f"ok    {r['id']}: {r['shape']} painted {r['painted_mm2']} mm2, faces {r['faces_before']} -> "
                  f"{r['faces_after']}{fit}")
        else:
            extra = ""
            if "after" in r:
                extra = f"; wiggle {r['before']['wiggle']} -> {r['after']['wiggle']} rad/mm"
            if r.get("snapped_mm") and max(r["snapped_mm"]) > 0.3:
                extra += f"; `at` snapped {max(r['snapped_mm'])} mm to the feature"
            if "warning" in r:
                extra += f"; WARNING {r['warning']}"
            print(f"ok    {r['id']}: {r['method']} changed {r['changed_faces']} faces, {r['changed_mm2']} mm2{extra}")
    if a.report:
        Path(a.report).write_text(json.dumps(reps, indent=1, default=float), encoding="utf-8")
    if a.dry_run:
        print("dry run: nothing written")
        return 0
    np.savez(a.dst, v=V.astype(np.float32), f=F.astype(np.int32), l=L.astype(np.uint8), parent=parent,
             designed=CT.apply.last_designed)
    print(f"wrote {a.dst} ({len(F):,} faces, {int(CT.apply.last_designed.sum()):,} designed)")
    return 0


def cmd_specks(a):
    z = np.load(a.src)
    V, F, L = z["v"], z["f"], z["l"]
    des = z["designed"] if "designed" in z.files else None
    L2, n, mm2 = CT.merge_specks(V, F, L.astype(np.int64), des, a.min_mm2, a.zone)
    print(f"merged {n} piece(s), {mm2} mm2, under {a.min_mm2} mm2" + ("" if des is not None else
          "  (no `designed` array in the input: nothing was protected)"))
    extra = {k: z[k] for k in z.files if k not in ("v", "f", "l")}
    np.savez(a.dst, v=V, f=F, l=L2.astype(np.uint8), **extra)
    print(f"wrote {a.dst}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("apply")
    p.add_argument("contacts"); p.add_argument("src"); p.add_argument("dst"); p.add_argument("--palette")
    p.add_argument("--names", help="colour names when contacts.json has no palette block: 'skin,black,white' in the "
                                   "label order of --palette, 'a=#hex,b=#hex', a JSON with a palette block, or JOB.yaml")
    p.add_argument("--only", nargs="*"); p.add_argument("--report"); p.add_argument("--dry-run", action="store_true")
    p.add_argument("--stage", choices=["pre", "post"], help="pre = grow / proud / cut (before the crease cut); "
                                                            "post = primitive / refit (after it)")
    p.set_defaults(fn=cmd_apply)
    p = sub.add_parser("specks", help="after the designs: merge undesigned pieces under --min-mm2")
    p.add_argument("src"); p.add_argument("dst"); p.add_argument("--min-mm2", type=float, default=1.5)
    p.add_argument("--zone", nargs=6, type=float)
    p.set_defaults(fn=cmd_specks)
    p = sub.add_parser("methods")
    p.set_defaults(fn=lambda a: print(CT.__doc__) or 0)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
