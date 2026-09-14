#!/usr/bin/env python3
"""Relabel a coloured 3MF's slots without touching which face is in which slot.

    python scripts/recolor_slots.py in.3mf -o out.3mf --map "#E4BBA4=#F5F1E8,#2A1208=#1A1A1A"
    python scripts/recolor_slots.py in.3mf -o out.3mf --palette "#1A1A1A,#5A3A1E,..."

Why this exists
---------------
A palette hex does two different jobs and they pull in opposite directions:

  1. it decides WHICH VERTICES GROUP TOGETHER  (nearest-colour assignment), and
  2. it decides WHAT COLOUR PRINTS.

For job 1 the hex must sit near the model's ACTUAL baked tone, or the region
does not gather cleanly -- a beard that is cream #E4BBA4 on the model will not
gather around a pure white #F5F1E8, because skin at #DCA789 is nearer. For job 2
you want the clean colour from the client's source art, not the muddy baked one.

So: cluster with tones taken from the model, then relabel the slots to the
colours you actually want to print. Faces never move between slots -- only the
`<m:colorgroup>` entries change -- so this cannot introduce speckle or leaks.

Order matters: `--palette` replaces slot 1..N in the file's own slot order,
which `verify_3mf.py` prints. `--map` is safer, matching by current hex.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mesh3mf import read_3mf, write_colorgroup_3mf  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--map", help='"#old=#new,#old=#new" -- matched by hex')
    ap.add_argument("--palette", help="full replacement palette, in slot order")
    a = ap.parse_args(argv)

    tm = read_3mf(a.src)
    if tm.is_project:
        raise SystemExit("relabel the bare 3MF, then run colorgroup_to_painted.py")
    m = tm.mesh
    old = [h[:7].upper() for h in tm.colorgroup]
    if not old:
        raise SystemExit("no <m:colorgroup> in this file -- nothing to relabel")

    new = list(old)
    if a.palette:
        want = ["#" + h.strip().lstrip("#").upper() for h in a.palette.split(",")]
        if len(want) != len(old):
            raise SystemExit(
                f"file has {len(old)} slots, --palette gives {len(want)}.\n"
                f"current slot order: {', '.join(old)}")
        new = want
    elif a.map:
        pairs = {}
        for part in a.map.split(","):
            k, _, v = part.partition("=")
            pairs["#" + k.strip().lstrip("#").upper()] = \
                "#" + v.strip().lstrip("#").upper()
        unknown = set(pairs) - set(old)
        if unknown:
            raise SystemExit(
                f"not in this file: {', '.join(sorted(unknown))}\n"
                f"current slots: {', '.join(old)}")
        new = [pairs.get(h, h) for h in old]
    else:
        raise SystemExit("give --map or --palette")

    fi = None if m.face_color_index is None else np.asarray(m.face_color_index)
    counts = (np.bincount(fi, minlength=len(old)) if fi is not None
              else np.zeros(len(old), int))
    total = max(counts.sum(), 1)

    print(f"=== {a.src}")
    print(f"  {len(m.triangles):,} faces, {len(old)} slot(s). "
          f"Faces do not move -- only the labels change.")
    for i, (o, nn) in enumerate(zip(old, new), 1):
        arrow = "  ->  " + nn if o != nn else "      (unchanged)"
        print(f"    slot {i}  {o}{arrow}   {100*counts[i-1]/total:5.2f}% of faces")

    write_colorgroup_3mf(Path(a.out), np.asarray(m.vertices, float),
                         np.asarray(m.triangles, np.int64), fi, new)
    print(f"\n  -> {a.out}")
    print("\nnext (mandatory):")
    print(f"  python3 scripts/render_3mf.py {a.out} "
          f"-o {Path(a.out).with_suffix('')}_views.png")
    print(f"  python3 scripts/verify_3mf.py {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
