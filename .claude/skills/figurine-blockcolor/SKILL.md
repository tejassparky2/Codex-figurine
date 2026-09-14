---
name: figurine-blockcolor
description: Stage 4 alternative for the figurine pipeline - colour a model with one flat colour per geometric part (Tripo mesh segmentation) instead of per vertex. Use when asked for flat colour blocks, clean geometric seams, or when per-vertex colouring leaves shading bleed you cannot tune out. Costs 40 credits; try figurine-colorize --black-chroma 8 first.
---

# Block colouring -- one flat colour per geometric part

Makes the colour decision **once per Tripo segment** instead of once per vertex.
Major forms (cap, shirt, legs, glasses, shoes) come out as clean flat blocks
with boundaries on real geometric seams. Texture-scale detail is deliberately
discarded.

Requires the Stage 3 coloured-path output (`_textured.glb` + `_geometry.3mf`).

## Try the free knob first

Costs one `mesh_segmentation` call: **40 credits, ~50 s**, cached in
`seg_cache/` so re-runs with different palettes are free.

Measured on the same model:

| | black | white |
|---|---|---|
| `colorize_3mf.py --black-chroma 8` (free) | 5.4% | 10.4% |
| block-colour hybrid (40 credits) | 5.3% | 10.1% |

**If the complaint is just "the shadows went black", do not pay for
segmentation** (EXP-022). Come here when you specifically want flat, geometric
colour blocks for their own sake, or when boundary crispness matters more than
fine detail.

## Hybrid mode -- usually what you want

```bash
python3 scripts/segment_paint_3mf.py projects/$NAME/models/<n>_textured.glb \
  --geometry projects/$NAME/models/<n>_geometry.3mf \
  -o projects/$NAME/models/seg/<n>_blockcolor.3mf \
  --palette "#2C8B85,#DDA070,#1A1A1A,#F0EFEA" --height 150 \
  --granularity detailed --mixed-frac 0.95 --black-chroma 8 \
  --color-space lab --luma-weight 0.35 --obj
```

Flattens only parts that are >= 95% homogeneous; inside the rest it snaps
per-vertex with black chroma-gated. Keeps hair and brows *and* kills the bleed.

**Strict block** is `--mixed-frac 0`: every part one flat colour, maximum
flatness, no per-vertex anywhere.

Measured on one 150 mm, 4-filament, 19-part model:

| | black | white | teal | skin |
|---|---|---|---|---|
| per-vertex `colorize_3mf` | **14.6%** | 8.5% | 50.1% | 26.8% |
| strict block | 3.9% | **2.5%** | 60.5% | 33.1% |
| **hybrid** | **5.3%** | **10.1%** | 57.5% | 27.1% |

Black at 14.6% was mostly shading bleed, not glasses. Strict block killed it --
and took the hair with it. Hybrid gets both.

## The limit you must state up front

**Strict block drops any feature that has no geometry of its own.**

On one model the segmentation gave separate parts for glasses, ears, nose,
eyebrows and each shoe -- but the whole cranium and face came back as **one part
with the hair fused in**. Flat-filling put white at 2.5%, all of it at collar
height; the hair, moustache and brows went skin-coloured. (Measured, not
guessed: white faces sat only at z/H 0.5-0.8.)

No per-part override rescues this -- the hair is not a part. Only the per-vertex
fallback (hybrid) gets it back. The same applies to logos, flag text and printed
graphics: those are texture, not geometry. **Say so in the handoff rather than
shipping a bald figurine.**

## Hand-painting from a parts map

```bash
  --parts-map projects/$NAME/models/seg/<n>_parts_map.3mf
```

Writes a 3MF with one distinct colour per part, and prints an index /
face-count / homogeneity / z-range table. Render it with `render_3mf.py`, read
the indices, then force any part:

```bash
  --part 10=#F0EFEA --part 6=#1A1A1A
```

Overrides run last and beat everything. A colour not already in the palette is
**appended as a new slot** -- watch the filament count; the script warns when it
does this.

## Traps

- **Tripo returns parts renormalised into a unit box**, while your mesh is in
  mm, usually with a different up axis. Map back with **one global affine**;
  per-part transforms would inflate each part. Skip the mapping and every part
  collapses near the origin, the label map degenerates, and the tool **silently
  emits exactly the per-vertex result.** Tell-tale: `100.00% unclaimed ->
  nearest neighbour` and `0.0% of faces differ`. A healthy run reports well
  under 0.1% unclaimed and a match error of ~0.000 mm. The script searches all
  24 axis-aligned orientations and prints the error, so a wrong guess cannot
  pass silently -- but **read that line**.
- **Still pass `--color-space lab --luma-weight 0.35`.** This tool defaults to
  RGB, where grey hair is nearer teal than white; without it, brows and
  moustache go teal even in hybrid mode. The script warns if you forget.
- **`--granularity detailed`.** (An older finding that the API exposes no
  granularity control is **obsolete** -- that was the v2 API; v3
  `/mesh/segment` takes `segmentation_granularity`.)
- **Never call `mesh_completion` / `quick_cap` here.** Nothing is ever split:
  the segmentation is used only as a *face label map* onto the original mesh,
  which is never modified. There is nothing to close and nothing to recombine.
  That call belongs to Stage 6 and would waste 30 credits.

## Flags

`--geometry` (required), `-o` (required), `--palette` (required), `--height`
(required), `--granularity {simple,balanced,detailed}` (default `detailed`),
`--mixed-frac` (default 0.70), `--black-chroma`, `--color-space`,
`--luma-weight`, `--dark-below`, `--part IDX=#HEX` (repeatable), `--parts-map`,
`--cache`, `--obj`, `--encoding`, `--up-axis` / `--geometry-up-axis`.

## Then verify, always

```bash
python3 scripts/render_3mf.py <out>.3mf -o <out>_views.png
python3 scripts/verify_3mf.py <out>.3mf
```

See the `figurine-colorize` skill for the full Stage 5 discipline and the
handoff checklist -- including the rule that any feature this pass dropped must
be disclosed explicitly.
