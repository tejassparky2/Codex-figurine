#!/usr/bin/env python3
"""Bridge -- bare colorgroup 3MF -> real Bambu project with paint_color.

    python3 scripts/colorgroup_to_painted.py <colored>.3mf -o <colored>_painted.3mf

REQUIRED BEFORE SPLITTING.  Stage 4 output is a bare 3MF: its mesh and its
<build> items live in the same 3D/3dmodel.model.  split_painted_3mf.py clones
the source project and swaps the new mesh into obj_entry -- on a real project
that is 3D/Objects/object_1.model, with the <build> items safely separate in
3D/3dmodel.model.  On a bare 3MF, obj_entry IS the build-bearing file: it gets
replaced by a mesh with an empty <build/>, and Bambu opens the result on a
blank plate with "no geometry data".

Two parts shipped that way before the splitter learned to hard-stop.  What let
them through review: the mesh really is in the file, so every triangle-level
check passes -- face counts, watertightness, filament inventory, even a render
made by re-parsing the output.  Only a slicer notices.  trimesh.load() notices
too (KeyError: 'world', because it walks the build graph and finds nothing
placed) -- that error is the tell, not a quirk of trimesh.

The mesh is copied verbatim; only the colour encoding and the project shell
change.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

import mesh3mf
from _common import ensure_dir


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", help="the bare colorgroup 3MF from Stage 4")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--template", default=None,
                    help="an existing Bambu project to inherit print settings from")
    ap.add_argument("--name", default=None, help="object name in the project")
    a = ap.parse_args(argv)

    src = Path(a.model)
    if not src.exists():
        sys.exit(f"no such file: {src}")
    out = Path(a.output)
    ensure_dir(out.parent)

    tm = mesh3mf.read_3mf(src)
    m = tm.mesh

    if not tm.colorgroup:
        if m.paint_codes is not None:
            sys.exit(f"{src.name} already uses paint_color -- nothing to do.")
        sys.exit(f"{src.name} has no colorgroup. Colour it first with "
                 f"colorize_3mf.py or segment_paint_3mf.py.")
    if m.face_color_index is None:
        sys.exit(f"{src.name} has a colorgroup but no per-triangle p1 indices.")

    palette = [c[:7].upper() for c in tm.colorgroup]
    n = len(palette)
    if n > len(mesh3mf.PAINT_CODES):
        sys.exit(f"{n} colours exceeds the {len(mesh3mf.PAINT_CODES)} paint "
                 f"codes this tool knows about.")

    idx = np.clip(m.face_color_index, 0, n - 1)
    codes = [mesh3mf.PAINT_CODES[i] for i in idx]

    name = a.name or out.stem
    print(f"colorgroup_to_painted: {src.name} -> {out.name}")
    print(f"  {len(m.vertices):,} vertices, {len(m.triangles):,} faces "
          f"(copied verbatim)")
    print(f"  {n} filament slot(s):")
    for i, hx in enumerate(palette):
        cnt = int((idx == i).sum())
        print(f"    slot {i+1}  {hx}  paint_color={mesh3mf.PAINT_CODES[i]:>3}  "
              f"{100.0*cnt/len(idx):6.2f}% of faces")

    if a.template:
        mesh3mf.replace_object_mesh(Path(a.template), out,
                                    [(m.vertices, m.triangles, codes)],
                                    filament_hex=palette, name=name)
    else:
        mesh3mf.write_bambu_project(out, [(m.vertices, m.triangles, codes)],
                                    palette, name=name)

    chk = mesh3mf.read_3mf(out)
    print(f"\n  -> {out}")
    print(f"     project layout: mesh in {chk.obj_entry}, "
          f"build in {chk.build_entry}, {len(chk.build_items)} build item(s)")
    if chk.obj_entry == chk.build_entry or not chk.build_items:
        print("  !! the output is NOT a valid project -- do not ship it")
        return 1
    print("\n  paint_color codes are slot indices, not colours. If Bambu shows")
    print("  the wrong filament per region on first use, check the mapping in")
    print("  mesh3mf.PAINT_CODES against a project Bambu itself saved.")
    print(f"\nnext:\n  python3 scripts/verify_3mf.py {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
