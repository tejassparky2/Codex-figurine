# livetest — first live end-to-end run (13 Sep 2026)

Subject `input1` (client photo, dropped into `input/`). Also carries a
synthetic `client_photo` from the fallback generator — ignore it; it was
generated in the second before the real photo landed.

**This was the first run of the pipeline against the live fal.ai and Tripo
APIs.** Every call succeeded. See "What this run proved" below.

## Approved render

`approved/input1_v2.png` — Option 2 on the `input1` page of `review.pdf`.

## Palette — FINAL (k-means seeded, Lab-L preflight passed)

    #1E1611   L= 8.0   hair, darkest
    #6B4030   L=31.8   hair mid / ombré tips      gap 23.8
    #96685C   L=48.5   shadow tone (skin + saree) gap 16.7
    #B594C4   L=65.7   lavender saree             gap 17.2
    #E8A878   L=73.9   skin                       gap  8.2

**Largest L gap 23.8 — under the ~24 the spec says never bled.** Seeded by
k-means over `approved/input1_v2.png` (white background dropped, 60k sample,
k=5), then cleaned up by eye per §5.1 because raw cluster means come back
shading-averaged and muddy.

The `#96685C` slot is the whole point: without a tone at L≈48 the gap from hair
to saree is 37.7, and shadowed skin has nowhere nearer to land than the brown.
See EXP-027. Two earlier palettes are kept below as the evidence trail.

## Exact commands

    python scripts\live_test.py --stage 12 --slug livetest
    # human approval: copy renders_fixed\input1_v2.png -> approved\
    python scripts\live_test.py --stage 3456 --slug livetest

Stage 4 final (free, local -- this is the shipped command):

    python scripts\colorize_3mf.py models\input1_v2_textured.glb ^
        --geometry models\input1_v2_geometry.3mf ^
        -o models\input1_v2_colored_final.3mf ^
        --palette "#1E1611,#6B4030,#96685C,#B594C4,#E8A878" ^
        --height 120 --obj --black-chroma 8 --color-space lab --luma-weight 0.35 ^
        --open "#E8A878=6"
    python scripts\render_3mf.py models\input1_v2_colored_final.3mf -o models\input1_v2_final_views.png
    python scripts\verify_3mf.py models\input1_v2_colored_final.3mf

Stage 6 prerequisite bridge (free, gist SS7.2 -- required before any split):

    python scripts\colorgroup_to_painted.py models\input1_v2_colored_final.3mf ^
        -o models\input1_v2_painted.3mf
    python scripts\verify_3mf.py models\input1_v2_painted.3mf

## Deliverable

`models/input1_v2_colored_final.3mf` — 20.92 MB, 49.72 x 54.50 x 120.00 mm,
738,140 vertices / 1,476,348 faces, 5 filaments, verify passed.
`models/input1_v2_painted.3mf` is the same mesh as a Bambu project (paint_color
encoding), the input Stage 6 would take.

Superseded attempts, kept as the evidence trail — **do not ship**:

| file | palette | why superseded |
|---|---|---|
| `input1_v2_colored.3mf` | live_test default | blue saree, hair went to skin (EXP-027) |
| `input1_v2_colored_lav.3mf` | first art-derived | 37.7 L gap; brown bled into facial shadow |
| `input1_v2_colored_p3.3mf` | two lavenders | mid slot swallowed the saree (24.25% vs 0.95%) |
| `input1_v2_colored_p4.3mf` | final, no `--open` | 277 tiny light-rim components remained |

## Deviations from the approved art

1. **Superseded run only** — default palette painted the lavender saree royal
   blue and sent the hair to the skin tone. Fixed by the re-run above.
2. **The gold saree trim has no slot.** The approved art has a gold/cream border;
   the 5-filament budget spends its slots on hair (x2), shadow, saree and skin,
   so the border prints in `#96685C`. Stated per §5.1 rather than silently
   dropped. A 6th slot would recover it.
3. **The entire back of the figure is invented.** The approved render is a
   single front view; Tripo fabricated all back-facing surface (§8). The back of
   the saree has no pallu detail and the hair mass is smooth. Plausible, but it
   is not in the approved art and the client has not seen it.
4. **Light rim removed spatially, not tuned away.** `--open "#E8A878=6"` took the
   skin slot from 317 components to 10, tiny(<20 faces) 277 -> 0, costing 0.44%
   of skin area. Per §5.2 no colour-space knob touches this.
5. Colour transfer itself was exact: **mean 0.0000 mm, max 0.0000 mm**.

## Printer — Snapmaker U1, and what that means

Target printer is a **Snapmaker U1: 4 toolheads, up to 5 colours.** The model is
**exactly 5 filaments**, so it is within budget and **Stage 6 is deliberately NOT
run** — gist SS7 says split only when colours exceed slots. No split credits spent.

**Open question, and it is the biggest one left on this job.** This whole
pipeline is written against **Bambu Studio**, not Snapmaker:

- `mesh3mf.PAINT_CODES` (`4, 8, 0C, 1C, 2C, ...`) is Bambu's slot encoding, and
  is unconfirmed even on Bambu.
- `input1_v2_painted.3mf` carries `Metadata/project_settings.config` in Bambu's
  project layout.
- Snapmaker's slicer is an **OrcaSlicer fork**, and Orca shares the Bambu
  project 3MF lineage, so it will *probably* read both files — but nobody has
  tried it, and "probably" is not a check that has been run.

**Try these in this order, and the third one cannot fail:**

1. `input1_v2_colored_final.3mf` — bare 3MF, `<m:colorgroup>` per-triangle.
2. `input1_v2_painted.3mf` — Bambu project with `paint_color`.
3. `input1_v2_colored_final.obj` + `.mtl` — **slicer-agnostic fallback.** Five
   materials `slot1..slot5` with plain `Kd` values, no vendor encoding at all.
   If 1 and 2 both come in wrong or colourless, this one still carries the
   colour assignment.

If the slicer shows the **wrong filament per region** (rather than no colour),
that is the `PAINT_CODES` table, not the mesh — check it against a project the
Snapmaker slicer saved itself, per CLAUDE.md. It is a few lines to correct.

## Mesh state

`watertight=False, open_edges=6, non_manifold=120, bodies=1`. Per EXP-026 these
are sub-nozzle slivers, auto-repaired on import — not chased.

## Checks actually run

- `scripts/selftest.py` -- 25/25 offline, before the run AND after the
  `verify_3mf.py` patch below.
- `render_3mf.py` -- `models/input1_v2_final_views.png`, 5 views, compared by
  eye against `approved/input1_v2.png`. Never `--preview` (gist SS6.1).
- `verify_3mf.py` -- passed on `input1_v2_colored_final.3mf`: zip order,
  `_rels/.rels`, 1 build item, independent `trimesh.load(process=False)`
  (738,140 verts), 5-filament colorgroup.
- Gist SS6.3 mesh sanity, `process=False`: extents 49.724 x 54.496 x 120.000 mm,
  `body_count=1`, edge valences `{1: 6, 2: 2,214,519}` -- 6 boundary edges, no
  valence >2. Sub-nozzle, not chased (EXP-026). Volume 127,706.7 mm^3.
- `colorgroup_to_painted.py` + `verify_3mf.py` on the painted project: passed,
  5 paint codes `4/8/0C/1C/2C` -> slots 1..5, `filament_colour` written.

**Caveats on what those checks actually mean:**

- **NOT opened in Bambu Studio.** No slicer has seen either file. The
  `mesh3mf.PAINT_CODES` slot mapping is still unconfirmed against a project
  Bambu itself saved.
- **The painted project has had NO independent second opinion.** `trimesh`
  cannot follow the `p:path` component reference into
  `3D/Objects/object_1.model`, so it loads 0 faces. `verify_3mf.py` used to
  print that as `ok`; it now reports it as INCONCLUSIVE -- see EXP-028.

## What this run proved

First live contact for every remote call. All succeeded:

- fal.ai: GPT-Image-2 demo photo, background removal (2/2), pixar render
  (2 variants), proportion-fix pass.
- Tripo: `image_to_model` (`f2811a00-8103-46f1-8027-109276f58b17`),
  `convert_model` (`79b22da7-b147-4762-88ee-d62031d0101f`). ~35 credits.
- **`POST /v2/openapi/upload` works as written** — the one endpoint HANDOFF.md
  flagged as unconfirmable from docs. Multipart field `file`, token accepted.

Task ids are in `models/input1_v2_tasks.json`. **Never delete it.**


---

# ROUND 2 (14 Sep 2026) — eye fix + silver correction

Round 1 shipped, was sliced in Snapmaker Orca, and came back with two faults.
Round 2 fixes both **at the source** rather than in the colour pass.

## Fault 1 — eye whites printed as skin

**Measured on the round-1 model:** light-neutral vertices (L>=85, C<12) were
**301 of 764,645 = 0.039%**, and all sat at height fraction 0.665–0.73 — the
pearl necklace. In the eye band (0.75–0.85) the **maximum L was 76.5**, i.e.
skin. The sclera was not in the model at all.

Tripo's 4096x4096 texture *did* hold white (3,253 texels at L>=85, max L 98.3),
but mapping it showed the white was on the **saree lace and necklace**, not the
eyes. The source render's sclera was only ~269 px in its largest blob — too
small to survive the bake plus a 22x mesh-under-sampling of the texture.

**Therefore no palette or knob could fix it.** A white filament slot would have
painted the lace and pearls and left the eyes exactly as they were. This is the
one class of defect that is NOT in the colour pass (cf. EXP-026) — it is
upstream of it, in Stage 2.

**Fix:** re-render Stage 2 with `-e` forcing large flat cartoon eyes with pure
white matte sclera. Largest sclera blob **269 px -> 403 px**; eye-zone white
1,059 -> 2,520 px. After the rebuild, light-neutral vertices went
**301 -> 6,434 (0.039% -> 0.848%)** and the eyes render white. Confirmed by eye
on a 900x1200 single-angle render, not by the numbers alone.

## Fault 2 — gold border that should have been silver

My round-1 prompt said "golden border". The photo has a **silver/white
embroidered border and a silver necklace**. My error, not the model's.
Corrected in the `-e` text along with the red bindi and sindoor.

## Round 2 palette

    #1E1611   L= 8.0   hair, lashes, pupils   33.47%
    #6B4030   L=31.8   hair reddish tips      21.66%   gap 23.8
    #B594C4   L=65.7   lavender saree         31.31%   gap 33.9
    #E8A878   L=73.9   skin                   10.42%   gap  8.2
    #F2F0EA   L=94.8   sclera + silver border  3.14%   gap 20.9

**Largest gap 33.9, over the ~30 threshold** — accepted deliberately: closing it
needs a mid-tone, and the white slot is worth more than the mid-tone here.
`--black-chroma 8` (63.7% of vertices barred) covers the shadow-to-black case
the gap predicts, and the render shows no bleed.

## Round 2 deliverable

`models/input1_silver_v2_colored.3mf` — 20.52 MB, **45.68 x 52.57 x 120.00 mm**,
730,216 verts / 1,460,536 faces, 5 filaments, verify passed.
**`open_edges=0` — this mesh is fully watertight**, unlike round 1's 6.

Commands:

    python scripts\gen_textured_for_color.py projects\livetestpproved\input1_silver_v2.png projects\livetest\models
    python scripts\colorize_3mf.py models\input1_silver_v2_textured.glb ^
        --geometry models\input1_silver_v2_geometry.3mf ^
        -o models\input1_silver_v2_colored.3mf ^
        --palette "#1E1611,#6B4030,#B594C4,#E8A878,#F2F0EA" ^
        --height 120 --obj --black-chroma 8 --color-space lab --luma-weight 0.35 ^
        --open "#F2F0EA=6"

`--open "#F2F0EA=6"`: components 238 -> 50, tiny(<20 faces) 179 -> 0, white
4.17% -> 3.14%. **The sclera survived** — verified by rendering before and after
and comparing the eye crop, because opening the lightest slot is exactly the
operation that could have deleted it.

## Round 2 remaining deviations

1. **Lips and bindi have no red slot.** The 5 filaments go to hair x2, saree,
   skin and white; red loses. Lips print in the hair-dark tone. In the photo
   they are red. A 6th slot would recover them.
2. **The back is still invented** — the approved render is one front view.
3. **Still not opened in a slicer** for round 2.


---

# ROUND 3 (14 Sep 2026) — black hair, black brows, dark eyes

Round 2 sliced, and the client flagged **brown eyebrows and brown irises**. The
reference figurines have solid black hair, black brows and dark eyes.

## Cause — `--black-chroma 8` did this, and it was right to

`--black-chroma 8` bars every vertex with chroma >= 8 from the darkest slot.
Eyebrows, lashes and irises are **warm** dark brown, so they were barred out of
`#1E1611` by design and fell into `#6B4030`, the hair-tips brown. Round 2 logged
63.7% of vertices barred.

**So the brown slot was the problem, not the setting.** EXP-027 added a brown
because warm-dark hair had nowhere to land; that same brown then captured every
feature that should have been black. The knob and the slot were fighting.

## Fix — drop brown, drop `--black-chroma`, spend the slot on red

    #1E1611   L= 8.0   hair, brows, lashes, irises   51.06%
    #B81E1E   L=39.9   lips, bindi, sindoor           0.27%   gap 31.9
    #B594C4   L=65.7   lavender saree                31.02%   gap 25.8
    #E8A878   L=73.9   skin                          14.38%   gap  8.1
    #F2F0EA   L=94.8   sclera, silver border          3.27%   gap 20.9

With no brown in the palette there is nothing to attract warm darks, so
`--black-chroma` is no longer needed and is **omitted entirely**. Black went
21.66%+33.47% (two slots) -> **51.06% in one**. Largest gap 31.9 predicts shadow
bleed; the render shows none, because the saree is a saturated lavender far from
black — the EXP-022 condition ("saturated dress subjects are naturally immune").

**Red costs almost nothing and buys the whole face back:** 0.27% of faces for
lips, bindi and sindoor, all of which the photo has.

## Hair tips — the follow-on defect, and why the radius went to 12

Removing brown sent the **reddish ombré hair tips to the skin slot**, printing
tan strands through black hair. Nearest-in-Lab is genuinely skin once brown is
gone (a warm L≈40 tip is 16 away from skin under `--luma-weight 0.35`, but ~45
from red).

Fixed spatially, not chromatically:

    --open "#E8A878=12"

| radius | skin components | tiny(<20) | skin % | tips |
|---|---|---|---|---|
| none | 208 | 164 | 16.42% | tan strands throughout |
| 6 | 27 | 0 | 15.64% | reduced, still visible |
| **12** | **20** | **0** | **14.38%** | essentially gone |

Radius 12 removes bands thinner than 24 faces. **Hands, fingers, face and arms
all survive** — checked on the 45/135/180 views, because §5.2 warns that raising
the radius starts eating real features. Do not raise it further without looking.

## Round 3 deliverable

`models/input1_silver_v2_final.3mf` — **45.68 x 52.57 x 120.00 mm**,
730,216 verts / 1,460,536 faces, 5 filaments, `open_edges=0`, verify passed.
`models/input1_silver_v2_painted.3mf` is the Bambu-project encoding.

    python scripts\colorize_3mf.py models\input1_silver_v2_textured.glb ^
        --geometry models\input1_silver_v2_geometry.3mf ^
        -o models\input1_silver_v2_final.3mf ^
        --palette "#1E1611,#B81E1E,#B594C4,#E8A878,#F2F0EA" ^
        --height 120 --obj --color-space lab --luma-weight 0.35 ^
        --open "#F2F0EA=6" --open "#E8A878=12"

Filaments to load, in slot order:
**1 #1E1611 black · 2 #B81E1E red · 3 #B594C4 lavender · 4 #E8A878 skin ·
5 #F2F0EA white.**

## Round 3 remaining deviations

1. **Hair is uniformly black — the ombré is gone.** Deliberate, per the client's
   "make the full hair black" and the reference figurines. The photo does have
   reddish tips; they are not reproduced.
2. **The back is still invented** (single front view approved).
3. **Not opened in a slicer at round 3.**
