#!/usr/bin/env python3
"""Stage 3, single-colour path -- approved render -> watertight 3MF.

    python3 scripts/image_to_3d.py projects/$NAME/approved -o projects/$NAME/models --height 120

COSTS CREDITS.  Do not run this until a human has approved a specific render.

One Tripo image_to_model call with texture=False, pbr=False, then a
convert_model to 3MF, then a local rescale so the Z extent equals --height mm.

Heights: default 120 mm.  For a couple, run each person separately --
man 120 mm, woman 110 mm -- so the pair reads as proportionate side by side.

If you want an N-filament coloured print, STOP: use gen_textured_for_color.py
instead.  Colour is a different pair of Tripo calls, not a post-processing step
you can bolt on to this output later.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import mesh3mf
import meshutil
from _common import add_common_args, ensure_dir, image_files
from tripo import TaskStore, Tripo, model_url

MODEL_VERSION = "v3.1-20260211"


def build_one(img: Path, out_dir: Path, height: float, model_version: str):
    stem = img.stem
    store = TaskStore(out_dir / f"{stem}_tasks.json")
    t = Tripo(store=store)

    final = out_dir / f"{stem}_geometry.3mf"
    if final.exists() and final.stat().st_size > 0:
        print(f"  = {final.name} exists, skipping")
        return final

    print(f"[{stem}] image_to_model (untextured)")
    gen_id = store.get("image_to_model")
    if not gen_id:
        ref = t.file_ref(img)
        gen_id = t.submit({
            "type": "image_to_model",
            "model_version": model_version,
            "file": ref,
            "texture": False,
            "pbr": False,
        }, key="image_to_model")
    t.poll(gen_id)

    print(f"[{stem}] convert_model -> 3mf")
    conv = t.run({
        "type": "convert_model",
        "format": "3mf",
        "original_model_task_id": gen_id,
        "texture": False,
    }, key="convert_3mf")

    raw = out_dir / f"{stem}_raw.3mf"
    t.download(model_url(conv), raw)

    print(f"[{stem}] rescaling to {height} mm on Z")
    tm = mesh3mf.read_3mf(raw)
    m = tm.mesh
    up = meshutil.detect_up_axis(m.vertices)
    verts = meshutil.normalize(m.vertices, height, up)
    mesh3mf.write_colorgroup_3mf(final, verts, m.triangles, None, [], name=stem)

    rep = meshutil.topology_report(verts, m.triangles)
    ext = verts.max(axis=0) - verts.min(axis=0)
    print(f"  -> {final.name}")
    print(f"     {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm, "
          f"{len(m.triangles):,} faces, watertight={rep['is_watertight']}, "
          f"bodies={rep['body_count']}, open_edges={rep['open_edges']}")
    return final


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", help="approved render, or a directory of them")
    add_common_args(ap)
    ap.add_argument("--height", type=float, default=120.0,
                    help="target Z extent in mm (default 120)")
    ap.add_argument("--model-version", default=MODEL_VERSION)
    a = ap.parse_args(argv)

    out_dir = ensure_dir(a.output_dir or "models")
    srcs = image_files(a.input, a.limit)

    print("image_to_3d: THIS SPENDS TRIPO CREDITS (~35/model)")
    print(f"  {len(srcs)} image(s) -> {out_dir}  height={a.height} mm")
    ok = 0
    for img in srcs:            # serial: credits, not throughput
        try:
            build_one(img, out_dir, a.height, a.model_version)
            ok += 1
        except Exception as exc:  # noqa: BLE001
            print(f"  !! {img.name}: {exc}", file=sys.stderr)
    print(f"done: {ok}/{len(srcs)}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
