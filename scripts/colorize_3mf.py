#!/usr/bin/env python3
"""Stage 4, default path -- per-vertex colouring into an N-filament 3MF.

    python3 scripts/colorize_3mf.py projects/$NAME/models/<n>_textured.glb \\
      --geometry projects/$NAME/models/<n>_geometry.3mf \\
      -o projects/$NAME/models/<n>_colored.3mf \\
      --palette "#1B3C9E,#B81E1E,#D9A128,#E8B98F,#14100E" --height 120 --obj

FREE and LOCAL.  Iterate here as much as you like -- the Tripo artefacts are
already paid for and cached on disk.

What it does, in order:
  1. sample the GLB's texture -> per-vertex RGB
  2. reorient to Z-up, scale to --height on Z, centre X/Y, sit on Z=0
  3. load the watertight --geometry mesh and apply the IDENTICAL normalisation
  4. KDTree nearest-vertex transfer of colour onto the watertight mesh
     (should measure ~0.000 mm: they share a coordinate frame)
  5. snap each vertex to the nearest palette colour
  6. face colour = majority vote of its three vertices
  7. write <m:colorgroup> per-triangle indices, plus OBJ/MTL

Always pass --obj: OBJ+MTL gives the crispest face-colour import in Bambu.

--encoding colorgroup is the default and is what Bambu actually reads.
basematerials shows NO colour in Bambu Studio -- never ship it as a colour
deliverable.

Start plain.  Add a tuning knob only when the Stage 5 verification render or
the printed face distribution shows a region going to the wrong colour:

  shaded light region bleeding warm  -> --color-space lab --luma-weight 0.35
  dark creases going black           -> --black-chroma 8      <- most common
  light rim on hairlines/brows/eyes  -> --open "#<lightest>=6"
  light body + dark detail speckling -> --dark-below <L> --color-space lab
  feet or base the wrong colour      -> --floor-color <hex> --floor-frac 0.05
  grey hair snapping to a garment    -> --color-space lab --luma-weight 0.35
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

import glbread
import mesh3mf
import meshutil
from _common import ensure_dir, hex_of, parse_hex, parse_palette
from colorspace import describe_palette
from quantize import histogram_L, kmeans_palette, quantize


def parse_open(specs):
    """--open '#F0E9DC=6' (repeatable) -> [(rgb, radius), ...]"""
    out = []
    for s in specs or []:
        if "=" not in s:
            raise SystemExit(f'--open needs the form "#HEX=N", got {s!r}')
        hx, _, n = s.partition("=")
        out.append((parse_hex(hx), int(n)))
    return out


def load_color_source(glb_path: Path, height: float, up_spec: str,
                      texture_filter: str):
    verts, faces, cols = glbread.load_colored(glb_path, texture_filter)
    up = meshutil.resolve_up(verts, up_spec)
    print(f"  colour source: {len(verts):,} vertices, {len(faces):,} faces, "
          f"up-axis={'xyz'[up]}")
    return meshutil.normalize(verts, height, up), cols


def load_geometry(geo_path: Path, height: float, up_spec: str):
    tm = mesh3mf.read_3mf(geo_path)
    m = tm.mesh
    up = meshutil.resolve_up(m.vertices, up_spec)
    print(f"  geometry:      {len(m.vertices):,} vertices, "
          f"{len(m.triangles):,} faces, up-axis={'xyz'[up]}")
    return meshutil.normalize(m.vertices, height, up), m.triangles


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("glb", help="<n>_textured.glb from gen_textured_for_color.py")
    ap.add_argument("--geometry", required=True,
                    help="<n>_geometry.3mf from the SAME Tripo model task")
    ap.add_argument("-o", "--output", required=True, help="output 3MF")
    ap.add_argument("--palette", default=None,
                    help='comma-separated hex, e.g. "#1B3C9E,#B81E1E,#D9A128"')
    ap.add_argument("-n", "--n-colors", type=int, default=5,
                    help="k-means colour count when --palette is omitted (default 5)")
    ap.add_argument("--height", type=float, default=120.0,
                    help="target Z extent in mm (default 120)")
    ap.add_argument("--fit-sample", type=int, default=40000,
                    help="vertices sampled for k-means (default 40000)")
    ap.add_argument("--color-space", default="rgb", choices=["rgb", "lab"])
    ap.add_argument("--luma-weight", type=float, default=1.0,
                    help="Lab L scale factor; 0.35 lets hue/chroma decide")
    ap.add_argument("--dark-below", type=float, default=None,
                    help="Lab L floor: below it, force the darkest slot "
                         "(requires --color-space lab)")
    ap.add_argument("--black-chroma", type=float, default=0.0,
                    help="bar the darkest slot above this chroma; 8 is the "
                         "standard fix for shadows going black")
    ap.add_argument("--open", dest="open_specs", action="append", default=[],
                    metavar='"#HEX=N"',
                    help="morphological opening: delete bands of that colour "
                         "thinner than 2N faces (repeatable)")
    ap.add_argument("--floor-color", default=None,
                    help="force the bottom band to this hex")
    ap.add_argument("--floor-frac", type=float, default=0.05,
                    help="height fraction treated as floor (default 0.05)")
    ap.add_argument("--encoding", default="colorgroup",
                    choices=["colorgroup", "basematerials"])
    ap.add_argument("--obj", action="store_true",
                    help="also write OBJ+MTL (recommended, always)")
    ap.add_argument("--up-axis", default="auto", choices=["auto", "x", "y", "z"])
    ap.add_argument("--geometry-up-axis", default="auto",
                    choices=["auto", "x", "y", "z"])
    ap.add_argument("--texture-filter", default="bilinear",
                    choices=["bilinear", "nearest"],
                    help="nearest slightly reduces seam fringing")
    ap.add_argument("--histogram", action="store_true",
                    help="print the Lab L histogram used to pick --dark-below")
    ap.add_argument("--preview", action="store_true",
                    help=argparse.SUPPRESS)
    a = ap.parse_args(argv)

    glb_path, geo_path = Path(a.glb), Path(a.geometry)
    for p in (glb_path, geo_path):
        if not p.exists():
            sys.exit(f"no such file: {p}")
    out = Path(a.output)
    ensure_dir(out.parent)

    if a.preview:
        print("\n  !! --preview is not a verification tool. Point-splat "
              "rendering fakes speckle that is not in the model.\n"
              "     Use: python3 scripts/render_3mf.py "
              f"{out} -o {out.with_name(out.stem.replace('_colored','') + '_views.png')}\n")

    print(f"colorize_3mf: {glb_path.name} + {geo_path.name}")

    # -- 1-2. colour source -------------------------------------------------
    cverts, vcol = load_color_source(glb_path, a.height, a.up_axis,
                                     a.texture_filter)

    # -- palette ------------------------------------------------------------
    if a.palette:
        palette = np.array(parse_palette(a.palette), dtype=np.uint8)
    else:
        print(f"  fitting {a.n_colors} colours with k-means "
              f"(seed only -- clean them up by eye)")
        palette = kmeans_palette(vcol, a.n_colors, a.fit_sample)
        print("  suggested --palette \""
              + ",".join(hex_of(c) for c in palette) + "\"")
    palette_hex = [hex_of(c) for c in palette]
    print(describe_palette(palette))

    if a.histogram:
        print(histogram_L(vcol))

    # -- 3. geometry --------------------------------------------------------
    gverts, gfaces = load_geometry(geo_path, a.height, a.geometry_up_axis)

    # -- 4. transfer --------------------------------------------------------
    tree = cKDTree(cverts)
    dist, idx = tree.query(gverts, k=1, workers=-1)
    print(f"  colour transfer: mean {dist.mean():.4f} mm, max {dist.max():.4f} mm")
    if dist.mean() > 0.5:
        print("  !! large transfer error -- the two meshes are NOT in the same\n"
              "     frame. Did both files come from the same Tripo model task?\n"
              "     Try --up-axis / --geometry-up-axis explicitly.")
    gcol = vcol[idx]

    # -- 5. quantise --------------------------------------------------------
    vlabels = quantize(gcol, palette,
                       space=a.color_space, luma_weight=a.luma_weight,
                       black_chroma=a.black_chroma, dark_below=a.dark_below)

    # -- 6. majority vote ---------------------------------------------------
    flabels = meshutil.majority_vote(vlabels[gfaces])

    # -- 6b. opening --------------------------------------------------------
    opens = parse_open(a.open_specs)
    if opens:
        adj = meshutil.face_adjacency(gfaces)
        for rgb, radius in opens:
            d = np.linalg.norm(palette.astype(float) - np.array(rgb, float), axis=1)
            slot = int(np.argmin(d))
            before = meshutil.label_components(flabels, slot, adj, len(gfaces))
            flabels = meshutil.morphological_open(flabels, slot, radius, adj,
                                                  len(gfaces))
            after = meshutil.label_components(flabels, slot, adj, len(gfaces))
            print(f"  --open {hex_of(palette[slot])}={radius}: components "
                  f"{len(before)} -> {len(after)}, "
                  f"tiny(<20 faces) {int((before<20).sum())} -> "
                  f"{int((after<20).sum())}")

    # -- 6c. floor ----------------------------------------------------------
    if a.floor_color:
        rgb = np.array(parse_hex(a.floor_color), dtype=float)
        d = np.linalg.norm(palette.astype(float) - rgb, axis=1)
        slot = int(np.argmin(d))
        cz = meshutil.face_centroids(gverts, gfaces)[:, 2]
        band = cz < (a.floor_frac * a.height)
        flabels[band] = slot
        print(f"  --floor-color {hex_of(palette[slot])}: "
              f"{100.0*band.mean():.1f}% of faces forced")

    # -- report -------------------------------------------------------------
    areas = meshutil.face_areas(gverts, gfaces)
    pct_f = meshutil.face_distribution(flabels, len(palette))
    pct_a = meshutil.face_distribution(flabels, len(palette), areas)
    print("\n  face distribution (by face count / by area):")
    for i, hx in enumerate(palette_hex):
        print(f"    {hx}   {pct_f[i]:6.2f}%  /  {pct_a[i]:6.2f}%")

    # -- 7. write -----------------------------------------------------------
    mesh3mf.write_colorgroup_3mf(out, gverts, gfaces, flabels, palette_hex,
                                 encoding=a.encoding, name=out.stem)
    print(f"\n  -> {out}")
    if a.encoding == "basematerials":
        print("  !! basematerials shows NO colour in Bambu Studio.")

    if a.obj:
        o, m = mesh3mf.write_obj_mtl(out.with_suffix(".obj"), gverts, gfaces,
                                     flabels, palette_hex, name=out.stem)
        print(f"  -> {o}\n  -> {m}")
    else:
        print("  !! no --obj. OBJ+MTL imports more crisply in Bambu; pass --obj.")

    rep = meshutil.topology_report(gverts, gfaces)
    ext = gverts.max(axis=0) - gverts.min(axis=0)
    print(f"\n  {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm, "
          f"{len(gfaces):,} faces, watertight={rep['is_watertight']}, "
          f"bodies={rep['body_count']}, open_edges={rep['open_edges']}")

    views = out.with_name(out.stem.replace("_colored", "") + "_views.png")
    print("\nnext (mandatory):")
    print(f"  python3 scripts/render_3mf.py {out} -o {views}")
    print(f"  python3 scripts/verify_3mf.py {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
