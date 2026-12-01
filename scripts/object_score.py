#!/usr/bin/env python3
"""Object-level leak check: pieces, area, neighbours and edge raggedness per object, against objects.json.

    # draft a manifest from a GOOD build (then edit it: names, pairs, what must stay smooth)
    python scripts/object_score.py init whole/final_cut.npz --palette palette.json --names circles.json \
        -o objects.json [--min-area 3] [--zone X0 X1 Y0 Y1 Z0 Z1]
    # add one contact boundary to watch (hand|trousers, fringe|forehead, teeth|skin ...)
    python scripts/object_score.py add-boundary objects.json --id "grandpa.hand|trousers" \
        --zone -78 -65 -16 -4 54 68 --colours skin,black
    # the check: on the working model, or on the exported part files
    python scripts/object_score.py check whole/final_cut.npz --palette palette.json --objects objects.json
    python scripts/object_score.py check Part-A.3mf Part-B.3mf --objects objects.json [--report out.json]
    #   --undeclared  also fail on any piece of colour (>= min_area) that no object claims: a NEW wrong region
    # no manifest needed: one line per file, to compare versions and jobs (islands, raggedness of every colour pair)
    python scripts/object_score.py summary v9.3mf v10.3mf [--pairs] [--report out.json]

Why (docs/LIVE_JOB_METHODS.md Problem 2): leak_score.py counts specks; a missing rim, a brow fused to a hair lock, a
sleeve in the wrong colour or a ragged hand-on-trousers edge score clean there.  Here every object the customer
would name has expected pieces, area, neighbours and smooth edges (pipeline/objects.py), and the number that
matters is `object_fail`.  Exit code 1 when it is not 0.
--names: a JSON file with a "palette" block of colour names -> hex (circles.json or objects.json), or "a=#hex,b=#hex".
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import model as MD  # noqa: E402
from pipeline import objects as OB  # noqa: E402


def read_names(s, palette=None):
    try:
        return MD.read_names(s, palette)
    except ValueError as e:
        raise SystemExit(f"--names: {e}")


def cmd_init(a):
    model = MD.load(a.model, a.palette)
    names = read_names(a.names, a.palette)
    if not names:
        raise SystemExit("--names is required (colour names -> hex)")
    objs = OB.draft(model, names, a.min_area, a.pad, a.zone, a.tol)
    d = {"job": a.job, "palette": names, "min_area": a.min_area, "objects": objs, "pairs": [], "boundaries": []}
    OB.save(d, a.out)
    specks = sum(o.get("specks_ok", 0) for o in objs)
    print(f"{len(objs)} objects drafted -> {a.out}")
    rag = [o for o in objs if "ragged_in_draft" in o]
    if rag:
        print(f"{len(rag)} object outline(s) are already above the raggedness limit in this build (max_wiggle set to "
              f"1.25 x their value; delete it to demand a designed edge): " + ", ".join(o["id"] for o in rag[:12]))
    print(f"this build already has {specks} speck(s) inside object zones (recorded as specks_ok; set them to 0 to "
          f"make the check demand a clean build)")
    return 0


def cmd_add_boundary(a):
    d = OB.load(a.objects)
    cols = a.colours.split(",")
    if len(cols) != 2 or any(c not in d["palette"] for c in cols):
        raise SystemExit("--colours needs two names from the manifest palette")
    if any(b["id"] == a.id for b in d["boundaries"]):
        raise SystemExit(f"boundary '{a.id}' already exists")
    d["boundaries"].append({"id": a.id, "zone": a.zone, "colours": cols, "max_islands": 0})
    OB.save(d, a.objects)
    print(f"added boundary {a.id}")
    return 0


def cmd_check(a):
    d = OB.load(a.objects, read_names(a.names, a.palette))
    models = [(MD.load(m, a.palette), {}) for m in a.models]
    rows, fail = OB.check(models, d)
    if a.undeclared:
        for m, _ in models:
            extra = OB.undeclared(m, d)
            rows += extra
            fail += len(extra)
    w = max([len(r["id"]) for r in rows] + [4])
    shown = 0
    for r in sorted(rows, key=lambda r: r["status"] != "FAIL"):
        if r["status"] == "FAIL" or a.all:
            extra = ""
            if r["status"] == "PASS" and "area_mm2" in r:
                extra = f"area {r['area_mm2']} mm2, {r.get('pieces', '?')} piece(s)"
            print(f"{r['status']:5s} {r['id']:<{w}s}  " + ("; ".join(r["problems"]) or extra))
            shown += 1
    print(f"\nobject_fail = {fail} of {len(rows)} checks ({len(d['objects'])} objects, {len(d['pairs'])} pairs, "
          f"{len(d['boundaries'])} boundaries)" + ("" if a.all or not (len(rows) - shown) else "  (--all lists the passes)"))
    if a.report:
        Path(a.report).write_text(json.dumps({"object_fail": fail, "rows": rows}, indent=1, default=float),
                                  encoding="utf-8")
    return 1 if fail else 0


def cmd_holes(a):
    names = read_names(a.names, a.palette)
    if not names:
        raise SystemExit("--names is required (colour names -> hex, or names in the label order of --palette)")
    total = 0
    rep = {}
    for m in a.models:
        rows = OB.view_holes(MD.load(m, a.palette), names, a.hole.split(","), a.surround.split(","),
                             max_mm2=a.max_mm2, depth_mm=a.depth)
        rep[str(m)] = rows
        for r in rows:
            print(f"FAIL  {Path(m).name}: {r['mm2']} mm2 of {r['colour']} seen through {r['through']} at {r['at']} "
                  f"({r['depth_mm']} mm behind it, view {r['view']} deg)")
        total += len(rows)
    print(f"holes = {total}  (a front-surface brush or a primitive over the gap fixes one; island rules cannot)")
    if a.report:
        Path(a.report).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    return 1 if total else 0


def cmd_summary(a):
    rows = []
    for m in a.models:
        r = OB.summary(MD.load(m, a.palette))
        rows.append(r)
        t = r["total"]
        print(f"{Path(m).name}: {r['faces']:,} faces | islands {t['islands']} ({t['islands_mm2']} mm2) | boundary "
              f"{t['boundary_mm']} mm, wiggle {t['wiggle']} rad/mm, rms {t['rms_mm']} mm, in bits {t['fragment_pct']} %, "
              f"ragged pairs {t['ragged_pair_pct']} % of length")
        if a.pairs:
            for k, v in sorted(r["pairs"].items(), key=lambda kv: -kv[1]["length_mm"]):
                print(f"    {k}: {v['length_mm']} mm, wiggle {v['wiggle']}, rms {v['rms_mm']}, bits {v['fragments']}"
                      + ("  RAGGED" if v["ragged"] else ""))
    if a.report:
        Path(a.report).write_text(json.dumps(rows, indent=1, default=float), encoding="utf-8")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    box = dict(nargs=6, type=float, metavar=("X0", "X1", "Y0", "Y1", "Z0", "Z1"))

    p = sub.add_parser("init", help="draft objects.json from a good build")
    p.add_argument("model"); p.add_argument("--palette"); p.add_argument("--names", required=True)
    p.add_argument("-o", "--out", required=True); p.add_argument("--min-area", type=float, default=3.0)
    p.add_argument("--pad", type=float, default=1.5); p.add_argument("--tol", type=float, default=0.2)
    p.add_argument("--zone", **box); p.add_argument("--job", default="")
    p.set_defaults(fn=cmd_init)

    p = sub.add_parser("add-boundary", help="watch one contact boundary")
    p.add_argument("objects"); p.add_argument("--id", required=True); p.add_argument("--zone", required=True, **box)
    p.add_argument("--colours", required=True)
    p.set_defaults(fn=cmd_add_boundary)

    p = sub.add_parser("check", help="judge every object, pair and boundary")
    p.add_argument("models", nargs="+"); p.add_argument("--objects", required=True); p.add_argument("--palette")
    p.add_argument("--names", help="colour names when the JSON has no palette block: 'skin,black,white' in the label order of --palette, 'a=#hex,b=#hex', a JSON with a palette block, or JOB.yaml")
    p.add_argument("--report"); p.add_argument("--all", action="store_true")
    p.add_argument("--undeclared", action="store_true",
                   help="also fail on pieces of colour no object claims (whole-model adjacency: ~1.5 GB RAM at 6 M faces)")
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("summary", help="manifest-free scoreboard of a model (islands, raggedness per colour pair)")
    p.add_argument("models", nargs="+"); p.add_argument("--palette"); p.add_argument("--report")
    p.add_argument("--pairs", action="store_true")
    p.set_defaults(fn=cmd_summary)

    p = sub.add_parser("holes", help="a colour seen THROUGH a gap in another object (skin through hair)")
    p.add_argument("models", nargs="+"); p.add_argument("--palette"); p.add_argument("--names")
    p.add_argument("--hole", default="skin", help="colour(s) that show through, comma separated")
    p.add_argument("--surround", required=True, help="colour(s) of the object with the gap (hair): black,silver")
    p.add_argument("--max-mm2", type=float, default=8.0); p.add_argument("--depth", type=float, default=0.5)
    p.add_argument("--report")
    p.set_defaults(fn=cmd_holes)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
