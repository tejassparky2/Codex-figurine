---
name: figurine-colorize
description: Stages 3-5 of the figurine pipeline - turn an APPROVED figurine render into a watertight, multi-filament coloured 3MF a slicer can print, using per-vertex colouring. The default colour path. Use when asked to make a 3D model from an approved render, colour a figurine for printing, produce a multi-filament 3MF, or fix colour defects like shadows going black or light rims on hairlines. Requires prior human approval of a specific render.
---

# Approved render -> coloured 3MF (Stages 3-5)

**Read `docs/COLORING_PLAYBOOK.md` first.** It is the current best method per step, merged from our
experiments and the Codex workflow. After the job, run its retrospective and update the table.
Colour to the job's `projects/<slug>/SPEC.md` (template `docs/JOB_SPEC_TEMPLATE.md`): it fixes eyes,
mouth, lips, hair, palette and tilt before colouring starts. Log every review request in its job log.

## The gate you are on the far side of

**Do not start unless a human has approved a specific render.** Stages 1-2 are
cheap; this stage spends real Tripo credits (~35 per model). If you are not
certain which render is approved, stop and ask. The approved file(s) belong in
`projects/$NAME/approved/`.

## Cost model, and where to spend your time

| Step | Cost | Iterate? |
|---|---|---|
| Tripo generation | ~35 credits, 2-4 min | **No -- run once per image** |
| Colouring / quantising | free, local, ~1-2 min | **Yes, endlessly** |
| Verification | free | Always |

**Get the geometry from Tripo once, then tune colour locally as many times as
you like.** Every Tripo artefact is cached on disk and re-used, so a re-run of
the colour pass costs nothing.

## Heights

- Default **120 mm**.
- Couples: **man 120 mm, woman 110 mm**, so the pair reads as proportionate.
- `--height` applies per run, so run each person separately when heights differ.

## Stage 3 -- two Tripo calls off ONE task

```bash
python3 scripts/gen_textured_for_color.py projects/$NAME/approved/<n>.png projects/$NAME/models
```

Positional arguments only: `<image> <out_dir>`. It produces two files that are
used together and are useless apart:

- `<n>_textured.glb` -- the **colour source**. `image_to_model` with
  `texture=True, pbr=False`. Its geometry is Tripo's raw pre-repair mesh (many
  shells, thousands of open edges) and is unprintable. `pbr=False` is
  deliberate: PBR bakes specular and lighting into the texture and makes flat
  colour quantisation much harder.
- `<n>_geometry.3mf` -- the repaired, **watertight, single-body** geometry.
  `convert_model` with `format=3mf` and `original_model_task_id` pointing at the
  **same** model task. It arrives flat grey `#666`; colour does not survive into
  the 3MF.

**Both halves must come from the same model task.** That shared parentage is
what puts them in one coordinate frame, which is the entire basis of the Stage 4
fusion.

Implementation facts worth not rediscovering:

- `format: glb` on `convert_model` returns **HTTP 400**. It must be `3mf`.
- Every task id is written to `<out_dir>/<stem>_tasks.json` **before polling
  starts**. Tripo has no task-listing endpoint, so an id that never reached disk
  is a paid-for orphan you cannot recover. **Never delete that file.** A killed
  terminal costs nothing: re-run the same command and it resumes polling the
  task you already paid for.
- Terminal statuses: `failed`, `failure`, `cancelled`, `banned`, `expired`,
  `unknown`. **`expired` is the easy one to miss** -- Tripo reports
  `progress=100` with empty output and `consumed_credit=0`, so a poller that
  only stops on success/failed spins on a dead task forever.
- Task timeout is 3600 s. A two-figure sculpture legitimately runs past 15
  minutes.

For a plain single-colour print, use `scripts/image_to_3d.py` instead -- it is a
different Tripo call, not something you can bolt on later.

## Stage 4 -- choose the palette

N filament hex codes, where N is the printer's filament slot count.

Method: seed with k-means (omit `--palette` and the script prints a suggestion),
then **clean up by eye**. Raw cluster means come back shading-averaged and muddy
(`#7b260c`, `#c17535`) and make poor filament choices. Aim for saturated,
filament-like colours.

Spend the budget on **regions, not fidelity to every detail**. A 5-colour human
figure typically wants skin / hair-and-dark / two garment colours / metallic
gold. If something in the reference has no slot left (white text on a flag,
say), **state that explicitly in the handoff** rather than silently dropping it.

**Preflight:** every colour script prints the palette sorted by Lab L with the
gaps. If the gap between black and the next-lowest colour exceeds ~30 L, expect
shadow bleed into black. One failing model ran 9.3 -> 52.6, a 43-point empty
band, and put 14.6% of faces in black. A palette with no gap over 24 never bled.
Saturated dresses and near-white/near-black subjects are naturally immune, which
is why animal models always looked perfect and humans in muted clothing did not.

## Stage 4 -- colour it

```bash
python3 scripts/colorize_3mf.py projects/$NAME/models/<n>_textured.glb \
  --geometry projects/$NAME/models/<n>_geometry.3mf \
  -o projects/$NAME/models/<n>_colored.3mf \
  --palette "#1B3C9E,#B81E1E,#D9A128,#E8B98F,#14100E" --height 120 --obj
```

**Always pass `--obj`.** OBJ+MTL gives the crispest face-colour import in Bambu
Studio.

**`--encoding colorgroup` is the script's default, but colorgroup is NOT a
deliverable.** Snapmaker Orca (our U1 slicer) and current OrcaSlicer import a
colorgroup 3MF **with no colour** (barista round 3, 2026-11-21; EXP-074). Every
file the owner receives must be a `paint_color` project: convert with
`python scripts/colorgroup_to_painted.py <colored>.3mf -o <colored>_painted.3mf`
(or write it directly with `mesh3mf.write_bambu_project`). `PAINT_CODES`
(`4, 8, 0C, 1C, 2C …`) was checked against OrcaSlicer's
`TriangleSelector.cpp` on 2026-11-30 and is correct.
`basematerials` **shows no colour in Bambu Studio** -- never use it for a colour
deliverable. (The one exception, from a different product line: `basematerials`
plus a lazy union is what produces separate objects per colour for
keychain-style exports.)

The script reports the **colour transfer error**. It should read ~0.000 mm. A
large value means the two meshes are not in the same frame -- check they came
from the same Tripo model task, and try `--up-axis` / `--geometry-up-axis`
explicitly.

### Which knob, and when

Start plain. Add a knob only when the Stage 5 render or the printed face
distribution shows a region going to the wrong colour.

```
Result looks right?                                  -> ship it
Dark creases going black (chin, armpits, folds)?     -> --black-chroma 8
Light rim along every hairline/brow/eye?             -> --open "#<lightest>=6"
Grey hair snapping to a garment colour?              -> --color-space lab --luma-weight 0.35
Shaded light region bleeding warm (white -> gold)?   -> --color-space lab --luma-weight 0.35
Light body + dark detail speckling between them?     -> --dark-below <L> --color-space lab
Feet or base painted wrong?                          -> --floor-color <hex> --floor-frac 0.05
You want flat geometric blocks for their own sake?   -> the figurine-blockcolor skill (40 credits)
```

**The free knob usually wins.** Measured on the same model:
`colorize_3mf.py --black-chroma 8` alone reached 5.4% black / 10.4% white; the
40-credit block-colour hybrid reached 5.3% / 10.1%. **If the complaint is just
"the shadows went black", do not pay for segmentation** (EXP-022).

### Why shadows go black -- the mechanism

Tripo bakes ambient occlusion into the texture. Shading is **multiplicative**,
so it drives lightness *and chroma* toward zero, aiming every shaded pixel
straight at the black centroid. On one model that put **14.6% of faces in
black**, of which 62% was shaded teal and skin, not anything actually black.

`--black-chroma 8` gates the darkest slot on the discriminator that separates
the two cases: real black sits at chroma ~0-1, while shaded garments retain
chroma 8-30. It took black to **5.4%** and cost nothing.

> **`--luma-weight` cannot fix this**, and makes it marginally worse
> (14.5% -> 14.7%). Black sits at chroma 0, so down-weighting lightness *helps*
> it capture desaturated shadow. Use `--luma-weight` for the other bug --
> grey hair snapping to a garment colour. (EXP-022)

### Why there's a light rim on every boundary

On glossy source art, expect a white/cream band tracing every hairline, eyebrow,
eye and ear. It looks alarming in Bambu but it is **not a quantisation
mistake**. Two upstream causes: a ~2K texture on a 1.5M-face mesh is ~3 faces
per texel, so filtering blends across every seam; and the pixar render output is
glossy, so baked specular rims on dark hair read as genuinely white albedo.

Because those fringe pixels really *are* light and neutral, **no colour-space or
weighting knob touches this.** It is spatial and needs a spatial fix:

```bash
  --open "#F0E9DC=6"      # the lightest palette slot, radius 6
```

Erode 6, dilate 6 back inside the original region: anything **thinner than 12
faces** disappears, while thicker regions keep their exact boundary. Measured on
one model: white components 518 -> 31, tiny ones 424 -> 0, with the onesie,
teeth and all four eyes intact.

It removes what is **thin**, not what is **small**. That distinction is what
makes it safe on eye whites -- and why a minimum-component-size threshold is the
wrong tool.

> **Do not try a majority filter.** It assumes a one-face fringe. Measured on a
> 10-face-wide band it left white at 312,165 faces (from 312,312) and made
> components *worse*: 842 -> 1777. (EXP-023)

Fringe wider than 12 faces survives; raising the radius starts eating real
features. If boundary crispness matters more than fine detail, that is the case
for block colouring.

### Picking `--dark-below`

```bash
python3 scripts/colorize_3mf.py ... --histogram
```

prints the Lab L histogram of low-chroma vertices. Put the threshold in the
valley between the two modes. One cleanly bimodal model had black at 10-20 and
white at 75-90 with only ~4% between -> threshold 20.

> **`--dark-below` snaps the leftovers in whatever `--color-space` you passed.**
> In RGB a mid-grey is nearer `#C4201E` than white -- at `--dark-below 15` a
> white horse's entire mane came out **red**. **Always pair `--dark-below` with
> `--color-space lab`.**

### Full flag list

`-n/--n-colors` (default 5, used when no `--palette`), `--palette`, `--height`,
`--fit-sample` (default 40000), `--color-space {rgb,lab}`, `--luma-weight`
(default 1.0), `--dark-below L`, `--black-chroma` (default 0.0),
`--open "#HEX=N"` (repeatable), `--floor-color`, `--floor-frac` (default 0.05),
`--encoding {colorgroup,basematerials}`, `--obj`, `--up-axis` /
`--geometry-up-axis` (`auto`|`x`|`y`|`z`), `--texture-filter`, `--histogram`.

## Stage 5 -- verification (never skip)

```bash
python3 scripts/render_3mf.py projects/$NAME/models/<n>_colored.3mf \
  -o projects/$NAME/models/<n>_views.png
python3 scripts/verify_3mf.py projects/$NAME/models/<n>_colored.3mf
# delivery gate v2 on the paint_color file the owner gets (EXP-094):
python3 scripts/print_gate.py <deliverable>.3mf --slice [--tilt-x -34.5] [--base]
python3 scripts/pause_plan.py <deliverable>.3mf --tilt-x -34.5      # pause heights for the notes
```

`print_gate.py` FAILs on: no paint_color, empty build, non-manifold or micro
edges after slicer welding, smooth-border enclosed islands >= 15 mm2 (leaks),
>4 colours at one height at the tilt, curved soles (`--base`), and a
command-line slice whose outer walls print on the wrong tool. Never deliver a
file it failed; say in the handoff which warnings were accepted and why.

`render_3mf.py` parses the **shipped file's** own per-triangle `p1` indices
against its own `<m:colorgroup>` and renders 5 angles with a real depth test.
This is what the slicer will show. Look at it, and compare against the approved
render.

Also read the **face distribution percentages** the scripts print -- they catch
bleed numerically before you can see it. A necklace has no business being 12% of
faces; one was, because a shadowed white belly was leaking into gold. Lab luma
0.35 brought it to 6.5%.

> **Never sign off on colour using `colorize_3mf.py --preview`.** It uses a
> point-splat renderer with a weak occlusion test: occluded back geometry
> punches through onto **front-facing** surfaces and fakes heavy
> salt-and-pepper speckle that **is not in the model**. Tell-tale: front view
> speckled, side view clean **in the same PNG**, and the speckle doesn't move no
> matter what you change. Several tuning runs have been burned on this. Use
> `render_3mf.py`. (EXP-020)

`verify_3mf.py` checks zip entry order, `<build>` items, and performs an
independent `trimesh.load()`, plus geometry and filament checks.

**Checking the triangles is not enough.** What places a model on the plate is
the `<build>` item, not the mesh -- a file can have every vertex correct and
still open blank. `verify_3mf.py` exists because two parts shipped blank after
passing every triangle-level check. **Do not substitute your own parser:** a
parser written to read the mesh will happily read a file with no build items and
report it fine. That is precisely how the blank files shipped.

`trimesh.load()` raising `KeyError: 'world'` means the build graph is empty.
**That error is the tell, not a quirk of trimesh, and must never be waved away.**

Load with **`process=False`**. `process=True` re-welds vertices and will report
false non-watertightness -- and can actually cause it.

> **Do not audit Tripo's geometry beyond this.** Across one three-model set,
> `convert_model` gave 2 strictly watertight meshes and 1 with a
> 0.17 x 0.008 x 0.003 mm sliver hole -- orders of magnitude below a 0.4 mm
> nozzle, and Bambu auto-repairs it on import. Chasing sub-nozzle mesh defects
> has never once improved a print. **Every real defect in this pipeline has been
> in the colour pass.**

## Handoff checklist

Run `verify_3mf.py` on **every** file, every time, then report per model:

- [ ] file path
- [ ] height and W x D x H
- [ ] colour/filament count, **with the hex list** so they load the right spools
- [ ] watertight / open edges / body count
- [ ] face distribution percentages
- [ ] the `<n>_views.png` verification render, attached
- [ ] **any deviation from the approved art**, called out explicitly: a colour
      the budget couldn't cover; a feature that was dropped; **any surface Tripo
      invented** -- it fabricates back faces it cannot see, and one model's flag
      came out blue in front and red behind
- [ ] **which checks you actually ran** -- and say plainly if you have not opened
      the file in a slicer

Also write `projects/$NAME/README.md` with the chosen palette, the exact commands
used, and any per-model tuning. `projects/` is gitignored; that file is the only
place the information survives.

If the colour count exceeds the printer's slots, go to the `figurine-split`
skill -- but only after reading its "a split only pays if a HALF drops below the
slot count" rule.
