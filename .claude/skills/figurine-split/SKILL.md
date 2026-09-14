---
name: figurine-split
description: Stage 6 of the figurine pipeline - split an already-painted 3MF into semantic parts so no single part needs more filaments than the printer has slots, carrying the existing paint over face-by-face. Use when a coloured model needs more colours than the printer supports, or when asked to split a figurine into head and body for printing. Not a colouring tool.
---

# Splitting a painted model to fit a slot budget

For a model that is **already coloured and hand-cleaned** but needs, say, 5
filaments on a 4-slot printer. Splitting into semantic parts means no single
part needs the whole palette -- and the paint carries over face-by-face, so
**nothing is repainted**.

**This is not a colouring tool.** If the model isn't coloured yet, go to the
`figurine-colorize` skill. If you want fewer colours by merging similar ones,
that's a palette change -- re-run `colorize_3mf.py` with a smaller `--palette`
instead of splitting.

## Why it works at all

Three measured facts (EXP-021):

1. Bambu stores `paint_color` as a **per-triangle attribute on the unmodified
   mesh** -- attribute count == face count, vertex count unchanged. Colour is
   just an array indexed by face.
2. Tripo `mesh_segmentation` is a **lossless partition, not a resample** --
   face count -0.03%, vertex count *rises* (boundary vertices duplicated into
   both parts), and 99.90% of part vertices land within 1e-6 of an original.
3. Therefore a centroid KDTree from part faces back to source faces transfers
   paint at **0.000 mm**.

~97% of faces inherit verbatim. The remaining ~3% is new interior cap geometry,
which takes its nearest neighbour's code and is never visible.

## Convert bare output to a real Bambu project FIRST

**The input must be a real Bambu project, not a bare 3MF.**

Stage 4 output is bare: its mesh and its `<build>` items live in the same
`3D/3dmodel.model`. The splitter clones the source project and swaps the new
mesh into `obj_entry` -- on a real project that's `3D/Objects/object_1.model`,
with the `<build>` items safely separate in `3D/3dmodel.model`. On a bare 3MF,
`obj_entry` **is** the build-bearing file; it gets replaced by a mesh with an
empty `<build/>`, and Bambu opens the result on a blank plate with "no geometry
data".

```bash
python3 scripts/colorgroup_to_painted.py <colored>.3mf -o <colored>_painted.3mf
```

The mesh is copied verbatim; only the colour encoding and the project shell
change. Flags: `-o` (required), `--template`, `--name`.

The splitter hard-stops on bare input and prints this command rather than
producing the broken file. **Two parts shipped blank before it did.** What let
them through review: the mesh really is in the file, so every triangle-level
check passes -- face counts, watertightness, filament inventory, even a render
made by re-parsing the output. Only a slicer notices. `trimesh.load()` also
notices (`KeyError: 'world'`, because it walks the build graph and finds nothing
placed) -- **that error is the tell, not a quirk of trimesh, and must never be
waved away.**

## Two passes

```bash
# pass 1 -- segment, close, and report what came back
python3 scripts/split_painted_3mf.py projects/$NAME/models/<painted>.3mf \
    -o projects/$NAME/models/split

# pass 2 -- group the parts and write them out
python3 scripts/split_painted_3mf.py projects/$NAME/models/<painted>.3mf \
    -o projects/$NAME/models/split \
    --group HEAD=0 --group BODY=1,2,3 --sweep HEAD=1C --sweep BODY=4
```

Pass 1 prints each part's face count, **z-range**, cap faces invented, and
filament inventory so **you** choose the grouping. Every Tripo step is cached in
the output dir, so **pass 2 is free**.

### Identify the parts before grouping

Parts are indexed largest-first, so `part_0` is *usually* the head-and-hair mass
-- **but check rather than assume**. On one model `part_0` was the body and
`part_1` the head, with a flag and staff coming back as their own parts. The
z-ranges pass 1 prints tell you immediately which blob is the head. Guessing
from face count alone will get it wrong.

### `--sweep` is effectively mandatory

`--sweep NAME=code` reassigns stray paint codes inside a group to their nearest
neighbour. **You almost always need it**: segmentation boundaries drag a little
of the neighbour's colour across (5,810 black hair faces once landed on a body).
Without sweeping, the part still demands that filament for 1% of its faces and
**the whole exercise fails**. Sweep anything the pass-1 inventory shows at a
fraction of a percent.

### Output shape

`--single-file` writes **one** 3MF holding every group as its own object, laid
out side by side on the plate and each sitting on z=0, instead of one file per
group. Bambu project settings (filament palette included) carry over either way.
Use it when the client wants one file to pass around; use separate files when
they'll print parts on different days with different spools loaded.

Separate files keep the source coordinate frame, so loading all of them
reassembles the model exactly.

### Flags

`-o/--out` (required), `--granularity {simple,balanced,detailed}` (default
`simple`), `--group NAME=idx,idx` (repeatable), `--sweep NAME=code`
(repeatable), `--remap OLD=NEW` (repeatable), `--drop-detached MM`,
`--single-file`.

## Choosing the split

Find a grouping where **every group is within the slot budget**. A union of 5
colours across two parts is fine -- what matters is that no *single* part
exceeds the slot count. For a figurine the natural line is **head/hair vs
everything else**: hair is one huge single-colour blob and the garments are
another cluster.

**The split does not always reduce the count -- say so when it doesn't.** It
works when a colour is concentrated in one mass. On a model whose
red/gold/black/blue/skin were spread across robe, flag and staff, the head came
down to 4 but the body stayed at 5, and no regrouping fixed it (flag and staff
each needed 5 on their own). When that happens, the honest answer is that the
model needs a **palette change** instead: merge two near-identical filaments and
re-colorize.

Corollary, learned the hard way: **a split only pays off if a HALF drops below
the slot count.** Build the groups and measure before declaring a split either
necessary or unusable.

**Do not reach for a horizontal cut plane.** On one model every plane left 5
colours on one side, because the hair hung to waist height. The split has to be
**semantic**.

## Closing the parts -- `quick_cap`, not PyMeshFix

Segmented parts come back as **open surface patches**. The script closes them
with Tripo v3 `/mesh/complete` in `completion_mode: quick_cap` ("seal open
boundaries without AI generation").

Measured against local PyMeshFix on the same four parts:

| part | `quick_cap` | PyMeshFix |
|---|---|---|
| head 900k | watertight, **0.0007 mm** drift | watertight, 0.0002 mm |
| skirt 496k | watertight, **0.0037 mm** | watertight, 0.0117 mm |
| torso 66k | watertight, **0.0016 mm** | **5.6 mm -- deleted 8,371 faces** |
| hem 19k | watertight, **0.029 mm** | **7.5 mm** |

PyMeshFix competes only on big parts and **mangles small ones**. Keep it as a
fallback only.

**Never use `ai_completion`** (EXP-018): it resamples the entire surface and
still doesn't close the parts.

## The rank-matching trap

Paint codes are **slot indices, not colours**. Do **not** guess which code is
which colour by matching face-area percentages against whatever palette you used
at colorize time -- **the client will have repainted.** On one model they had
swapped gold for cream and moved regions around; rank-matching rendered the
lehenga gold and the face pink, and it looked plausible enough to nearly ship.

The script reads the truth out of the file:

```python
cfg = json.loads(z.read("Metadata/project_settings.config"))
cfg["filament_colour"]   # ['#1A1611', '#BE2F4E', '#EDA468', '#F792A5', '#FDFEF2']
```

Codes map monotonically to slots: `4`, `8`, `0C`, `1C`, `2C` -> slots 1..5.

**Keep the codes and the palette exactly as they are** when writing the parts.
Remapping to "compact" a part down to slots 1-4 risks silently swapping colours
for zero benefit -- the slicer only consumes the filaments actually referenced.
Each part simply leaves one slot unused. `--remap` exists but is rarely wanted.

## Two mapping bugs that will bite you

Both produce output that looks superficially fine:

- **`scene.geometry` returns parts in *local* frames.** The node transforms must
  be applied, or every part sits at the origin and the colour match is nonsense.
- **Compute the part-space -> mm affine once, globally.** Per-part centring
  re-scales each part to the full model; the tell is every part reporting the
  whole z-range and a ~17 mm match error.

**The health check is the match error. It must read 0.000 mm mean and max.**
Anything else means the alignment is wrong -- stop and fix it rather than
accepting a fuzzy colour transfer. The script prints it; read it.

## Never write to the client's painted file

Work on a copy. The script hashes the source before and after and prints both,
because that file contains hand-cleanup that cannot be regenerated. **Say so in
the handoff.**

## Handoff additions for splits

On top of the standard checklist in `figurine-colorize`:

- [ ] cap faces invented, and that they're interior
- [ ] stray faces swept, and from which colour
- [ ] source md5 unchanged
- [ ] any part with `bodies > 1`

On `bodies > 1`: merged groups have one shell per member. They abut on their
shared cut curve and slice as one mass, but Bambu will display them as separate
parts. **This is expected -- say it rather than treating it as a defect.**

Then run `python3 scripts/verify_3mf.py <split>/*.3mf` on every output.
