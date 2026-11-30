#!/usr/bin/env python3
"""Stage 4 alternative -- block colouring: one flat colour per geometric part.

    python3 scripts/segment_paint_3mf.py projects/$NAME/models/<n>_textured.glb \\
      --geometry projects/$NAME/models/<n>_geometry.3mf \\
      -o projects/$NAME/models/seg/<n>_blockcolor.3mf \\
      --palette "#2C8B85,#DDA070,#1A1A1A,#F0EFEA" --height 150 \\
      --granularity detailed --mixed-frac 0.95 --black-chroma 8 \\
      --color-space lab --luma-weight 0.35 --obj

Makes the colour decision once per Tripo segment instead of once per vertex.
Major forms come out as clean flat blocks with boundaries on real geometric
seams; texture-scale detail is deliberately discarded.

COSTS 40 CREDITS for one mesh_segmentation call (~50 s), cached in seg_cache/
so re-runs with different palettes are free.

TRY THE FREE KNOB FIRST.  Measured on the same model, colorize_3mf.py
--black-chroma 8 alone reached 5.4% black / 10.4% white; this tool's hybrid
mode reached 5.3% / 10.1%.  If the complaint is just "the shadows went black",
do not pay for segmentation.

THE LIMIT, STATE IT UP FRONT: strict block (--mixed-frac 0) drops any feature
that has no geometry of its own.  On one model the segmentation gave separate
parts for glasses, ears, nose, eyebrows and each shoe -- but the whole cranium
and face came back as ONE part with the hair fused in, so flat-filling put the
hair, moustache and brows at skin colour.  No per-part override rescues that:
the hair is not a part.  Only the per-vertex fallback (hybrid) gets it back.
The same goes for logos, flag text and printed graphics -- those are texture,
not geometry.  Say so in the handoff rather than shipping a bald figurine.

NEVER call mesh_completion / quick_cap here.  Nothing is ever split: the
segmentation is used only as a FACE LABEL MAP onto the original mesh, which is
never modified.  There is nothing to close and nothing to recombine.  That call
belongs to Stage 6 and would waste 30 credits.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

import align
import glbread
import glbwrite
import mesh3mf
import meshutil
from _common import ensure_dir, hex_of, parse_hex, parse_palette
from colorspace import describe_palette
from quantize import quantize
from tripo import TaskStore, Tripo, model_url

DISTINCT = [
    "#E6194B", "#3CB44B", "#FFE119", "#4363D8", "#F58231", "#911EB4",
    "#46F0F0", "#F032E6", "#BCF60C", "#FABEBE", "#008080", "#E6BEFF",
    "#9A6324", "#FFFAC8", "#800000", "#AAFFC3", "#808000", "#FFD8B1",
    "#000075", "#808080", "#FF6F61", "#6B5B95", "#88B04B", "#F7CAC9",
]


SEG_MODELS = ("v1.0-20250506", "v2.0-20260430")


def segment_mesh(verts, faces, cache_dir: Path, granularity: str,
                 seg_model: str = SEG_MODELS[0]):
    """One Tripo mesh_segmentation call, cached on disk.

    `seg_model` is pinned explicitly (Tripo `/v3/mesh/segment` field "model"):
    v1.0-20250506 is geometric and the API default; v2.0-20260430 is the beta
    semantic model.  The v1 cache file keeps its old name so earlier paid
    results are still found.
    """
    cache_dir.mkdir(parents=True, exist_ok=True)
    suffix = "" if seg_model == SEG_MODELS[0] else "_v2"
    seg_glb = cache_dir / f"segmented_{granularity}{suffix}.glb"
    if seg_glb.exists() and seg_glb.stat().st_size > 0:
        print(f"  = cached segmentation: {seg_glb.name} (free)")
        return seg_glb

    print("  segmenting: 40 credits, ~50 s")
    src_glb = cache_dir / "for_segmentation.glb"
    glbwrite.write_glb(src_glb, verts, faces)

    store = TaskStore(cache_dir / "seg_tasks.json")
    t = Tripo(store=store)
    token = t.upload(src_glb)
    data = t.run_v3("mesh/segment", {
        "input": token,
        "model": seg_model,
        "segmentation_granularity": granularity,
        "split_by_connectivity": True,
    }, key=f"segment_{granularity}{suffix}")
    t.download(model_url(data), seg_glb)
    return seg_glb


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("glb", help="<n>_textured.glb (colour source)")
    ap.add_argument("--geometry", required=True, help="<n>_geometry.3mf")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--palette", required=True)
    ap.add_argument("--height", type=float, required=True)
    ap.add_argument("--granularity", default="detailed",
                    choices=["simple", "balanced", "detailed"])
    ap.add_argument("--seg-model", default=SEG_MODELS[0], choices=SEG_MODELS,
                    help="Tripo segmentation model, pinned explicitly "
                         "(v1 geometric = API default; v2 semantic beta)")
    ap.add_argument("--mixed-frac", type=float, default=0.70,
                    help="flatten a part only if it is at least this "
                         "homogeneous; 0 = strict block, 0.95 = hybrid "
                         "(default 0.70)")
    ap.add_argument("--black-chroma", type=float, default=0.0)
    ap.add_argument("--color-space", default="rgb", choices=["rgb", "lab"])
    ap.add_argument("--luma-weight", type=float, default=1.0)
    ap.add_argument("--dark-below", type=float, default=None)
    ap.add_argument("--part", dest="part_overrides", action="append", default=[],
                    metavar="IDX=#HEX",
                    help="force a part to a colour; runs last and beats "
                         "everything (repeatable)")
    ap.add_argument("--parts-map", default=None,
                    help="also write a 3MF with one distinct colour per part, "
                         "plus an index table, for hand-painting")
    ap.add_argument("--cache", default=None, help="segmentation cache dir")
    ap.add_argument("--obj", action="store_true")
    ap.add_argument("--encoding", default="colorgroup",
                    choices=["colorgroup", "basematerials"])
    ap.add_argument("--up-axis", default="auto", choices=["auto", "x", "y", "z"])
    ap.add_argument("--geometry-up-axis", default="auto",
                    choices=["auto", "x", "y", "z"])
    a = ap.parse_args(argv)

    glb_path, geo_path = Path(a.glb), Path(a.geometry)
    for p in (glb_path, geo_path):
        if not p.exists():
            sys.exit(f"no such file: {p}")
    out = Path(a.output)
    ensure_dir(out.parent)
    cache = Path(a.cache) if a.cache else out.parent / "seg_cache"

    print(f"segment_paint_3mf: {glb_path.name} + {geo_path.name}")
    if a.color_space == "rgb":
        print("  !! this tool defaults to RGB, where grey hair is nearer teal "
              "than white.\n     Pass --color-space lab --luma-weight 0.35 or "
              "brows and moustache go teal even in hybrid mode.")

    # -- colour source and geometry, identically normalised -----------------
    cverts, vcol = glbread.load_colored(glb_path)
    up = meshutil.resolve_up(cverts, a.up_axis)
    cverts = meshutil.normalize(cverts, a.height, up)

    tm = mesh3mf.read_3mf(geo_path)
    gm = tm.mesh
    gup = meshutil.resolve_up(gm.vertices, a.geometry_up_axis)
    gverts = meshutil.normalize(gm.vertices, a.height, gup)
    gfaces = gm.triangles
    print(f"  geometry: {len(gverts):,} vertices, {len(gfaces):,} faces")

    tree = cKDTree(cverts)
    dist, idx = tree.query(gverts, k=1, workers=-1)
    print(f"  colour transfer: mean {dist.mean():.4f} mm, max {dist.max():.4f} mm")
    gcol = vcol[idx]

    palette = np.array(parse_palette(a.palette), dtype=np.uint8)
    palette_hex = [hex_of(c) for c in palette]
    print(describe_palette(palette))

    # -- per-vertex baseline (also the hybrid fallback) ---------------------
    vlabels = quantize(gcol, palette, space=a.color_space,
                       luma_weight=a.luma_weight,
                       black_chroma=a.black_chroma, dark_below=a.dark_below)
    baseline = meshutil.majority_vote(vlabels[gfaces])

    # -- segmentation -------------------------------------------------------
    seg_glb = segment_mesh(gverts, gfaces, cache, a.granularity, a.seg_model)
    parts = glbread.load_parts(seg_glb)
    print(f"  {len(parts)} part(s)")

    all_pv = np.vstack([p[1] for p in parts])
    xform, stats = align.make_transform(gverts, all_pv)

    part_centroids = []
    for _nm, pv, pf in parts:
        pv_mm = xform(pv)
        part_centroids.append(meshutil.face_centroids(pv_mm, pf)
                              if len(pf) else np.zeros((0, 3)))
    part_centroids = [c for c in part_centroids if len(c)]

    gcent = meshutil.face_centroids(gverts, gfaces)
    tol = max(0.5, 3.0 * stats["mean_mm"] + 1e-6)
    plabels, unclaimed = align.label_faces_from_parts(gcent, part_centroids, tol)

    # -- flatten homogeneous parts -----------------------------------------
    areas = meshutil.face_areas(gverts, gfaces)
    flabels = baseline.copy()
    n_parts = len(part_centroids)
    rows = []
    flattened = 0
    for pi in range(n_parts):
        sel = plabels == pi
        if not sel.any():
            continue
        w = np.zeros(len(palette))
        np.add.at(w, baseline[sel], areas[sel])
        dom = int(np.argmax(w))
        frac = float(w[dom] / max(w.sum(), 1e-12))
        z = gverts[gfaces[sel]][:, :, 2]
        rows.append((pi, int(sel.sum()), frac, dom,
                     float(z.min()), float(z.max())))
        if frac >= a.mixed_frac:
            flabels[sel] = dom
            flattened += 1

    print(f"\n  parts (index, faces, homogeneity, dominant, z-range mm):")
    for pi, nf, frac, dom, z0, z1 in rows:
        mark = "flat" if frac >= a.mixed_frac else "per-vertex"
        print(f"    {pi:3d}  {nf:8,}  {100*frac:5.1f}%  "
              f"{palette_hex[dom]}  z {z0:6.1f}-{z1:6.1f}  {mark}")
    print(f"  flattened {flattened}/{n_parts} parts "
          f"(--mixed-frac {a.mixed_frac:g})")

    # -- parts map ----------------------------------------------------------
    if a.parts_map:
        pm_palette = [DISTINCT[i % len(DISTINCT)] for i in range(n_parts)]
        mesh3mf.write_colorgroup_3mf(a.parts_map, gverts, gfaces,
                                     np.clip(plabels, 0, n_parts - 1),
                                     pm_palette, name="parts_map")
        print(f"  -> {a.parts_map}  (render it, read the indices, then "
              f"--part IDX=#HEX)")

    # -- overrides (last, and they beat everything) -------------------------
    for spec in a.part_overrides:
        if "=" not in spec:
            sys.exit(f'--part needs IDX=#HEX, got {spec!r}')
        k, _, hx = spec.partition("=")
        rgb = parse_hex(hx)
        hx_norm = hex_of(rgb)
        if hx_norm not in palette_hex:
            palette_hex.append(hx_norm)
            palette = np.vstack([palette, np.array(rgb, dtype=np.uint8)])
            print(f"  --part {k}: {hx_norm} is not in the palette -- appended "
                  f"as slot {len(palette_hex)} (watch the filament count)")
        slot = palette_hex.index(hx_norm)
        sel = plabels == int(k)
        flabels[sel] = slot
        print(f"  --part {k}={hx_norm}: {int(sel.sum()):,} faces forced")

    # -- report -------------------------------------------------------------
    differ = float((flabels != baseline).mean())
    print(f"\n  {100*differ:.1f}% of faces differ from the per-vertex result")
    if differ < 0.001 and unclaimed > 0.5:
        print("  !! ~0% differ AND most faces unclaimed: the segmentation was "
              "not applied.\n     This output is the per-vertex result. Fix "
              "the alignment before shipping it as block colour.")

    pct_f = meshutil.face_distribution(flabels, len(palette_hex))
    pct_a = meshutil.face_distribution(flabels, len(palette_hex), areas)
    print("\n  face distribution (count / area):")
    for i, hx in enumerate(palette_hex):
        print(f"    {hx}   {pct_f[i]:6.2f}%  /  {pct_a[i]:6.2f}%")

    mesh3mf.write_colorgroup_3mf(out, gverts, gfaces, flabels, palette_hex,
                                 encoding=a.encoding, name=out.stem)
    print(f"\n  -> {out}")
    if a.obj:
        o, m = mesh3mf.write_obj_mtl(out.with_suffix(".obj"), gverts, gfaces,
                                     flabels, palette_hex, name=out.stem)
        print(f"  -> {o}\n  -> {m}")

    views = out.with_name(out.stem + "_views.png")
    print("\nnext (mandatory):")
    print(f"  python3 scripts/render_3mf.py {out} -o {views}")
    print(f"  python3 scripts/verify_3mf.py {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
