#!/usr/bin/env python3
"""Stage 3, coloured path -- two Tripo calls off ONE model task.

    python3 scripts/gen_textured_for_color.py projects/$NAME/approved/<n>.png projects/$NAME/models

Positional arguments only: <image> <out_dir>.

COSTS CREDITS.  Do not run this until a human has approved a specific render.

Produces two files that are used together and are useless apart:

  <n>_textured.glb    the COLOUR source.  image_to_model with texture=True,
                      pbr=False.  Its geometry is Tripo's raw pre-repair mesh
                      -- many shells, thousands of open edges -- and is
                      unprintable.  pbr=False is deliberate: PBR bakes specular
                      and lighting into the texture and makes flat colour
                      quantisation much harder.

  <n>_geometry.3mf    the repaired, watertight, single-body geometry.
                      convert_model with format=3mf and
                      original_model_task_id pointing at the SAME model task.
                      It arrives flat grey #666 -- colour does not survive into
                      the 3MF.

Both halves must come from the same model task.  That shared parentage is what
puts them in one coordinate frame, which is the entire basis of the Stage 4
nearest-vertex colour fusion.  Two separately generated models will not align
and the transfer will be garbage.

format: glb on convert_model returns HTTP 400.  It must be 3mf.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tripo import TaskStore, Tripo, model_url

MODEL_VERSION = "v3.1-20260211"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image", help="the approved render")
    ap.add_argument("out_dir", help="models/ directory")
    ap.add_argument("--model-version", default=MODEL_VERSION)
    ap.add_argument("--texture-quality", default="detailed",
                    choices=["standard", "detailed"])
    a = ap.parse_args(argv)

    img = Path(a.image)
    if not img.exists():
        sys.exit(f"no such image: {img}")
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = img.stem

    glb = out_dir / f"{stem}_textured.glb"
    geo = out_dir / f"{stem}_geometry.3mf"
    store = TaskStore(out_dir / f"{stem}_tasks.json")
    t = Tripo(store=store)

    print(f"gen_textured_for_color: {img.name}")
    print("  THIS SPENDS TRIPO CREDITS (~35/model).")
    print(f"  task ids -> {store.path.name}  (do not delete: it is how a "
          f"killed run resumes for free)")

    # -- 1. textured model --------------------------------------------------
    gen_id = store.get("image_to_model_textured")
    if not gen_id:
        ref = t.file_ref(img)
        gen_id = t.submit({
            "type": "image_to_model",
            "model_version": a.model_version,
            "file": ref,
            "texture": True,
            "pbr": False,          # PBR bakes lighting in and defeats quantisation
            "texture_quality": a.texture_quality,
            "texture_alignment": "original_image",
        }, key="image_to_model_textured")
    data = t.poll(gen_id)

    if not glb.exists() or glb.stat().st_size == 0:
        t.download(model_url(data), glb)
    else:
        print(f"  = {glb.name} exists")

    # -- 2. watertight geometry from the SAME task -------------------------
    if not geo.exists() or geo.stat().st_size == 0:
        conv = t.run({
            "type": "convert_model",
            "format": "3mf",              # 'glb' here returns HTTP 400
            "original_model_task_id": gen_id,
            "texture": True,
        }, key="convert_3mf")
        t.download(model_url(conv), geo)
    else:
        print(f"  = {geo.name} exists")

    print("\nboth halves ready:")
    print(f"  colour   {glb}")
    print(f"  geometry {geo}")
    print("\nnext (free, iterate as much as you like):")
    print(f"  python3 scripts/colorize_3mf.py {glb} \\")
    print(f"      --geometry {geo} \\")
    print(f"      -o {out_dir / (stem + '_colored.3mf')} \\")
    print('      --palette "#...,#...,#...,#...,#..." --height 120 --obj \\')
    print("      --black-chroma 8 --color-space lab --luma-weight 0.35")
    return 0


if __name__ == "__main__":
    sys.exit(main())
