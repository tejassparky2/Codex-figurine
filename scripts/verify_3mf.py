#!/usr/bin/env python3
"""Stage 5 -- structural verification.  Run it on EVERY file, every time.

    python3 scripts/verify_3mf.py projects/$NAME/models/*.3mf

Checking the triangles is not enough.  What places a model on the plate is the
<build> item, not the mesh -- a file can have every vertex correct and still
open blank in the slicer.  This tool exists because two parts shipped blank
after passing every triangle-level check.

So the checks here are, in order of what actually catches real defects:

  1. <build> items exist and every objectid resolves to a real object
  2. an INDEPENDENT load via trimesh.  trimesh.load() raising KeyError: 'world'
     means the build graph is empty -- that error is the tell, not a quirk of
     trimesh, and must never be waved away.  Loaded with process=False, because
     process=True re-welds vertices and invents non-watertightness
  3. zip entry order: [Content_Types].xml must come first
  4. geometry: extents, open edges, body count
  5. filament inventory and face distribution

Exit code is non-zero if any file fails a hard check.
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

import numpy as np

import mesh3mf
import meshutil
from _common import parse_hex

OK = "  ok  "
BAD = "  FAIL"
WARN = "  warn"


def layer_settings_problem(path: Path) -> bool:
    """True (and prints FAIL) when the Orca GUI would not slice the layers the file asks for.

    Orca's GUI keeps only the keys listed in different_settings_to_system[0] as changes to the named print preset and
    resets the others to the preset. A READY file with layer_height 0.2 on the "0.16mm Standard" preset that does
    not list layer_height sliced ALL at 0.16 in the owner's GUI (2026-12-05: 683 layers, 7 h 07 instead of 602
    layers, 6 h 11). The headless CLI reads the value directly, so the slice check alone cannot catch this.
    """
    import json
    import re
    import zipfile
    try:
        with zipfile.ZipFile(path) as z:
            if "Metadata/project_settings.config" not in z.namelist():
                return False
            cfg = json.loads(z.read("Metadata/project_settings.config"))
            ranges = "Metadata/layer_config_ranges.xml" in z.namelist()
    except (zipfile.BadZipFile, ValueError, KeyError):
        return False
    lh = cfg.get("layer_height")
    preset = str(cfg.get("print_settings_id") or "")
    dif = cfg.get("different_settings_to_system") or [""]
    listed = "layer_height" in str(dif[0]).split(";")
    m = re.match(r"\s*([0-9.]+)\s*mm", preset)
    if lh is None or not m:
        return False
    if abs(float(lh) - float(m.group(1))) > 1e-6 and not listed:
        print(f"{BAD} layer_height {lh} differs from the preset '{preset}' but is not in "
              f"different_settings_to_system: the Orca GUI will slice at {m.group(1)} mm"
              + (" (the height-range modifier then does nothing)" if ranges else ""))
        return True
    if ranges:
        print(f"{OK} layers: body {lh} mm (kept by the GUI), height-range modifier present")
    return False


def check(path: Path, expect_height: float | None = None) -> bool:
    print(f"\n=== {path}")
    if not path.exists():
        print(f"{BAD} file does not exist")
        return False
    print(f"      {path.stat().st_size/1e6:.2f} MB")

    hard_fail = False

    # -- 3. zip layout -----------------------------------------------------
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
    if names and names[0] == "[Content_Types].xml":
        print(f"{OK} zip order: [Content_Types].xml first")
    else:
        print(f"{BAD} zip order: first entry is {names[0] if names else '<empty>'}")
        hard_fail = True
    if any(n == "_rels/.rels" for n in names):
        print(f"{OK} _rels/.rels present")
    else:
        print(f"{BAD} _rels/.rels missing")
        hard_fail = True

    try:
        tm = mesh3mf.read_3mf(path)
    except Exception as exc:  # noqa: BLE001
        print(f"{BAD} unreadable: {exc}")
        return False

    kind = "Bambu project" if tm.is_project else "bare 3MF"
    print(f"      {kind};  mesh in {tm.obj_entry};  build in {tm.build_entry}")

    # -- 1. build items ----------------------------------------------------
    object_ids = {m.object_id for m in tm.meshes}
    if not tm.build_items:
        print(f"{BAD} <build> has no <item>: this opens on a BLANK PLATE")
        print("       (the mesh being present is exactly why triangle-level")
        print("        checks pass on a file that ships blank)")
        hard_fail = True
    else:
        unresolved = [b for b in tm.build_items if b["objectid"] not in object_ids]
        if unresolved and not tm.is_project:
            print(f"{BAD} build items reference missing objects: "
                  f"{[b['objectid'] for b in unresolved]}")
            hard_fail = True
        else:
            print(f"{OK} <build>: {len(tm.build_items)} item(s) -> "
                  f"objects {sorted({b['objectid'] for b in tm.build_items})}")

    if tm.is_project and tm.obj_entry == tm.build_entry:
        print(f"{WARN} project layout but mesh and build share one file")

    # -- 2. independent load ----------------------------------------------
    try:
        import trimesh  # noqa: PLC0415

        try:
            scene = trimesh.load(str(path), process=False)
            geo = (scene.to_geometry()
                   if isinstance(scene, trimesh.Scene) else scene)
            internal_faces = sum(len(m.triangles) for m in tm.meshes)
            if len(geo.faces):
                print(f"{OK} trimesh.load(process=False): "
                      f"{len(geo.vertices):,} vertices, {len(geo.faces):,} faces")
            elif internal_faces and tm.is_project:
                # trimesh does not resolve production-extension
                # <component p:path="/3D/Objects/object_1.model" .../>
                # references into external object files -- which is exactly how
                # a Bambu project stores its mesh.  A zero-face load here is a
                # trimesh limitation, NOT evidence that the file is blank.  But
                # it does mean the independent second opinion is UNAVAILABLE on
                # project files, so it must never be printed as a pass.
                print(f"{WARN} trimesh.load(process=False) returned 0 faces.")
                print(f"       trimesh does not follow p:path component "
                      f"references, so the INDEPENDENT check is "
                      f"INCONCLUSIVE here.")
                print(f"       Internal parser found {internal_faces:,} "
                      f"faces.  This file has NOT had a second opinion -- "
                      f"open it in a slicer before shipping.")
            else:
                print(f"{BAD} trimesh.load(process=False) returned 0 faces "
                      f"-- nothing is placed. This file opens blank.")
                hard_fail = True
        except KeyError as exc:
            if "world" in str(exc):
                print(f"{BAD} trimesh.load -> KeyError: 'world' "
                      f"-- the build graph is EMPTY. This file opens blank.")
                hard_fail = True
            else:
                print(f"{BAD} trimesh.load -> KeyError: {exc}")
                hard_fail = True
        except Exception as exc:  # noqa: BLE001
            print(f"{BAD} trimesh.load raised {type(exc).__name__}: {exc}")
            hard_fail = True
    except ImportError:
        print(f"{WARN} trimesh not installed -- the independent load was "
              f"SKIPPED.\n       pip install trimesh, then re-run. The build "
              f"check above is the same defect class trimesh catches, but a "
              f"second opinion is the point.")

    # -- 4. geometry -------------------------------------------------------
    for m in tm.meshes:
        v, f = m.vertices, m.triangles
        if len(f) == 0:
            print(f"{BAD} object {m.object_id}: no triangles")
            hard_fail = True
            continue
        ext = v.max(axis=0) - v.min(axis=0)
        rep = meshutil.topology_report(v, f)
        print(f"      object {m.object_id}: {len(v):,} vertices, {len(f):,} faces")
        print(f"      W x D x H = {ext[0]:.2f} x {ext[1]:.2f} x {ext[2]:.2f} mm")
        if rep["is_watertight"]:
            print(f"{OK} watertight, bodies={rep['body_count']}")
        else:
            lvl = WARN
            print(f"{lvl} open_edges={rep['open_edges']}, "
                  f"non_manifold={rep['non_manifold_edges']}, "
                  f"bodies={rep['body_count']}")
            if rep["open_edges"]:
                # sub-nozzle slivers are not worth chasing; Bambu repairs them
                print("       sub-nozzle slivers are auto-repaired on import; "
                      "chasing them has never improved a print.")
        if rep["body_count"] > 1:
            print(f"{WARN} bodies={rep['body_count']}: expected for a merged "
                  f"split group (Bambu displays them as separate parts, they "
                  f"slice as one mass). Say so in the handoff.")
        if expect_height is not None and abs(ext[2] - expect_height) > 0.5:
            print(f"{BAD} height {ext[2]:.2f} mm != expected {expect_height} mm")
            hard_fail = True

    # -- 5. filaments ------------------------------------------------------
    m = tm.meshes[0] if tm.meshes else None
    if tm.colorgroup:
        pal = [c[:7] for c in tm.colorgroup]
        print(f"{OK} colorgroup: {len(pal)} filament(s)")
        if m is not None and m.face_color_index is not None:
            used = np.unique(m.face_color_index)
            pctc = meshutil.face_distribution(m.face_color_index, len(pal))
            pcta = meshutil.face_distribution(
                m.face_color_index, len(pal),
                meshutil.face_areas(m.vertices, m.triangles))
            for i, hx in enumerate(pal):
                mark = " " if i in used else " (unused)"
                print(f"        {hx}  {pctc[i]:6.2f}% faces / "
                      f"{pcta[i]:6.2f}% area{mark}")
            if m.face_color_index.max(initial=0) >= len(pal):
                print(f"{BAD} a p1 index exceeds the colorgroup size")
                hard_fail = True
        else:
            print(f"{WARN} colorgroup present but no per-triangle p1 indices")
    elif m is not None and m.paint_codes is not None:
        codes, counts = np.unique([c or "" for c in m.paint_codes],
                                 return_counts=True)
        print(f"{OK} Bambu paint_color: {len(codes)} code(s)")
        pal = tm.filament_colour
        for code, cnt in zip(codes, counts):
            slot = (mesh3mf.PAINT_CODES.index(code.upper()) + 1
                    if code.upper() in mesh3mf.PAINT_CODES else 1)
            hx = pal[slot - 1] if slot - 1 < len(pal) else "?"
            label = code or "(none)"
            print(f"        code {label:>4} -> slot {slot} {hx}  "
                  f"{100.0*cnt/len(m.paint_codes):6.2f}% faces")
        if pal:
            print(f"      project filament_colour: {', '.join(pal)}")
    elif tm.basematerials:
        print(f"{WARN} basematerials encoding: shows NO colour in Bambu Studio")
    else:
        print(f"      single colour (no colour resource)")

    if layer_settings_problem(path):
        hard_fail = True

    print(f"\n      => {'FAILED' if hard_fail else 'passed'}")
    return not hard_fail


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="one or more 3MF files")
    ap.add_argument("--expect-height", type=float, default=None,
                    help="fail if the Z extent differs by more than 0.5 mm")
    a = ap.parse_args(argv)

    results = [check(Path(f), a.expect_height) for f in a.files]
    bad = [f for f, r in zip(a.files, results) if not r]
    print(f"\n{len(results) - len(bad)}/{len(results)} passed")
    if bad:
        print("failed:")
        for f in bad:
            print(f"  {f}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
