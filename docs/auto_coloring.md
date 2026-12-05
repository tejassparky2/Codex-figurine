# auto_coloring.md -- the experiment log

The "why" behind every knob in the colour pipeline. Entries are referenced as
`EXP-0NN` from the skills and from `README.md`.

> **Provenance note.** This log was reconstructed from the pipeline
> specification that the tooling was rebuilt from. Entries **EXP-018** and
> **EXP-020** through **EXP-023** carry the measurements that spec recorded, and
> those numbers are quoted as given. **EXP-001 to EXP-017** and **EXP-019** are
> referenced in the source material but their measurements were not preserved,
> so they are listed as stubs rather than invented. Do not cite a stub as
> evidence. Append new experiments from the bottom, with the numbers.

---

## Format

Each entry: what was tried, what was measured, what was concluded. **Negative
results are the point.** A clever idea that was tried, measured and rejected
saves more time than a working one that is obvious in hindsight.

---

## EXP-001 .. EXP-017 -- not preserved

Referenced by the original tooling; measurements lost. Known to have covered,
in some order: initial texture-baking experiments, the `pbr=True` vs
`pbr=False` comparison that settled on `pbr=False`, the discovery that
`convert_model` with `format: glb` returns HTTP 400, the decision to carry
geometry and colour as two separate artefacts off one model task, and the
`--geometry` fusion approach that replaced re-welding.

If you rediscover any of these, record the numbers here and delete the relevant
line above.

---

## EXP-018 -- `ai_completion` does not close segmented parts

**Tried:** Tripo v3 `/mesh/complete` with `completion_mode: ai_completion` to
close the open surface patches that `mesh_segmentation` returns.

**Measured:** it resamples the entire surface and *still* leaves the parts open.

**Concluded:** **never use `ai_completion` here.** Use
`completion_mode: quick_cap` -- "seal open boundaries without AI generation".

See also EXP-021's PyMeshFix comparison.

---

## EXP-019 -- not preserved

---

## EXP-020 -- `--preview` fakes speckle that is not in the model

**Tried:** signing off on colour using `colorize_3mf.py --preview`.

**Measured:** the preview uses a point-splat renderer with a weak occlusion
test. Occluded back geometry punches through onto **front-facing** surfaces,
producing heavy salt-and-pepper speckle.

The tell-tale: the front view is speckled while the side view is clean **in the
same PNG**, and the speckle does not move no matter what tuning knob changes.

**Concluded:** **never sign off on colour with `--preview`.** Several tuning
runs were burned chasing speckle that was never in the file. Use
`render_3mf.py`, which parses the shipped file's own per-triangle indices and
rasterises every triangle at no less than one sample per pixel, so a front
surface cannot have gaps for back geometry to show through.

`--preview` is suppressed from `colorize_3mf.py --help` and prints a warning
pointing at `render_3mf.py` if used.

---

## EXP-021 -- paint survives segmentation losslessly

**Tried:** splitting an already-painted, hand-cleaned Bambu project into
semantic parts, carrying the existing paint over rather than repainting.

**Measured, three facts:**

1. Bambu stores `paint_color` as a **per-triangle attribute on the unmodified
   mesh**: attribute count == face count, vertex count unchanged. Colour is
   just an array indexed by face.
2. Tripo `mesh_segmentation` is a **lossless partition, not a resample**: face
   count -0.03%, vertex count *rises* (boundary vertices are duplicated into
   both parts), and 99.90% of part vertices land within 1e-6 of an original.
3. Therefore a centroid KDTree from part faces back to source faces transfers
   paint at **0.000 mm**. ~97% of faces inherit verbatim; the remaining ~3% is
   new interior cap geometry, which takes its nearest neighbour's code and is
   never visible.

**Closing the parts, `quick_cap` vs local PyMeshFix**, same four parts:

| part | `quick_cap` | PyMeshFix |
|---|---|---|
| head 900k | watertight, **0.0007 mm** drift | watertight, 0.0002 mm |
| skirt 496k | watertight, **0.0037 mm** | watertight, 0.0117 mm |
| torso 66k | watertight, **0.0016 mm** | **5.6 mm -- deleted 8,371 faces** |
| hem 19k | watertight, **0.029 mm** | **7.5 mm** |

**Concluded:** `quick_cap`. PyMeshFix competes only on big parts and mangles
small ones; keep it as a fallback only.

**Two mapping bugs found in the process**, both producing output that looks
superficially fine:

- `scene.geometry` returns parts in **local** frames; the node transforms must
  be applied or every part sits at the origin and the colour match is nonsense.
- The part-space -> mm affine must be computed **once, globally**. Per-part
  centring re-scales each part to the full model; the tell is every part
  reporting the whole z-range and a ~17 mm match error.

**The health check is the match error: it must read 0.000 mm mean and max.**

**Also found:** paint codes are **slot indices, not colours**. Rank-matching
face-area percentages against the palette used at colorize time rendered a
lehenga gold and a face pink on a model the client had repainted -- and it
looked plausible enough to nearly ship. Read `filament_colour` out of
`Metadata/project_settings.config` instead.

**And:** a split only pays off if a **half** drops below the slot count. On a
model whose red/gold/black/blue/skin were spread across robe, flag and staff,
the head came down to 4 but the body stayed at 5, and no regrouping fixed it.
No horizontal cut plane helps either -- on one model every plane left 5 colours
on one side, because the hair hung to waist height. The split has to be
semantic.

---

## EXP-022 -- shadows going black, and what actually fixes it

**The defect:** dark creases -- chin, armpits, inner legs, fabric folds -- snap
to the black filament slot. On one model **14.6% of faces** landed in black, of
which **62% was shaded teal and skin**, not anything actually black.

**The mechanism:** Tripo bakes ambient occlusion into the texture. Shading is
**multiplicative**, so it drives lightness *and chroma* toward zero -- aiming
every shaded pixel straight at the black centroid.

**Tried: `--luma-weight`.** 14.5% -> **14.7%**. It makes it *marginally worse*.
Black sits at chroma 0, so down-weighting lightness **helps** it capture
desaturated shadow. `--luma-weight` is for the other bug -- grey hair snapping
to a mid-tone garment colour, where in RGB grey hair is genuinely nearer teal
than white.

**Tried: `--black-chroma 8`.** Gates the darkest palette slot on chroma, the
discriminator that separates the two cases: real black sits at chroma ~0-1
while shaded garments retain chroma 8-30.

**Measured: 14.6% -> 5.4% black.** Free.

**Tried: 40-credit block colouring** (`segment_paint_3mf.py`, hybrid mode) on
the same model:

| | black | white |
|---|---|---|
| `colorize_3mf.py --black-chroma 8` (free) | **5.4%** | 10.4% |
| block-colour hybrid (40 credits) | 5.3% | 10.1% |

**Concluded:** **the free knob usually wins.** If the complaint is just "the
shadows went black", do not pay for segmentation. Use `--black-chroma 8` on
every human model.

**Preflight predictor:** sort the palette by Lab L. A gap greater than ~30 L
between black and the next-lowest colour predicts bleed. The failing model ran
9.3 -> 52.6 -- a 43-point empty band -- and put 14.6% in black. A palette with
no gap over 24 never bled. Saturated dresses and near-white/near-black subjects
are naturally immune, which is why animal models always looked perfect and
humans in muted clothing did not. `describe_palette()` prints this check on
every run.

**Block-colour comparison on a 150 mm, 4-filament, 19-part model:**

| | black | white | teal | skin |
|---|---|---|---|---|
| per-vertex | **14.6%** | 8.5% | 50.1% | 26.8% |
| strict block (`--mixed-frac 0`) | 3.9% | **2.5%** | 60.5% | 33.1% |
| hybrid (`--mixed-frac 0.95`) | **5.3%** | **10.1%** | 57.5% | 27.1% |

Strict block killed the black -- and took the hair with it. The segmentation
gave separate parts for glasses, ears, nose, eyebrows and each shoe, but the
whole cranium and face came back as **one part with the hair fused in**;
flat-filling put the hair, moustache and brows at skin colour. White at 2.5%
sat only at z/H 0.5-0.8, i.e. at collar height, which is how it was diagnosed.
No per-part override rescues this -- the hair is not a part. Hybrid gets both.

**Related observation:** face distribution percentages catch bleed numerically
before you can see it. A necklace has no business being 12% of faces; one was,
because a shadowed white belly was leaking into gold. Lab luma 0.35 brought it
to 6.5%.

---

## EXP-023 -- the light rim on every boundary is spatial, not chromatic

**The defect:** on glossy source art, a white/cream band traces every hairline,
eyebrow, eye and ear. It looks alarming in Bambu.

**It is not a quantisation mistake.** Two upstream causes:

1. a ~2K texture on a 1.5M-face mesh is ~3 faces per texel, so filtering blends
   across every seam;
2. the pixar render output is glossy, so baked specular rims on dark hair read
   as genuinely white albedo.

Because those fringe pixels really *are* light and neutral, **no colour-space
or weighting knob touches this.**

**Tried: a majority filter** over the face adjacency graph. It assumes a
one-face fringe. Measured on a 10-face-wide band: white stayed at **312,165**
faces (from 312,312) and components got **worse**, 842 -> **1777**.

**Tried: morphological opening** -- erode N, dilate N back inside the original
region, so anything **thinner than 2N faces** disappears while thicker regions
keep their exact boundary.

**Measured** at radius 6 on one model: white components **518 -> 31**, tiny
ones **424 -> 0**, with the onesie, teeth and all four eyes intact.

**Concluded:** `--open "#<lightest>=6"`. It removes what is **thin**, not what
is **small** -- that distinction is what makes it safe on eye whites, and why a
minimum-component-size threshold is the wrong tool. Fringe wider than 12 faces
survives; raising the radius starts eating real features. If boundary crispness
matters more than fine detail, that is the case for block colouring.

---

## EXP-024 -- `--dark-below` in RGB paints manes red

**The defect:** a light body with a dark detail (white horse, black mane)
speckles along the boundary between the two.

**Tried:** `--dark-below 15` in the default RGB space. The horse's entire mane
came out **red**.

**Why:** `--dark-below` snaps the *leftovers* in whatever `--color-space` was
passed. In RGB a mid-grey is genuinely nearer `#C4201E` than white.

**Concluded:** **always pair `--dark-below` with `--color-space lab`.** The
script now warns when you don't.

**Picking the threshold:** histogram the Lab L of low-chroma vertices
(`colorize_3mf.py --histogram`) and put the threshold in the valley between the
two modes. One cleanly bimodal model had black at 10-20 and white at 75-90 with
only ~4% between -> threshold 20.

---

## EXP-025 -- a file can pass every triangle check and still open blank

**The defect:** two split parts shipped and opened on a **blank plate** in
Bambu with "no geometry data".

**Why it got through review:** the mesh really is in the file. Face counts,
watertightness, filament inventory, and even a render made by re-parsing the
output all pass. What places a model on the plate is the `<build>` item, not
the mesh.

**Root cause:** the splitter clones the source project and swaps the new mesh
into `obj_entry`. On a real Bambu project that is `3D/Objects/object_1.model`,
with the `<build>` items safely separate in `3D/3dmodel.model`. On a **bare**
3MF -- which is what Stage 4 emits -- `obj_entry` *is* the build-bearing file,
so it got replaced by a mesh with an empty `<build/>`.

**Fixes, both now in place:**

- `colorgroup_to_painted.py` converts bare 3MF -> real Bambu project. Required
  before splitting.
- `split_painted_3mf.py` hard-stops on bare input and prints that command
  rather than producing the broken file.
- `verify_3mf.py` checks `<build>` items as a first-class hard failure, and
  performs an independent `trimesh.load()`.

**`trimesh.load()` raising `KeyError: 'world'` means the build graph is
empty.** It walks the build graph and finds nothing placed. That error is the
tell, not a quirk of trimesh, and must never be waved away.

**Do not substitute your own parser.** A parser written to read the mesh will
happily read a file with no build items and report it fine. That is precisely
how the blank files shipped.

---

## EXP-026 -- don't chase sub-nozzle mesh defects

**Measured:** across one three-model set, `convert_model` gave 2 strictly
watertight meshes and 1 with a **0.17 x 0.008 x 0.003 mm** sliver hole -- orders
of magnitude below a 0.4 mm nozzle. Bambu auto-repairs it on import.

**Concluded:** chasing sub-nozzle mesh defects has never once improved a print.
**Every real defect in this pipeline has been in the colour pass.**

Corollary: load meshes with **`process=False`**. `process=True` re-welds
vertices and will report false non-watertightness -- and can actually cause it.
That is what the `--geometry` fusion approach was introduced to avoid.

---

## EXP-027 -- a palette with no brown sends warm dark hair to the *skin* slot

**First live end-to-end run** (13 Sep 2026, `projects/livetest`, subject
`input1_v2`, 1,476,348 faces). Approved art: lavender saree, warm dark-brown
hair with an auburn ombré at the tips, medium skin.

**Tried:** the `live_test.py` built-in default palette
`#1B3C9E,#B81E1E,#D9A128,#E8B98F,#14100E` with the standard
`--black-chroma 8 --color-space lab --luma-weight 0.35`.

**Measured:** the long hair down the back came out **`#E8B98F` — the skin
tone**. Face distribution `#E8B98F 51.18%`, `#14100E 28.29%`.

**Root cause, and it is a two-part interaction:**

1. `--black-chroma 8` bars every vertex with chroma >= 8 from the darkest slot.
   Here that was **71.7% of vertices** — warm dark-brown hair is chromatic, so
   the hair was locked out of `#14100E` by design.
2. The palette then offered **no brown to fall back to**. Nearest-in-Lab from a
   barred warm mid-dark is the *skin* tone, so that is where it went.

Neither half is a bug. `--black-chroma` did exactly what EXP-022 wants it to.
The defect is the palette.

**Fix:** put a brown in the palette. Re-run with
`#1A1210,#5C3A2A,#B594C4,#E8A878,#C9A24A` (sampled from the approved art):
hair resolves to `#1A1210 28.24%` + `#5C3A2A 33.97%`, skin drops to
**13.17%**, saree `#B594C4 24.44%`. Colour transfer 0.0000 mm both times.

**Concluded:** `--black-chroma N` is only safe when the palette contains a
mid-dark chromatic slot for the barred vertices to land on. Barring vertices
from black without giving them somewhere to go does not make them dark — it
makes them *light*. Check the printed "barred from the darkest slot" percentage
against the palette before accepting a run: a high percentage with no brown or
mid-dark in the list predicts this exact failure.

**Two smaller findings from the same run:**

- **Derive the palette from the approved art, never from the default.** The
  default palette also painted a lavender saree royal blue. `live_test.py`'s
  palette is a smoke-test value, not a starting point for a real job.
- **A slot spent below ~0.5% of faces is a wasted filament.** `#D9A128` took
  0.13% (saree trim) and `#B81E1E` 0.28% (lips) in run 1; `#C9A24A` took 0.17%
  in run 2. At 120 mm those regions are near-invisible — the saree border read
  as the brown next to it. Either accept the loss or spend the slot elsewhere.

---

## EXP-028 -- `verify_3mf.py` called a 0-face independent load a PASS

**Found while running the gist spec end to end**, at §7.2's
`colorgroup_to_painted.py` bridge on `projects/livetest`.

**Measured:** `verify_3mf.py` on the painted Bambu project printed

    ok   trimesh.load(process=False): 0 vertices, 0 faces

and then `=> passed`. The bare 3MF the project was built from loaded fine
(738,140 vertices). Only the project layout returned nothing.

**Two separate problems, and the second is the dangerous one.**

1. **`trimesh` does not resolve production-extension component references.** A
   Bambu project keeps its mesh in `3D/Objects/object_1.model` and points at it
   from `3D/3dmodel.model` with
   `<component p:path="/3D/Objects/object_1.model" objectid="1"/>`. trimesh
   walks the build graph, finds the item, and does not follow the `p:path` into
   the external file — so it yields an empty scene without raising. The file is
   fine; trimesh simply cannot read this layout.

2. **The check only treated an *exception* as failure.** EXP-025 taught it to
   catch `KeyError: 'world'`, and it does. But a *silent* zero-face load fell
   straight through to the `ok` branch. So on **every Bambu project the pipeline
   produces** — i.e. every Stage 6 input — the independent second opinion was
   not merely unavailable, it was being **reported as a pass.** A genuinely
   blank project would have read identically and passed too.

That is the exact defect class EXP-025 created this tool for, reappearing one
layer up: the tool that exists because triangle checks can't see a blank file
was itself printing `ok` on no geometry at all.

**Fix, now in place:** branch on the three cases instead of on exceptions.
Faces returned -> `ok`. Zero faces but the internal parser found faces *and*
the file is a project -> `warn`, stated as **INCONCLUSIVE**, naming the p:path
limitation and telling you to open it in a slicer. Zero faces on a bare 3MF ->
hard fail, because there trimesh *can* read the layout and nothing being placed
is real. Selftest stays 25/25; the bare-file path is untouched.

**Concluded:** an independent check that cannot read the format is not a second
opinion, and must never print `ok`. When a verifier has no opinion, the honest
output is "no opinion" -- silence dressed as a pass is worse than no check at
all, because it consumes the reviewer's attention budget and returns nothing.
Applies beyond trimesh: any "second opinion" whose failure mode is *empty* rather
than *loud* needs its empty case classified explicitly.

---

## EXP-029 -- a defect that is NOT in the colour pass: the sclera was never in the model

**EXP-026 concluded "every real defect in this pipeline has been in the colour
pass." This is the exception, and it is worth knowing the shape of it.**

**Symptom:** printed figurine's eyes came out skin-coloured. Natural first
instinct: the palette has no white, add a white filament.

**That instinct was wrong, and measuring stopped it.** On the round-1 model:

- light-neutral vertices (L>=85, C<12): **301 of 764,645 = 0.039%**
- all of them at height fraction **0.665-0.73** -- the pearl necklace
- in the eye band (0.75-0.85): **max L = 76.5**, i.e. skin. Zero light vertices.

So a white slot would have painted the necklace and lace and left the eyes
untouched. **The white was not in the model to find.**

**Where it went.** Tripo's texture is 4096x4096 and *did* contain white --
3,253 texels at L>=85, max L 98.3. Mapping those texels back showed them on the
**saree lace border and necklace**, not the eyes. Two compounding causes:

1. The source render's sclera was small -- largest contiguous blob **269 px** in
   a 1232 px image.
2. 764k vertices sampling a 16.7M-texel atlas is a **~22x under-sample**. No
   vertex UV in the eye region landed on sclera.

**Fix: upstream, in Stage 2.** Re-render with the prompt forcing large flat
cartoon eyes and pure white matte sclera (`-e`). Measured before/after:

| | largest sclera blob | eye-zone white | model light-neutral verts |
|---|---|---|---|
| round 1 | 269 px | 1,059 px | 301 (0.039%) |
| round 2 | **403 px** | **2,520 px** | **6,434 (0.848%)** |

After the rebuild the eyes render white. Cost: cents of render + one new
`image_to_model` (~35 credits), because **the mesh must be rebuilt** -- there is
no way to inject the detail into an existing GLB.

**Concluded:** when a feature is missing from the print, measure whether it
exists **in the model** before reaching for a palette change. The diagnostic is
cheap -- histogram L and C of the GLB's vertex colours, bucketed by height
fraction, and see whether the feature's colour is present at the right height at
all. If it is absent there, no Stage 4 knob can create it and the fix is in
Stage 2. Colour tuning can only redistribute colour that is already present.

**Corollary for the render prompt:** a feature must be **large and flat** in the
source art to survive the texture bake plus vertex under-sampling. Realistic
proportions lose small high-contrast details. This is why commercial figurines
of this kind all use oversized cartoon eyes -- it is a manufacturing constraint,
not only a style choice.

**Second, smaller lesson from the same round:** the operator (me) wrote "golden
border" into the render prompt when the client photo showed a **silver** one.
Nothing downstream can catch that -- every check passed, and the model was a
faithful reproduction of the wrong thing. **Re-read the source photo against the
prompt before spending credits.**

---

## EXP-030 -- `--black-chroma` and a brown slot fight each other

**Direct sequel to EXP-027, and it inverts its conclusion.** EXP-027 added a
mid-brown to the palette because `--black-chroma 8` barred warm dark hair from
the darkest slot and it fell to *skin*. Correct at the time. But on the next
model the same pair produced the opposite complaint: **brown eyebrows and brown
irises** on a subject whose reference art is solid black.

**Mechanism -- both tools working exactly as designed:**

1. `--black-chroma 8` bars every vertex with chroma >= 8 from the darkest slot.
   Eyebrows, eyelashes and irises are **warm** dark brown, chroma >= 8, so they
   are barred from black **by design**. (63.7% of vertices barred on this model.)
2. The brown slot EXP-027 added is then the nearest thing to land on.

So the brown slot, added to catch warm darks, catches **every** warm dark --
including the features that must be black. The knob and the slot are in
opposition: one pushes warm darks out of black, the other collects them.

**Resolution: they are alternatives, not companions.**

- Palette **with** a mid-brown -> warm darks have somewhere to go, so
  `--black-chroma` is unnecessary and actively harmful. **Omit it.**
- Palette **without** a brown -> nothing attracts warm darks, so
  `--black-chroma` is needed to stop shadows reaching black.

Measured with brown dropped and `--black-chroma` omitted: black went from two
slots (21.66% + 33.47%) to **one at 51.06%**, brows/lashes/irises all black,
no shadow bleed on a saturated lavender garment despite a 31.9 L gap -- the
EXP-022 immunity for saturated subjects.

**Follow-on defect, and the fix.** Dropping brown sent the reddish ombré hair
tips to the **skin** slot -- tan strands through black hair. Nearest-in-Lab is
genuinely skin once brown is gone (a warm L~40 tip is ~16 from skin under
`--luma-weight 0.35`, but ~45 from red). Chromatic knobs cannot help; this is
spatial, as in EXP-023:

| `--open "#E8A878=N"` | components | tiny(<20) | skin % | tips |
|---|---|---|---|---|
| none | 208 | 164 | 16.42% | tan strands throughout |
| 6 | 27 | 0 | 15.64% | reduced, still visible |
| **12** | **20** | **0** | **14.38%** | essentially gone |

Radius 12 removes bands thinner than 24 faces; hands, fingers and face survive,
verified by looking at three views. **Raising `--open` past the documented 6 is
legitimate when the unwanted region is a genuine mid-size feature rather than a
filter fringe -- but check real features at every step, because the radius that
kills hair strands is close to the one that eats fingers.**

**Concluded:** a palette slot and a gating knob can each be individually correct
and jointly wrong. When a feature lands on the wrong colour, ask which slot is
*attracting* it before adding another slot -- adding colour to fix a colour bug
is how EXP-027's fix became EXP-030's defect.

---

## EXP-031 -- derive the palette from the MODEL, area-weighted; and repair winding

Two faults on the first second-client model (`projects/teja`, a saffron-robed
seated figure, 850,678 faces), both visible in one slicer screenshot.

### Fault 1 -- the previous client's palette was reused

The model was coloured with the *lavender saree* palette from another job.
Measured on the shipped file:

    #B594C4    0.00% faces   (unused)
    #F2F0EA    0.09% faces

**Two of five filaments did nothing at all.** A palette is not a project
setting, it is a property of the subject -- carrying one between clients wastes
slots silently, because every check still passes.

### The fix -- cluster the model surface, weighted by area

Seed from the **GLB's own vertex colours**, weighting each sample by the surface
area it covers, and cluster in Lab. The thing being quantised is the model's
surface, so that is what should be clustered. Seeding from the source PNG
instead weights by *pixel* count, which over-serves whatever faced the camera.

Report the **area-weighted CIE76 error** so fidelity is a number, not an
opinion: under ~10 is faithful, over ~20 means the slot count is genuinely too
small for the subject.

### The refinement -- area-optimal is not what you want

Measured on this model at 5 slots:

| | palette | dE |
|---|---|---|
| A, area-optimal | red 43.1%, brown 34.1%, two golds, skin | **4.2** |
| B, black+white forced | red 43.2%, brown 31.8%, gold 20.9%, **black 2.3%, white 1.8%** | **5.4** |

A scores better and **looks worse**. k-means will never spend a slot on 2% of
surface, but that 2% is the eyes, the brows, the beads and the beard -- the
features that carry the likeness (EXP-029). **B costs 1.2 dE and buys the face
back.** Offer both with both numbers; default to B.

### Fault 2 -- "reversed faces detected" in the slicer

Bambu/Orca reported `3 non-manifold edges`, `reversed faces detected` and
`4 open edges`. These are **not** equally important and EXP-026 should not be
used to wave all three away:

- **reversed faces** -- ERROR, real. 6 triangles wound against their neighbours,
  plus **one entire shell inside-out**. Fixed by propagating orientation across
  shared edges (if two triangles traverse their shared edge in the same
  direction, one is backwards) and flipping any shell whose signed volume comes
  out negative.
- **non-manifold edges** -- ERROR, real. Edges shared by >2 faces; no winding
  makes them consistent. Dropping the surplus faces (4 of 850,678) clears it.
  Open edges went 4 -> 8 as a result: **ERROR traded for INFO**, which is the
  right way round.
- **open edges** -- INFO. Left alone, per EXP-026.

`repair_3mf.py` does all three. **Colour survives exactly** because a triangle's
colour is an index and flipping only swaps two vertex indices -- verified by
comparing face distributions before and after, which matched to the digit.

**Concluded:** EXP-026's "don't chase mesh defects" is about *sub-nozzle
geometry*, not about winding. A reversed normal is not a small hole -- it costs
nothing to fix and the slicer nags the client about it.

### EXP-031b -- where "paint it exactly like the image" actually stops

Follow-up on the same saffron figure, after the client compared the print to the
source art. Two residual mismatches, and **neither is fixable in Stage 4.**

**1. The white beard is not white on the model.** Measured on the GLB:

    L>=75, C<20 :   973 verts   0.22%
    L>=85, C<12 :   209 verts   0.05%
    max L anywhere on the model: 97.4

The source art has a large, obviously white beard. Tripo's bake left 0.05%.
Forcing a pure-white filament slot therefore spends a filament on nothing **and
costs a real region its slot** -- that is exactly what happened: white took
0.0-1.8% while skin got pushed into the gold slot.

**Fix in the tool:** take the two forced end slots from the model's OWN darkest
and lightest populations (area-weighted mean of the bottom/top 3% by L), not
from hardcoded `#1E1611`/`#F2F0EA`, and print the light-neutral fraction so the
decision is visible. On this model the light end resolved to `#E4A675` -- the
beard's actual baked tone -- instead of a white that was not there.

**2. k-means merges distinct modes.** The gold idol and the bare torso came out
as ONE slot. The fused cluster is plainly bimodal:

    chroma C 20-38 : ~14k verts   (skin)
    chroma C 46-55 :  ~1k verts   (empty valley)
    chroma C 64-90 : ~155k verts  (gold)

Area-weighted k-means merges them because the gold mass dominates the error.
**Fix:** over-cluster to 4N (capped 16-32) and then merge the two *closest*
centroids repeatedly until N remain. Merging by centroid distance rather than by
population keeps a small, well-separated mode alive. Costs about +0.3 dE on
average and preserves the features that carry the likeness.

**3. What is left is the texture, not the palette.** After both fixes the torso
still prints more orange than the art, because Tripo baked it that way -- the
model's torso genuinely sits in the gold chroma range. No palette can undo a
texture that merged two regions.

**The lever that remains is in Tripo, not here:** regenerate the texture with
**Remove Lighting ON** (it stops shading being baked into albedo, the EXP-022
root cause, at its source) and at 4K, then re-download the GLB and re-run the
colour step. Colour tuning can only redistribute colour that is already present
-- the same conclusion as EXP-029, arriving from the other direction.

---

## EXP-032 -- separate the slot that GATHERS from the colour that PRINTS

A palette hex does two jobs at once and they pull in opposite directions:

1. it decides **which vertices group together** (nearest-colour assignment), and
2. it decides **what colour prints**.

For job 1 the hex must sit near the model's ACTUAL baked tone or the region does
not gather cleanly. For job 2 you want the clean colour from the client's source
art. On a saffron figure the beard is baked `#E4BBA4` cream; a pure white
`#F5F1E8` in the palette does not gather it, because skin at `#DCA789` is nearer.

**`recolor_slots.py` splits the two.** Cluster with tones measured off the
model, then relabel the slots to the colours you want to print. Faces never move
between slots -- only the `<m:colorgroup>` entries change -- so relabelling
cannot introduce speckle or leaks. Measured: assignment on `#2D1106`/`#DEAB8D`,
printed as `#1A1A1A`/`#F5F1E8`.

### Two defects this session, both mine, both instructive

**A. Never give one region two slots.** The beard printed as a mottled
cream-and-white mix because the palette held BOTH `#EBB98F` and `#E8C4AB` in the
beard's tone range, so its vertices split between them at random. One region,
one slot. The mottling looks like a quantisation bug and is not -- it is two
slots competing over a single population.

**B. A brown iris and a wooden base are the same colour.** The client asked why
the eyes stayed brown. Measured in the head region: the iris sits at L 15-35,
chroma 33-62. The wooden base sits at median L 20.2, chroma 32.8. **They are the
same tone.** Any mid-brown slot kept for the base also collects the iris, and
no amount of palette tuning separates them, because the difference is spatial,
not chromatic.

**Fix: use a spatial rule for the spatial region.** Drop the mid-brown from the
assignment palette entirely, force the base with
`--floor-color "#55220A" --floor-frac 0.13`, and add `--dark-below 36` so the
remaining darks snap to the darkest slot. The iris goes black and the base stays
brown.

**Choosing the `--dark-below` threshold is not free:** the red robe sits at
L 40-45, so 36 is safe and anything above ~40 turns the robe black. Always
histogram the Lab L of the large regions before picking it -- the same warning
as EXP-024, from the other direction.

**Concluded:** when two regions share a tone, stop looking for a colour that
separates them. Ask whether one of them has a *spatial* definition -- a floor, a
height band, a part -- and use that instead. `--floor-color`, `--dark-below` and
`--open` are the spatial tools; the palette is not one.

### EXP-032b -- closing the last 8 open edges, and why it is worth doing

EXP-026 says sub-nozzle pinholes never improved a print. Still true. But the
slicer prints `Info: N open edges (Repair)` and **a client will click Repair**
on a file that does not need it. Closing them is cheap, so `repair_3mf.py` now
does (`--keep-open` opts out).

Measured on the saffron figure: 8 boundary edges forming **two clean 4-loops**,
every boundary vertex of degree 2, edge lengths 0.07-1.00 mm.

Three things went wrong writing it, all worth knowing:

1. **Fill AFTER the winding pass, not before.** Filling first produced a new
   non-manifold edge, because the fan was wound against inconsistent neighbours.
2. **A fan chord that already exists makes the hole worse.** Closing a loop by
   fanning from vertex 0 adds chord (v0, v2). On one loop that edge already
   existed elsewhere in the mesh, so the patch created an edge with three faces
   -- trading an INFO for an ERROR. Guard every chord against the existing edge
   set.
3. **A quad whose BOTH diagonals already exist cannot be fanned at all.** No
   apex works. Fall back to inserting a vertex at the loop centroid and fanning
   to that: every new edge is brand new, so it cannot go non-manifold.

Result: `open edges 0, non-manifold edges 0`, 6 new faces, colour inherited
from the face that owned each boundary edge so patches are never a different
colour. The array-size trap: the per-shell component labelling is computed
during the winding pass, so the inside-out volume check must run BEFORE the
fill adds faces, or the boolean mask no longer matches.

### EXP-032c -- filling holes creates reversed faces; re-orient AFTER the fill

Shipped the hole-filling of EXP-032b and the client came back with
**"Error: reversed faces detected"** -- an error the file did not have before.

**Measured:** of the 6 patch faces, **4 were wound backwards**. Independent
check (count edges whose two faces traverse them in the same direction):
shipped file **4**, fixed file **0**.

**Cause:** the fill ran after the winding pass, so the patch triangles were the
only faces in the mesh that had never been oriented against their neighbours.
A fan's winding follows the boundary loop's direction, which is not necessarily
consistent with the surface it is closing.

**Fix:** re-run `orient()` after `close_holes()`, then redo the inside-out
volume check. Costs one extra pass and flips exactly the new faces.

**The general lesson, and it is the second time this exact shape of bug has
appeared in this file:** any repair that ADDS geometry must re-run every check
that ran before it. EXP-032b hit it with the non-manifold guard; this is the
same mistake one step later. A repair pipeline is not a list of independent
fixes -- each step invalidates the ones before it.

**Trading an INFO for an ERROR is always a regression**, even when the INFO was
the thing the client complained about. Verify the class of problem you removed
is not smaller than the class you introduced.

### Colour leaks in the beard -- `--open` on both competing slots

Client reported dark flecks through a white beard and patches around the eyes.
These are speckle, not a palette fault: single faces of the dark slot sitting
inside the light region and vice versa.

    --open "#DEAB8D=4"   components 48 -> 6,   tiny(<20 faces) 41 -> 0
    --open "#2D1106=3"   components 126 -> 24, tiny(<20 faces) 103 -> 0

**Open BOTH sides of the boundary.** Opening only the light slot removes light
slivers in dark regions but leaves the dark flecks inside the beard, which is
what the client actually sees. Radius on the dark slot must stay small (3 here):
eyebrows and eyelashes are genuinely thin, and radius 6 erodes them -- the same
limit EXP-023 documents from the other direction.

### EXP-032d -- ship two files, always

A client with a 5-slot printer and a slicer that can hand-map colours wants
BOTH: a file that prints as-is, and a high-fidelity file whose slots they assign
themselves. Asking which one they wanted was the wrong question -- the answer
is always both, so `figurine.py` step 4 now writes both by default:

    <name>_print5.3mf   printer's real slot count, prints as-is
    <name>_hifi9.3mf    full fidelity, slots mapped by hand

Each is repaired, rendered and verified. Nine is the default for the second
because that is where the error curve knees on a busy subject
(dE 4.42 at n=8 -> 3.58 at n=9 -> 3.56 at n=10); 7 and 8 buy almost nothing.

**Also now default: `--open` on the DARKEST slot at radius 3.** The recipe only
opened the light slots, which leaves dark flecks inside light regions -- speckle
through a white beard, which is exactly what a client notices. Measured on the
saffron figure, dark-slot components 660 -> 102 (5 slots) and 845 -> 142 (9),
tiny(<20 faces) 522 -> 2 and 660 -> 1. Radius 3, not 6: brows and lashes are
genuinely thin.

---

## EXP-033 -- saliency damping: why a whole figure printed one colour

A saffron-robed seated figure came back from the slicer **entirely red** -- face,
torso and hands all merged into the robe.

**The palette was not obviously wrong.** It contained a skin slot. But the robe
held **60% of the surface in a single slot that had swallowed the face**, and
skin got 2.6%.

### The mechanism, and the bug in the first fix

Area-weighted k-means minimises mean error, which large regions dominate. The
literature is explicit that standard k-means assigns on colour similarity alone,
ignores which regions a viewer actually attends to, and so degrades exactly the
small salient areas that carry recognition; saliency-aware quantisation is the
documented remedy.

Damping was added as `weight ** alpha` in the MERGE step -- and **changed almost
nothing** (alpha 1.0 -> 0.25 moved the palette by a hair). The reason is worth
keeping:

> **Sampling proportional to raw area means the over-clustering step never puts
> a centroid inside a small region at all.** No amount of careful merging
> afterwards recovers a mode that was never found.

Damping the **sampling** as well as the merge is what worked:

| alpha | the big orange mass |
|---|---|
| 1.0 | one slot, **60.1%** -- robe and face merged |
| 0.5 | **41.9% robe + 19.0% face/torso**, split correctly |

alpha = 0.5 is now the default (`SALIENCY_ALPHA`). 1.0 is plain area weighting;
0.0 ignores size and over-serves noise.

### Second bug: preferring the forced-ends palette blindly

EXP-031 added a palette variant with the tonal extremes forced in, and the
driver always preferred it. On this subject that was **much worse**: its two end
slots left too few for the body, so the face merged back into the robe.

    5 slots:  A (area-optimal) dE 6.3     B (forced ends) dE 14.1

The choice is now made on the **measured** error -- take B unless it costs more
than 1.5x + 1.0 dE over A -- and the driver prints which it chose and why. At 9
slots on the same model B wins (4.7 vs 4.4) and is taken. **A heuristic that was
right on one subject was catastrophic on another; measure, do not assume.**

### `palette_from_input.py` -- use the art as the authority

The model's texture has lighting baked in, which drags every tone toward the
dominant one. The **art** is clean and is the authority on what colour a thing
IS. The new tool:

1. clusters the ART with saliency damping,
2. aligns the model's tones to the art per Lab axis (mean and standard
   deviation -- Reinhard et al. 2001, in Lab because its axes are
   near-decorrelated),
3. matches every art colour back onto the model and **reports its surface
   share**, flagging any that lands under a threshold.

That last step is the safeguard this log was missing: a region present in the
art but absent from the print is now **detected before slicing**, not after.
Verified on a lavender-saree model, where it correctly flagged the red lips
(0.6% of art) as reaching only 0.21% of surface.

It emits two palettes -- ASSIGN (in the model's tone space, for
`colorize_3mf.py`) and PRINT (the clean art colours, for `recolor_slots.py`) --
which is EXP-032's split between gathering and printing, applied automatically.

### EXP-033b -- the art was on disk the whole time

Two conclusions in this log were drawn from a search that could not have
succeeded. `find projects -iname "*<slug>*"` matches the FILENAME, and the art
is named `input.png` / `input (1).png` -- so it never matched, and the absence
of results was read as "no art on disk". It was there from the start, in
`projects/<slug>/input/`.

**Cost:** a whole model-only workaround was designed and shipped on a false
premise, and the client was told twice that a file they had already saved did
not exist.

**Rule:** when a search returns nothing, check that the search COULD have found
the thing. List the directory before concluding a file is absent. An empty
result is evidence about the query at least as much as about the filesystem.

**Now wired in:** `figurine.py` step 4 looks for the art in `approved/` first,
then `input/` -- a model built directly in Tripo Studio never has an `approved/`
folder, but its source image is still in `input/`. When art is found it runs
`palette_from_input.py` automatically, colours with the ASSIGN palette, relabels
to the PRINT palette, and prints the coverage check. Measured on the saffron
figure: every art colour represented, robe 41% / skin 22% / cushion 22% /
dark 11% / cream 3.4%, and the skin prints as skin rather than orange.

---

## EXP-034 -- paint per FACE from the texture, not per vertex from 3 corners

`colorize_3mf.py` samples the texture at each VERTEX, quantises the vertex, and
gives a face the majority of its three vertices. Measured on a 768,408-face
model with a 4096x4096 texture:

    texels per face .............................. 21.8
    samples actually used ........................  3  (the corners)
    faces where the 3-corner majority differs from
      a 24-sample area mode ......................  2.43%
    faces with a colour boundary running through them . 12.25%

**~22 texels of evidence per face are reduced to 3 corner samples and a vote.**
The faces that change are exactly the ones carrying boundaries and fine
features -- eyes, a tilak line, the gold trim on a robe. That is where a viewer
looks.

`paint_exact.py` instead scatters K area-uniform barycentric samples over each
face of the WATERTIGHT mesh, finds the nearest triangle of the textured GLB for
each sample, projects it into that triangle's barycentric coordinates to get its
own UV, reads the texel, snaps to the palette, and takes the mode. The mode of
area-uniform samples is an AREA majority, not a corner vote.

Measured on the same model, per-vertex vs paint_exact: the robe's scattered dark
streaks disappear, the gold trim resolves as a continuous line instead of a
broken dashed one, and the tilak becomes a clean shape. Runtime 20 s.

### Where the useful detail stops -- it is the nozzle, not the texture

    median face edge .... 0.288 mm
    nozzle .............. 0.200 mm
    -> faces are 1.44x the finest bead the printer can lay

So **sampling more texels per face recovers real detail, but SUBDIVIDING past
about 2x cannot** -- the printer cannot place a colour boundary finer than its
own bead. K = 12..24 is the useful range. This is why the answer to "paint it
pixel by pixel" is more samples per face, not more faces.

### The cost of exactness, and the cleanup

Resolving honestly also resolves detail that is *printable but ugly*:

| | colour components | under 10 faces |
|---|---|---|
| per-vertex | 517 | 309 |
| paint_exact | **7,382** | **6,605** (1.74% of the model) |

A 10-face patch here is ~0.9 mm across, which a 0.2 mm nozzle CAN print -- so
these are genuine fabric grain, not noise. Whether you want them is aesthetic,
and on a devotional figurine rendered in 5 filaments the grain reads as the
speckle EXP-023 and EXP-032c spent effort removing. `--open` on the affected
slots takes it back out (1457 -> 198, 1539 -> 12, 611 -> 77), which is the
version to ship.

### Two bugs worth keeping

1. **glTF's UV origin is TOP-LEFT -- there is no V flip.** A hand-written
   sampler that flips V reads a different chart of the atlas and produces a
   chaotic patchwork that looks like a quantisation failure but is not. Use
   `glbread._sample`, do not write a second sampler.
2. **Nearest-FACE matching is not nearest-VERTEX matching.** The per-vertex path
   works because the two meshes share vertices to 0.0000 mm. Face centroids do
   not correspond: same face COUNT, different ORDER (measured mean centroid
   delta 0.427 on a unit-normalised model). The projection into barycentric
   coordinates is what makes face matching safe.

### EXP-034b -- the live test caught a regression the unit checks could not

Running `paint_exact.py` across all three real jobs (not one) immediately found
a fault that every programmatic check passed: verify PASSED, watertight,
render ok -- and the figure came out **without its silver saree border and
without eye whites**, plus the reddish ombré hair that EXP-030 had removed.

**Cause:** the art-derived palette had **no slot above L=82**. Measured, the art
is **2.96% near-neutral light** (mean RGB 226,218,218 -- the silver trim and the
sclera), but that family sits close in Lab to the large pale lavender mass and
saliency damping alone was not enough to stop it being merged in.

**Fix:** reserve a slot for a near-neutral EXTREME the art actually contains.
A family qualifies when it is at least `--min-family` (0.5%) of the art AND no
cluster lands within `--family-de` (20) of it; then the palette is clustered at
n-k and the family means are appended. On this subject it reserves one LIGHT
slot and the border, necklace, earrings and sclera all return.

**Why the live test mattered:** the failure is invisible to every structural
check. Nothing was malformed -- the file was watertight, verified and rendered.
The only way to see it was to run the real thing on more than one subject and
LOOK. One model is not a test of a tool that claims to be universal.

**Known and correct:** the hair keeps its reddish ombré, because the ART has it.
This tool is faithful to the art by design; the all-black hair on an earlier job
was a deliberate DEVIATION from the art that the client asked for. Faithfulness
and what the client wants are not the same thing, and the tool should not
silently choose.

Live test results, three subjects, all passed and watertight:

| job | texels/face | faces with a boundary | time |
|---|---|---|---|
| livetest (saree) | 11.5 | 1.0% | 147 s |
| teja (seated, idol) | 19.7 | 6.2% | 95 s |
| rayaru (seated, book) | 21.8 | 32.8% | 79 s |

The boundary percentage tracks how busy the texture is, and is a useful read on
how much a subject will gain from per-face sampling over corner votes.

---

## EXP-035 -- the cost that matters is TOOLCHANGES PER LAYER, not speckle

The client named the real objective: **a multi-filament printer changes tools
per layer, and one stray face of a fifth colour in a layer costs a full
load-purge-purge cycle** -- paid in full whether that colour covers half the
layer or a single triangle. The purge is also what bleeds colour into its
neighbour, so stray colour costs time AND evenness.

That reframes every cleanup decision in this log. `--open` was tuned to make
renders look clean; the thing actually worth minimising is the number of
(colour, layer) cells that exist at all.

**Measured**, 120 mm seated figure, 0.1 mm layers, 5 filaments:

    layers with geometry ......... 1,201
    mean filaments per layer ..... 3.75      max 5
    layers needing >= 4 .......... 69.4%
    toolchange lower bound ....... 3,297

At 15-25 s per change that is **13-22 hours of the print spent switching**.

**Where it goes:** 18.2% of all present (colour, layer) cells hold 25 faces or
fewer. Dropping cells under a threshold:

| threshold | toolchanges | vs baseline | surface changed |
|---|---|---|---|
| <= 2 faces | 3,015 | -8.6% | 0.010% |
| <= 25 faces | 2,478 | -24.8% | 0.124% |
| <= 50 faces | 2,341 | -29.0% | 0.209% |

**A quarter of the toolchanges buy one eighth of one percent of surface.**

### `optimize_toolchanges.py`, and why it protects the eyes by itself

A face is wasteful only when its colour is thin in **every layer that face
touches**. A feature that is small in area but lives in layers where its colour
is used anyway -- eyes and brows, in the layers that also carry hair or a bead
necklace -- costs no extra toolchange and is kept. That falls out of the cost
model; no special case was needed. Measured: the dark slot went 23.70% ->
23.74% of faces, i.e. the eyes were untouched.

### The failure that needed a second criterion

At `--min-faces 50` a **forehead tilak was cut down to a dot.** A thin VERTICAL
feature -- a tilak, a sacred thread, a nose ridge -- has few faces in any single
layer while being a coherent feature across many, so a purely per-layer test
truncates it from the top down.

**Fix: `--keep-component` (default 150).** Never touch a face belonging to a
connected component that is a real feature in its own right. With
`--min-faces 100 --keep-component 150`: 4,160 faces rescued, tilak fully
restored, and still **24.7% fewer toolchanges for 0.192% of surface**.

**Concluded:** per-layer cost and per-feature coherence are different axes and
both are needed. Judging colour only by how much of a LAYER it occupies
destroys anything tall and thin; judging only by component size keeps scattered
specks that each cost a toolchange. Use both, and when a feature disappears
raise `--keep-component` rather than lowering `--min-faces`.

---

## EXP-036 -- one mesh, two encodings: Bambu and Snapmaker are not interchangeable

The client prints on BOTH a Bambu and a Snapmaker U1, and reported that the
Bambu files "won't show colours" on the U1. That is a real format split, not a
setting:

| encoding | written by | read by |
|---|---|---|
| `<m:colorgroup>` per-triangle index (3MF Materials Extension) | `colorize_3mf.py`, `paint_exact.py` | **Bambu Studio, OrcaSlicer, PrusaSlicer -- all of them** |
| `paint_color` per-triangle attribute + `project_settings.config` | `colorgroup_to_painted.py` | Bambu Studio natively |
| `slic3rpe:mmu_segmentation` | PrusaSlicer / Orca painting | PrusaSlicer, OrcaSlicer |

Snapmaker's slicer is an **OrcaSlicer fork**. Orca does read both
`mmu_segmentation` and Bambu-style `paint_color`, but cross-loading a Bambu
PROJECT into an Orca fork is exactly where colours get reported lost, and
plates/colours are known to break in the other direction too.

**The standard `<m:colorgroup>` 3MF is the one every slicer accepts natively** --
it is what produced the "Standard 3mf Import color" dialog on the client's own
U1, with the colour intact. So that is the Snapmaker deliverable; the
`paint_color` project is the Bambu deliverable; and both are the SAME MESH,
written twice.

**Layout, P2 keeps its own tree so the two pipelines cannot overwrite each
other:**

    projects/<job>/
      models/                     P1 output, plus the GLB + geometry that BOTH
                                  pipelines read (Tripo credits -- never copied)
      p2/
        work/                     intermediates
        models/
          snapmaker_u1/           standard 3MF + OBJ/MTL fallback + README
          bambu/                  paint_color project + README

**The OBJ fallback must be regenerated, not copied.** The OBJ `paint_exact.py`
writes carries the ASSIGN palette -- the model's baked tones used for gathering
regions -- not the art's clean colours. Copying it ships the wrong colours in
the one file that exists to be a fallback. It is rewritten from the FINAL
relabelled mesh instead; verified by reading the .mtl back (`Kd 0.176471
0.054902 0.007843` = `#2D0E02`, the art colour).

---

## EXP-037 -- Bambu DISCARDS a foreign project's palette; ship the standard 3MF

Shipped a `paint_color` Bambu project as the "Bambu" deliverable. The client
opened it and the figure was in completely wrong colours, with **no filament
picker**.

**Cause, and it is stated plainly by the slicer itself:**

    "The 3mf is not from Bambu Lab, load geometry data and color data only."

Bambu Studio refuses project settings from a file it did not author. The
`filament_colour` we write into `Metadata/project_settings.config` is
**discarded**, so the `paint_color` codes -- which are slot INDICES, not
colours (EXP-032) -- index whatever spools happen to be loaded. And because it
loads as a project, the **"Standard 3mf Import color" dialog never appears**,
so there is no chance to map them.

**The standard `<m:colorgroup>` 3MF is the right file for Bambu too.** It is
not recognised as a project, so Bambu shows the import dialog, asks for the
number of colours, and lets the client map each to a filament. That dialog is
the feature, not an inconvenience.

`paint_color` is only useful when the palette is ALREADY loaded in the right
slot order -- so it moved to `bambu/paint_color_advanced/` with that written on
it. Both folders now hold the standard 3MF.

**Lesson:** a vendor-native format is not automatically the better one for that
vendor. What matters is which path preserves the client's ability to map
colours; here the generic format does and the native one does not.

## EXP-038 -- ICM smoothing removes leaks WITHOUT eroding features

EXP-023 measured a majority filter as strictly worse for fringe. That result
stands, and the reason is now clear enough to fix: a majority filter **discards
the face's own evidence** and votes purely on neighbours, so anything narrower
than its window erodes.

`paint_exact.py --smooth LAMBDA` keeps the evidence. Each face has its K
texture samples' votes per palette entry; iterated conditional modes then
minimises

    (samples against a label) + lambda * (neighbours against that label)

A face with strong evidence outvotes its neighbours and survives; a lone speck
-- weak evidence, every neighbour disagreeing -- flips. Measured on the saffron
figure, 768,408 faces:

| lambda | components | tiny (<10 faces) | toolchanges |
|---|---|---|---|
| 0 | 7,382 | 6,605 | 3,380 |
| 4 | 3,801 | 3,092 | 3,229 |
| 8 | **3,149** | **2,493** | 3,147 |

Chained with `optimize_toolchanges.py`: **components 2,483, tiny 1,895,
toolchanges 2,521** -- 66% fewer components and 25% fewer toolchanges than raw
per-face painting, with the tilak, the eyes and the brows all intact (checked
by rendering, not by the numbers).

**The two tools fix different things and both are needed.** Smoothing removes
scattered specks and ragged boundaries but barely touches toolchanges (3,380 ->
3,147), because a smoothed speck is still a speck in that layer. The toolchange
optimizer removes colour that costs a tool swap but contributes nothing, and
does not tidy boundaries. Run smoothing first, then the optimizer.

## EXP-039 -- three looks, and why the eye rule must be per-style

Clients want different looks, and the difference is not cosmetic once it
reaches the printer:

| style | base | proportion pass | eyes |
|---|---|---|---|
| Pixar | `pixar` | `proportion_fix` (head ~40%) | oversized, big white sclera |
| Realistic | `pixar` | **none** | **natural size, true to the photo** |
| Funky | `funko` | `proportion_fix` | oversized, flat graphic blocks |

Two things this got right that are easy to get wrong:

1. **Realistic must FORBID big eyes, not merely omit the instruction.** The
   base pixar prompt drifts toward large eyes on its own; silence is not a
   constraint. `styles.py` states the natural-size rule explicitly.
2. **Realistic must skip the proportion pass entirely.** That pass exists to
   enlarge the head to ~40% of frame, which is precisely what a realistic
   figurine must not do.

The eye rule is also restated in the SECOND pass (`keep_prompt`), because a
proportion pass that is only told "keep the face" will quietly re-stylise the
eyes it was not told to protect.

---

## EXP-040 -- production polish: five optimisations, two of which were wrong

Worked through five proposed optimisations, measuring each. **Two did not
survive contact with the measurement**, and that is the useful part.

### 1. Adaptive sampling -- CONFIRMED, and the probe size does not matter

Probe each face with 4 cheap samples; only faces whose probe DISAGREES get the
full 24. On the saffron figure **91.5% of faces settle on the probe.**

The important measurement is that accuracy is flat in probe size:

| probe | time | differs from full budget |
|---|---|---|
| 4 | 15.8 s | 1.253% |
| 6 | 18.3 s | 1.252% |
| 8 | 22.8 s | 1.236% |
| 12 | 26.9 s | 1.246% |

**The residual 1.25% is Monte-Carlo variance on boundary faces, not an error
in the shortcut** -- if the probe were too small, raising it would close the
gap, and it does not. So probe 4 is correct and 40% faster than probe 12.

### 2. "Replace --open with MRF smoothing" -- WRONG, they are complementary

| variant | components | tiny <10 | toolchanges |
|---|---|---|---|
| `--open` only | 3,441 | 2,788 | 3,315 |
| `--smooth` only | 3,487 | 2,804 | 3,159 |
| **both** | **1,817** | **1,243** | **3,105** |

They remove different things: `--open` removes what is THIN (morphological),
smoothing removes what is WEAKLY EVIDENCED (energy). Either alone leaves about
twice the components of both together. **Replacing would have lost half the
benefit.** Run smoothing first, then open.

### 3. "Derive the --open radius from the nozzle" -- WRONG PREMISE, but it
### exposed a real portability bug

Measured, at 120 mm and a 0.2 mm nozzle:

| model | faces | mean face | one bead |
|---|---|---|---|
| rayaru | 768,408 | 0.0556 mm² | 0.72 faces |
| raya | 850,678 | 0.0628 mm² | 0.64 faces |
| livetest | 1,460,536 | 0.0145 mm² | 2.77 faces |

**A single face is already wider than one bead**, so the physical floor is ~1
face and the nozzle cannot be what sets the radius. The radii come from texture
noise and toolchange economics instead.

But the same table shows the real defect: **face area varies almost 4x between
models, so every threshold expressed in FACES means something different on each
one.** `--open 3` is 1.07 mm on rayaru and 0.55 mm on livetest. Fixed by
expressing thresholds in millimetres and square millimetres and converting per
model: `--open-mm`, `--min-area`, `--keep-area`. The area-based defaults
reproduce the hand-tuned face counts on the model they were tuned on (99 vs
100, 144 vs 150) while now transferring correctly to the others.

### 4. Auto slot count from the error knee -- CONFIRMED

`--auto-slots 5-11` sweeps and takes the knee. Note the curve is **not
monotonic** -- n=7 scored worse than n=6 -- because k-means lands in different
local optima at different k. So the rule takes the LAST slot count whose
marginal gain clears a threshold, not the first drop.

### 5. Boundary-only subdivision -- DECLINED on the numbers

Face edge 0.358 mm against a 0.2 mm bead: boundaries are placed to **1.79
bead-widths** today, and one subdivision reaches 0.89 -- below the bead, where
further precision cannot be printed. So the entire available gain is a factor
of 1.79 and it runs out after a single level, for **+99% faces** on a
boundary-only split (768k -> ~1.53M). Not worth it. The remaining visible
sawtooth is already sub-nozzle.

---

## EXP-041 -- stop sampling: rasterise every texel

Monte-Carlo sampling has an irreducible floor. Measured: the disagreement with
a full sample budget stayed at **1.253 / 1.252 / 1.236 / 1.246 percent** for
probe sizes 4 / 6 / 8 / 12. **Raising the sample count does not close it**,
because the residual is sampling noise on boundary faces, not a shortage of
samples.

So do not sample. `paint_exact.py --exact` RASTERISES each UV triangle of the
colour mesh into the texture grid: every texel a triangle covers is enumerated
exactly once, its 3D position recovered from its barycentric coordinates, and
its vote given to the nearest face of the watertight mesh.

Measured on the saffron figure: **10,772,602 texels used** (of 16.8M -- the
rest is atlas padding), 99.74% of faces receive at least one texel, 37 s.
1,983 faces are smaller than a single texel and fall back to sampling, which is
the honest handling: a face too small to contain a texel centre still needs a
colour. **Two runs are byte-identical** -- there is no RNG left in the path.

Against the 24-sample run it differs on 1.79% of faces and finds more genuine
detail (8,797 components vs 7,384), which is the point: those are the boundary
faces where sampling was guessing.

### The bug, and why it looked like a UV bug

First attempt produced a **chaotic patchwork** identical in appearance to the
EXP-034 V-flip failure. The cause was different and worse:

> The rasteriser assigns each texel to the nearest face of the WATERTIGHT mesh.
> The KD-tree already in that file indexes the COLOUR mesh. **Both meshes have
> the same face count and a different order** (EXP-034 measured mean centroid
> delta 0.427 on a unit-normalised model), so using the wrong tree silently
> scatters every texel onto an unrelated face.

It does not crash, because the index is in range. It is only visible by looking
at the render. `selftest_p2.py` now asserts that exact output is coherent --
boundary edges under 25% of all edges -- which fails loudly on this class of
bug, and that two exact runs are identical.

**Same face count is not the same face order.** That fact has now caused two
separate bugs in this file; it is the single most dangerous assumption here.

### The full quality chain

| stage | components | tiny (<10) |
|---|---|---|
| raw exact | 8,797 | 7,999 |
| + smooth 8 + open | 2,201 | 1,683 |
| + toolchange optimiser | **1,758** | **1,286** |

Toolchanges 3,085 -> 2,524. Exact is now the default in `figurine2.py`: the
client would rather wait than accept a variance no sample count removes.

## EXP-042 -- P2 now has its own offline test suite

`selftest.py` covers P1 and is untouched. Nothing covered P2, which meant any
change to `glbread` or `meshutil` could break the whole colour path silently.
`selftest_p2.py` adds **44 offline checks**, no keys and no credits, chosen to
catch the bugs actually hit while building it:

- output is coherent rather than a patchwork (the V-flip and the wrong-KD-tree
  bugs, both of which produced valid-but-scrambled files)
- exact mode is deterministic
- relabelling moves NO face between slots -- only renames
- a wrong-length palette is refused
- the optimiser still writes its output when it has nothing to do (a no-op that
  writes nothing becomes a missing-file failure two steps later)
- `--protect` keeps every face of a slot
- winding is consistent and no non-manifold edge survives repair
- Realistic FORBIDS enlarged eyes and skips the head-enlargement pass; Pixar
  and Funky demand them; every style forbids ombre hair

Two real bugs were found by writing the tests, not by using the tool: the
optimiser wrote no file on a no-op, and there was no way to disable the
component rescue from the command line.

---

## EXP-043 -- the colour stage is NOT style-neutral

First live end-to-end run of the Realistic look (raw phone photo -> render ->
Tripo -> P2). Two faults, and both come from one wrong assumption: that a
painting setting tuned on one look transfers to another.

### The eyebrows vanished

`--open-mm 0.7` is portable across mesh DENSITY -- that was EXP-040's fix. It is
NOT portable across figure STYLE:

    realistic figure: 0.158 mm faces -> radius 4 -> erases anything under 1.26 mm
    chibi figure:     0.358 mm faces -> radius 2 -> erases anything under 1.44 mm

Both erase roughly the same MILLIMETRES, which is the point of the mm radius.
But an eyebrow on a chibi head is ~3 mm thick and on a realistically
proportioned head about 1 mm. **The same physical radius is harmless on one and
erases the feature on the other**, because the FEATURE scaled with the style
while the radius did not.

### The bindi vanished

`--min-area 5.5 mm2` was tuned on a chibi. On the realistic head it removed the
bindi and the sindoor along with the speckle. At 1.0 mm2 the red slot resolves
to exactly 3 components -- lips, bindi, sindoor -- with zero specks, and still
24.9% fewer toolchanges.

### Fix: a painting template per look

`styles.PAINT` carries slots, smooth, despeckle, min_area, keep_area and opens
for each of the four looks, and `figurine2` detects the look from the model name
and applies it. Realistic and Statue do not open at all; Funky, which is
deliberately flat, smooths harder and cleans more aggressively.

## EXP-044 -- despeckle: islands are not fringes

The toolchange optimiser correctly KEEPS a skin-coloured speck sitting on a
saree: skin is already loaded in that layer for the arms, so the speck costs no
toolchange. It is still a visible leak. Measured: 649 tiny skin islands and
1,158 tiny light islands survived the toolchange pass and were plainly visible
on the garment.

EXP-023 rejected a minimum-component-size filter, and that still stands **for
fringes** -- a fringe is a thin band along a real boundary, and deleting it by
size also deletes narrow features. An ISLAND is different: a component
completely surrounded by ONE other colour is unambiguous, and absorbing it
cannot erode a boundary because there is no boundary to erode.

`--despeckle MM2` absorbs only those. Measured: 4,130 islands removed, total
components 2,927 -> 1,031, tiny(<10) 2,619 -> 789, for 0.489% of area.

**The bug found by the test suite:** despeckle ran before the `--protect` logic,
so a protected slot could still be despeckled. A caller asking for a slot to be
left alone does not mean "except the small parts of it".

## EXP-045 -- Statue, and testing a style by its NAME

Added a fourth look: a portrait bust, head and shoulders, matte painted,
realistic proportions.

`keep_prompt()` chose the eye rule with `if name == "realistic"`, so **Statue --
which explicitly forbids enlarged eyes -- would have had the big-eye rule
restated in its second pass**, undoing its own instruction. The menu card had
the same bug and displayed "oversized eyes" for Statue.

Both now test the STYLE (does its prompt contain the natural-eye rule?) rather
than its name. Adding a fifth look cannot reintroduce this. `selftest_p2.py`
covers it: 55 checks, including that every look has a painting template and
that no natural-proportion look opens its dark slot.

---

## EXP-046 -- a bust is nearly all face, and 4 slots cannot pay for one

First Statue print came back with distorted eyes and broken eyebrows. The
4-slot palette was:

    #3C2B25  50.36%   dark BROWN -- hair AND brows AND lashes AND irises
                      AND every facial shadow
    #BF7B4E  13.82%   skin
    #A889A2  33.60%   garment
    #E5D9D4   2.23%   light

**Measured on the model**: of everything darker than L=32, **28.35% was
genuinely low-chroma dark (hair, brows, lashes) and 23.41% was CHROMATIC dark
(shadowed skin)**. Both landed in the same slot, so shadow printed as hair and
the eye sockets and brows smeared into it.

### `--black-chroma` was the obvious fix and it was WRONG here

Barring the darkest slot above chroma 8 took it from 51.35% to 29.31% -- almost
exactly the 28.35% measured as real hair, so the gate worked as designed. **The
render was much worse**: this hair is warm dark BROWN, so a large part of it is
itself chromatic, and barring it pushed it to the next-nearest slot -- the mauve
garment. The hair came out streaked with lavender and the brows disappeared.

That is EXP-027's rule again, from a third direction: **`--black-chroma` is only
safe when a mid-dark slot exists for the barred vertices to land on.** With
four slots there is no such slot, and the next-nearest is a garment colour.
Default stays 0; the flag exists for palettes that have somewhere to catch.

### What actually fixed it

1. **Five slots, not four.** A full figure can spare a slot; a bust cannot,
   because it is nearly all face. The fifth slot gives black its own home and
   brought back the lips and sindoor.
2. **`hair_black`: print the darkest slot as true black.** The texture's dark
   is `#3C2B25`, a muddy brown, and a client reads faded brows. This changes
   only the PRINTED colour -- gathering still uses the model's real tone, so no
   face moves between slots (EXP-032). It is now on for every look.

**Still not fixed, and it cannot be here:** the eye whites. The art has 1.299%
light-neutral in the face; the model has **0.003% -- 13 vertices**. EXP-029
again. No palette recovers what the bake destroyed.

## EXP-047 -- house rules belong in every prompt, not in each style

Four constraints are not matters of taste, they are filament constraints, so
they now appear in EVERY look rather than being remembered per style:

| rule | why |
|---|---|
| hair FULL BLACK, no ombre | a gradient cannot be printed; lighter tips land in the skin slot and print as stray skin-coloured strands (EXP-030) |
| clothing FLAT SOLID colour | shaded fabric drags every fold toward the dark end, which is what put facial shadow in the hair slot (EXP-046) |
| eyes a crisp graphic shape | an eye that is merely shaded disappears at a handful of filaments (EXP-029) |
| brows the SAME black as the hair | otherwise they half-land in the skin slot and break up |

Pinned by 20 checks in `selftest_p2.py`, so a fifth look cannot be added
without them.

`figurine2` also grew **step 9, the Tripo build**, which P2 was missing
entirely -- until now the only way to build a model was to call
`gen_textured_for_color.py` by hand, which meant the approval gate lived in the
operator's memory rather than in the tool. It now refuses on an empty
`approved/`, states the cost before spending, and skips models whose halves are
already on disk.

---

## EXP-048 -- four more house rules, all of them filament constraints

Added to every look's prompt, for reasons that are about the printer rather
than taste:

**Iris BLACK, never brown.** A brown iris sits a few shades from skin, so it
quantises into the skin slot and the eye loses its centre. This is the same
failure as EXP-046's shadow-into-hair, at the other end: two things that look
different to a human are neighbours in Lab.

**All jewellery ONE flat gold, the same gold as the border.** Necklace,
earrings, bangles and trim then share a single filament instead of spending two
or three. On a 5-slot budget that is the difference between having a slot for
the eyes and not.

**Border a PLAIN LINE, no motifs.** A woven pattern is finer than the nozzle,
so it cannot print; it survives only as noise, and every speck of it costs
toolchanges (EXP-035). It must not be in the ART at all -- removing it
downstream is strictly worse than never generating it.

**Finish: a photographed painted PRINT, not a digital render.** No gloss, no
specular, no rim light, no subsurface glow. Baked shading is what drags a
region into the wrong filament (EXP-022, EXP-046), and a glossy CGI render
bakes far more of it than a matte one. The cheapest place to remove shading is
before it is ever baked.

Measured on a bust re-rendered with these: jewellery came back as flat gold
matching the border, the scalloped border became a plain line, the iris went
visibly darker, and very-dark pixels fell 26.66% -> 20.79% of the subject as
the glossy dark shading went away.

**Honest limit:** the iris is much darker but GPT-image-2 still renders a very
dark brown rather than true black. It is now dark enough to quantise into the
black slot, which is what matters for the print, but the prompt does not fully
force it.

---

## EXP-049 -- a global tone alignment mis-maps small saturated regions

The statue printed with skin-coloured jewellery even though the palette had a
gold slot holding 1.78% of faces. The slot existed; it was simply the wrong
gold.

**Measured on the model**, inside the warm hue band:

| | chroma | share | mean | height on the bust |
|---|---|---|---|---|
| face skin | 34-54 | 13.64% | `#C3894B` L62 C44 | 0.40-0.76 (the face) |
| jewellery | 56-72 | 2.83% | `#DCB33C` L75 C63 | 0.08-0.47 (necklace, border) |

They separate cleanly on chroma AND on height. But the palette's gold slot was
`#D0C08D` -- **L78 C28, a pale low-chroma cream**. The real gold at C63 is
nearer the skin slot than that cream, so every jewel landed on skin.

**Why the derivation produced a cream.** `palette_from_input` clusters the ART
and then maps the result into model-tone space with a Reinhard transfer, which
matches the mean and standard deviation per Lab axis over the WHOLE surface.
That is right for large regions and wrong for a small saturated one: a global
affine cannot preserve a 2.83% outlier that sits far from the distribution's
centre. The art's border is a pale gold; the model's baked gold is far more
saturated; the global shift moved it nowhere near enough.

**Fix used:** measure the region on the MODEL and use that tone for the assign
slot -- `#DCB33C` instead of `#D0C08D`. Jewellery and border then gather
correctly and print as one gold, and toolchanges stayed flat (2,258).

**The general rule:** when a small, highly saturated region prints as its
neighbour, do not adjust the cleanup and do not add a slot. Check the ASSIGN
colour for that slot against the tone the region actually has on the model. A
global alignment is a good default and a poor guarantee.

**Not yet automated.** The tool prints the coverage of each slot but not
whether a slot's assign colour is near anything on the model. A check for
"assign colour with no surface within dE X" would have caught this before the
slice, and is the obvious next safeguard.

## EXP-050 — derive the palette from the MODEL, not the art

Clustering the art and pushing those colours onto the model with one global
Reinhard transfer assumes a single affine map can undo Tripo's bake. It cannot.
Measured on the statue, five slots:

```
#262324  assign #13191D   38.22% of surface
#AA3930  assign #93252A    0.21%   <-- NOT REPRESENTED
#A48AB6  assign #8875A2   46.30%
#D19353  assign #B27D4C   15.18%   <-- DEAD SLOT, dE 26 from its own members
#CEC9CE  assign #AAAFB8    0.10%   <-- NOT REPRESENTED
```

Three of five filaments were idle or painting the wrong region, and every face
they should have owned was scavenged by a neighbour. **That scavenging is what
a colour leak is.** It is not a smoothing parameter.

`--from-model` inverts the derivation: cluster the model's own tones weighted by
surface area, so a slot is by construction the centroid of surface that exists —
it cannot be unrepresented and cannot sit far from its own members. The art
still decides the *printed* colour: each model slot is pushed into art space and
matched to the nearest clean art colour, greedily and one-to-one so no two slots
claim the same filament. Same art, same model, same five slots:

```
#252324  assign #212120   38.94%
#82442C  assign #AC4433    0.80%
#9980AA  assign #977DAF   45.94%
#D9D4DA  assign #AB9691    0.49%
#D09353  assign #CB954B   13.83%
```

Mean ΔE over the whole surface **9.0 → 5.3**; no unrepresented slot; the gold
now gathers 13.83% and prints gold instead of being the dead slot. Default for
all four looks via `PAINT[*]["pal"]`.

Two failed attempts are worth keeping. **Unconstrained Lloyd refinement** in
model space fixes the dead slot but lets a slot whose art colour is absent from
the model migrate onto the nearest region that exists — the art's red walked
onto skin and would have printed a red face. Hence `--refine-de` (18) caps the
displacement. **Inverting the alignment** to recover the print colour is worse
still: it maps the model's baked tone back into art space, reintroducing exactly
the distortion the print palette exists to avoid, and printed a face in bright
gold. The print colour must stay the art's clean colour.

## EXP-051 — gold and skin are the same colour, and that is a render defect

Complaint: "the border and jewelry got skin colour not gold". The measurement
says the painting was correct and the *art* was wrong.

Gold and skin occupy the same corner of Lab — both warm, both mid-to-light —
and are separable only by chroma: skin around 25, a real gold around 55. On the
model, everything with C≥40 in hue 50–105° came to **12.66% of area, and 99.9%
of it landed in one slot**, because Tripo had baked the skin at C=48, h=73. The
art itself was worse: of every warm pixel, **80.3% fell inside a single 10-wide
chroma band** (C 40–50). One peak, not two.

No palette can separate two colours that are identical. The fix is upstream, in
the prompt: the house rule now demands a deep antique gold "CLEARLY DARKER AND
MUCH MORE SATURATED THAN THE SKIN". Re-rendering with that rule produced visibly
gold jewellery and a gold saree border on the first attempt.

**Three attempts at an automatic check all failed, and the check was removed.**
Worth recording, because each looks reasonable:

1. *How concentrated are the warm pixels in chroma?* Flat skin is exactly what
   the house rules demand, and flat skin CONCENTRATES the warm pixels — so a
   good render scores like a bad one. Failing art 80%, fixed art 74%.
2. *How much warm surface sits well above the modal chroma?* Backwards. The
   fixed render's gold differs from skin mainly in LIGHTNESS, not chroma, so
   this passed the failing art (1.32%) and flagged the good one (0.13%).
3. *Split the warm pixels into two Lab modes.* Finds lit skin versus shaded
   skin, not skin versus gold. Failing art ΔE 22.6 with the smaller mode at
   30.6%; fixed art ΔE 21.3 at 41.0% — indistinguishable.

Telling gold from skin requires knowing which pixels *are* jewellery, which is
segmentation, not colour statistics. `palette_from_input.py` now reports the
warm region's size, lightness and chroma and renders **no verdict**: a check
that tells you to re-render good art is worse than no check. A human glancing at
the render settles it in a second and is never wrong.

## EXP-052 — decimate to the nozzle, and only before painting

Bambu Studio pops "Simplify model" above one million triangles; Tripo returns
~1.5 M. The useful criterion is not a round number but the **bead**: a 0.4 mm
nozzle averages away anything finer, so

```
target = faces * (median_edge / nozzle) ** 2
```

The statue measured a median edge of 0.183 mm — 2.2× finer than the bead —
giving 311,818 faces, a 79% cut and far more conservative than Bambu's own
suggestion of 124,938. Repainting on it:

| slot | 1,488,656 faces | 311,814 faces |
|---|---|---|
| `#111111` | 38.95% area | 38.93% |
| `#82442C` | 0.76% | 0.71% |
| `#9980AA` | 46.02% | 46.10% |
| `#D9D4DA` | 0.41% | 0.34% |
| `#D09353` | 13.86% | 13.93% |

Largest deviation 0.08 percentage points, and the rendered heads are
indistinguishable at the eyes, brows, ear and earring. The decimated file is
also *cleaner*: `verify_3mf.py` reported `non_manifold=138` on the full mesh and
`ok watertight` on the thinned one.

Decimation happens **before** painting. Decimating a painted mesh drags colour
boundaries by up to one edge length, which is the leak the pipeline exists to
remove; `decimate_3mf.py` says so and drops colour rather than move it unless
`--remap-colour` is given explicitly.

## EXP-053 — a 24-hour print was one filament setting, not the model

A single 120 mm bust estimated 1d0h42m. Two figures on one plate — more
material (209 g vs 145 g) and 44% more filament changes (1,580 vs 1,096) —
estimated 11h02m. Same printer, same PLA, same 600 layers at 0.2 mm.

**Two explanations were argued from the slicer panel and both were wrong.**

*Mesh density.* The 1.49M-triangle file has 2,625 toolpath segments per layer at
a mean length of 0.086 mm, 85% of them under 0.15 mm. The decimated file halves
that (1,246 segments, 0.181 mm mean). Re-slicing it changed the estimate from
1d0h10m to **1d0h15m — five minutes slower.** Segment count was not the driver.
Dihedral angles also disproved the cornering variant: the dense mesh is smooth
(mean 3.41° between neighbouring faces, 2.9% of joints over 20°).

*Cooling slowdown.* Rejected on arithmetic — the layers run 137 s each and
`slow_down_layer_time` is 8 s. A limiter that low cannot stretch a layer that
long. (`slow_down_for_layer_cooling` is on and `slow_down_min_speed` is 20 in
*both* files, so it was never the difference anyway.)

**What the G-code said.** `gcode_time.py` broke both files down by feature:

| | statue | couple |
|---|---|---|
| inner wall | 382 m @ **17.8 mm/s** | 549 m @ **166.7 mm/s** |
| outer wall | 220 m @ **21.5 mm/s** | 322 m @ **139.5 mm/s** |
| support | 153 m @ **17.7 mm/s** | 393 m @ **139.4 mm/s** |
| prime tower | 92 m @ **17.4 mm/s** | 116 m @ **187.0 mm/s** |
| time at 15–30 mm/s | **91.8%** | 1.1% |
| time over 120 mm/s | 1.3% | **58.1%** |

Every feature clamped at the same speed is a global cap, not geometry. Diffing
the two embedded configs (93 settings differ) found it:

```
filament_max_volumetric_speed
    statue: 1.6 (all ten slots)
    couple: 12,12,12,12,21,21,21,21
```

1.6 mm³/s ÷ (0.5 mm line × 0.2 mm layer) = **16.0 mm/s**, against a measured
17.8. The cap *is* the print speed. Raising it to 12 takes the extruding portion
from 18.3 h to 2.4 h, roughly 24 h → 7 h; the 4.6 h of toolchange and travel do
not scale with it.

**The lesson for this pipeline:** slicer panel totals are four numbers and
cannot distinguish these causes. Export the G-code and measure. Print time is
also not evidence about the model — two rounds of mesh work were spent on a
symptom that lived entirely in a filament preset.

## EXP-054 — five colours on four toolheads, and what it exposed

Question: can the saree filament be swapped for white once the dress is done?
That works only if the two never appear in the same layer. Measured on the
statue, they did — and the reason was not the eyes:

```
#D9D4DA  "eye whites"   spanned 4.0 - 104.9 mm
     below 56 mm (the saree)   59.6% of its area
     neck / lower head         20.2%
     face and eyes             20.2%
```

**Only a fifth of the eye-white filament was at the eyes.** Sixty percent was
speckle scattered across the saree. The lips/bindi slot was no better: 19.1% at
the face, 65.5% on the neck. These survived despeckling because they are diffuse
fringe, not isolated islands — `optimize_toolchanges.py` removes components
below an area threshold, and a thousand single faces spread over a torso is not
a component.

`confine_slot_z.py` gives every face of a named slot outside a height band back
to its neighbours, by majority vote over shared edges, iterated until absorbed.
Confining `#D9D4DA` to 60–121 mm removed 2,367 faces, 59.8% of the slot:

```
BLUE  (saree)         0.0 -  55.8 mm   layers   1 - 280
WHITE (eye whites)   69.5 - 104.9 mm   layers 348 - 525
-> 13.6 mm / 68 clear layers between them
```

So one toolhead prints the saree to layer 280 and the eye whites from layer 348,
with the spool changed anywhere in between. Cost to the other slots: under
0.1 percentage points each.

Two things worth carrying forward. **A tiny slot is mostly leak until proven
otherwise** — check its height distribution before believing it paints what its
name says. And **height is a cheap segmentation**: a bust has its garment below
and its face above, so a Z band separates regions that colour alone cannot.

## EXP-055 — the "eye whites" slot was never eye whites

Following EXP-054, the white slot was confined to a height band so one toolhead
could print saree then eyes. Finding the right band exposed that there was
nothing to confine it to.

The slot is **139 separate pieces averaging 0.30 mm²** — at or under a single
0.4 mm bead — and the two largest together are only 23.9% of its area. Rendering
the slot in isolation (recolour everything else to flat grey) showed it
scattered along the hairline, temple, ear and brow ridge.

Two height bands were tried before the eyes were located properly. 94–103 mm
turned out to be the *hairline*. The eyes were found by looking for the irises
instead of guessing: small black islands whose border is mostly skin. The
largest is 16.39 mm², 303 faces, 77% skin-bordered, at **Z 92.0 mm**. Confining
white to 89–95.5 mm put it on the brow ridge and around the eye — never in it.

So the white filament prints specular-highlight speckle, not a sclera. This is
the upstream defect from EXP-029 showing up again: the art is 1.3% white and the
model texture only 0.03%. **Spending a filament and a spool change on it makes
the print worse, not better.**

Dropping to four slots instead: 2,268 toolchanges against 2,826, **19.7% fewer**,
and 2.89 filaments per layer against 3.35.

Generalisable: to find a feature's height, look for the feature, not the height.
An iris is identifiable as a small island of one colour bounded by another; a
band guessed from anatomy was wrong twice.

## EXP-056 — a greedy one-to-one pairing must be allowed to refuse

`--from-model` matches each model slot to the nearest clean art colour, greedily
and one-to-one. One-to-one means everything gets paired, and the last pair left
over can be arbitrarily bad. At four slots the model's red lips were handed the
art's near-white `#D9D4DA`, **dE 23 away** — the mouth would have printed almost
white. The dead-slot check flagged it, which is what it is for.

`--pair-de` (default 15) lets the pairing refuse: when the nearest available art
colour is further than that, the slot prints its own tone carried into art space
instead. On the four-slot statue two slots refused (dE 21 and dE 67), and the
lips went from `#D9D4DA` to `#C35737`.

## EXP-057 — when the art is already the figurine, do not regenerate it

A client supplied a finished Baby Krishna figurine render and asked for it in
five colours. Running it through Stage 2 was wrong twice over.

`-s pixar` ends with *"Full body, standing upright, facing the camera, weight on
both feet, arms relaxed at the sides"* — so it stood a seated Krishna up,
deleted the butter pot and removed the base. The colour brief was followed
exactly (five flat colours, brass pot, green feather) and the figure was still
gone. A `flatten` style was added that changes colour only and forbids touching
pose, props or composition; it is the right tool when art genuinely must be
restyled, but it was still the wrong answer here, because **the client's art was
already the deliverable**. Nothing needed generating.

`flatten_art.py` does it arithmetically: over-cluster the subject in Lab, assign
each cluster to a target slot, repaint every pixel with its slot's colour. Every
pixel keeps its position, so pose, props, base and silhouette are preserved by
construction rather than by asking a model nicely.

The interesting part is `--force`. Nearest-in-Lab is not the right assignment
when a filament budget is at stake:

- Sending the brown pot and base to **gold** (making them brass) frees a whole
  filament — but the dhoti is also gold and the pot rests against it, so the pot
  disappeared into the legs.
- Sending them to **black** instead reproduces the original's dark-pot-against-
  yellow-dhoti contrast, and costs nothing, because black is already carrying
  the hair.

Neither is what a distance metric picks. The choice depends on *which regions
touch each other*, which is a property of the composition, not of the colours.
Hence `--force #SRC=SLOT`, and hence showing the cluster-to-slot table before
committing.

## EXP-058 — colour a mesh you cannot texture, by transferring from one you can

A client already sells a printed figurine: they print their own mesh in white
and hand-paint it. Replacing the hand-painting must not mean replacing the mesh,
which is already validated on the plate.

Their file is **one fused shell with no texture** — 545,932 faces, no separate
bodies, so there is nothing to colour per-part and nothing for a filament
assignment to read. Tripo's `texture_model` chains off a previous Tripo task id
and will not texture an uploaded mesh, so the obvious route is closed.

What works: generate a textured donor from the reference art, then move only the
**colour** across. Every vertex of the client's mesh keeps its position and
gains the colour of the nearest point on the donor surface.

It stands or falls on alignment, so `transfer_color.py` searches rather than
assumes — the donor arrives Y-up and normalised while the target is Z-up in
millimetres, and the reconstruction's facing direction is unknown. Up axis
corrected, scale matched by height, yaw swept at 5° then refined, both
handednesses tried (glTF and 3MF disagree), winner by nearest-point RMS:

```
best yaw 261.8 deg, no mirror, RMS 1.46 mm = 1.5% of height
transfer gap: median 0.92 mm, 95th percentile 2.86 mm
```

The RMS is **reported and thresholded** — above 6% of height the tool says the
meshes are not the same shape and the file is not to be trusted, rather than
writing something that looks confident. Here 1.5% meant Tripo had reconstructed
genuinely the same figure, and the transferred result carries blue skin, black
hair, gold dhoti, brown pot and base, white butter, and eye whites that survive
far better than on the statue job.

Two things this settles for the pipeline:

**Feed Tripo the ORIGINAL art, never a posterised version.** Tripo infers shape
from shading; flattening the input to five colours first destroys the depth cues
and costs mesh quality. Colour reduction belongs at the paint stage, on the
model, where geometry carries the form — which is what P2 was built to do.

**Geometry can settle some regions for free.** The silhouette radius by height
showed a wide disc (r95 ≈ 35 mm) to 11 mm then a sharp drop: the base, 30.9% of
the surface, assignable with certainty before any colour exists. Above that
every height mixes materials, so geometry alone goes no further.

## EXP-059 — cross-mesh transfer has a feature-size floor, and it is the alignment error

The first `transfer_color.py` run looked clean in `render_3mf.py` and was a mess
in the slicer: ragged hairline, speckled jewellery, eyes reduced to fragments of
black, white and brown. Two separate mistakes.

**Mistake 1 — sampling instead of voting.** Each target face took the colour of
the single nearest donor vertex. With a 0.92 mm median gap between meshes, every
face near a colour boundary is a coin flip. Measured: 787 colour regions, 622 of
them under 1 mm², 16,484 disagreeing edges. Averaging the 12 nearest donor
points weighted by 1/distance, then ICM boundary regularisation at λ=14, then
despeckle with `--keep-area 0` (the previous 0.6 was *rescuing* exactly the
fragments that needed killing):

| | before | after |
|---|---|---|
| boundary edges | 16,484 | 11,913 (−27.7%) |
| colour regions | 787 | 349 (−55.7%) |
| fragments < 1 mm² | 622 | 224 (−64.0%) |

**Mistake 2 — believing `render_3mf.py` about small features.** The render is
low enough resolution that per-face speckle averages away. It is a check on
*region placement*, not on boundary quality. Measure boundary edges and
component counts; look at the slicer for the rest.

**The floor.** Smoothing did not fix the eyes and never could:

```
alignment error between the meshes : RMS 1.46 mm, median gap 0.92 mm
chibi iris on a 100 mm figure      : ~3 mm
pupil                              : ~1.5 mm
```

The error is **30–50% of the feature size**. Tripo reconstructed the figure to
within 1.5% of its height, which is excellent for a torso and useless for a
1.5 mm pupil. Cross-mesh transfer therefore has a hard floor at roughly **5 mm**:
above it, regions land correctly; below it, the result is noise, because the
correspondence was never accurate enough to carry the information.

Do not tune against this. State the floor, transfer what is above it, and leave
what is below it to a brush.

## EXP-060 — register the meshes properly; the "floor" was a fit I never did

EXP-059 concluded that cross-mesh colour transfer has a hard floor near 5 mm,
because the alignment error was 30–50% of an eye feature. The measurement was
right and the conclusion was wrong: **the error was not inherent, it was a fit
that had never been done.**

The coarse pass searched yaw and matched height. That is two degrees of freedom
out of seven. Adding trimmed ICP — point-to-point, Umeyama similarity so scale
is solved too, discarding the worst 25% of correspondences each round so a
feather the donor shaped differently cannot drag the fit:

```
coarse (yaw + height)   RMS 1.46 mm   median transfer gap 0.92 mm
+ 40 ICP iterations     RMS 0.87 mm   median transfer gap 0.38 mm
```

The median gap fell **2.4×**, and the eyes went from fragments of black, white
and brown to a readable sclera, iris, pupil and lash line. The forehead tilak,
the eyebrows and the earrings all resolved at the same time.

Note the metric that looked like a regression: boundary edges rose from 11,913
to 13,108 while sub-1 mm² fragments stayed flat at 222. **More boundary with no
more speckle means detail recovered, not noise added.** Boundary length is only
a defect measure when fragment count moves with it — judge the two together.

The lesson is about diagnosis, not registration. A limit was measured, stated
confidently, and written into the docs, when what had actually been measured was
the quality of a shortcut. Before calling something a floor, check that the
obvious work has been done.

## EXP-061 — flatten the ART, then let Tripo bake it; do not flatten the BAKE

EXP-058 concluded "feed Tripo the ORIGINAL art, never a posterised version,"
because Tripo infers shape from shading. The client tested it and the conclusion
was too broad. They drew their own flat five-colour Krishna — clean vector
regions, black outlines, a stated legend — and regenerated geometry and texture
from that. The result beat every shaded-input attempt.

What actually matters is not shading in general, but whether the FIGURE still
reads as three-dimensional. A hard posterisation of a photograph destroys the
form (EXP-057's flatten_art output looked like clipart, and its regions merged
where they touched). A purpose-drawn flat illustration keeps the form in its
*line work and silhouette* and throws away only the tone, so Tripo reconstructs
fine and bakes a texture that is already quantised.

Measured on that texture: 453 quantised colour buckets against thousands for the
shaded render, and the top buckets are the palette itself — `#000000` 42.3%,
`#603018` 12.2%, `#006018` 6.1%, `#3078F0` 6.0%, `#F0C000` 4.6%.

**And with geometry and texture from the same Tripo run there is no transfer and
no alignment error at all.** `paint_exact.py` rasterises the texture straight
onto the mesh it belongs to: 9,951,970 texels, 99.72% of faces hit directly.
Everything EXP-059 and EXP-060 fought — the coin-flip boundaries, the 5 mm
feature floor, the ICP refinement — simply does not arise.

The remaining lesson is about palette size. At five slots the eyes printed solid
black, because the art's white sclera, white tilak and white butter had nowhere
to go. Adding white as a sixth:

| | 5 filaments | 6 filaments |
|---|---|---|
| eyes | solid black | sclera, pupil and highlight |
| tilak | absorbed into skin | visible |
| toolchanges | 1,901 | 2,203 |

White costs 1.69% of the surface and 302 toolchanges, and it is the difference
between a face that reads and one that does not. **Spend a slot on the eyes
before spending one on anything else.**

## EXP-062 — flat art does not generalise from a character to a face

EXP-061 found that purpose-drawn flat art beats shaded art as Tripo input. The
next job was a human portrait bust, and the client asked for flat colour on that
basis. Both routes failed, in opposite ways:

- **AI `flatten` pass** — genuinely flat (181 colour buckets against thousands)
  but the **likeness drifted**: heavier beard, longer face, different eyes. Not
  the client any more, which is the whole product.
- **`flatten_art.py` arithmetic quantisation** — likeness exact by construction,
  since it only recolours pixels, but the **face went blotchy**. Hard-quantising
  a shaded face destroys the tonal modelling that makes it read as a face.

**A stylised character reads from line and silhouette; a human portrait reads
from tone.** Remove the tone and you lose either the person or the face. So the
rule is conditional, not general: flatten the art when the subject is graphic,
and keep the shading when it is a likeness — then reduce colour on the MODEL
with `--from-model`, where geometry carries the form.

Two palette findings from the same job.

**`--from-model` will spend slots on shading if you let it.** At n=5 it gave a
slot to shirt *shadow* (`#585945`, 2.32% of surface) and at n=6 it added a
second (5.43%). Neither is a region; both are leak generators. The bust has four
real regions — hair/beard, skin, shirt, chain — so it got four filaments, and
`optimize_toolchanges` then cut toolchanges 19.9%.

**EXP-029 again, and worth a standing check.** The art was 0.274% near-white but
the model had **54 light vertices out of 725,000** in the face region. Tripo did
not bake the sclera. A white filament would have painted 0.06% of the surface.
Before spending a slot on eye whites, measure whether they survived into the
GLB — on a stylised character (Krishna) they did and the slot was worth it; on a
realistic bust they did not, twice now.

## EXP-063 — a realistic face cannot get printable eyes from the render

The bust printed with a blank-looking face. Tracing it back:

- The **model texture has ZERO light vertices** anywhere in the face region
  (Z 78–116 mm, front half, 93,995 vertices). Not a few — none.
- The **approved render's eyes are narrow and mostly iris**, with only thin
  slivers of white at the corners. Faithful to the photograph, and almost
  nothing for Tripo to bake, so the sclera vanished completely.

Re-rendering with an explicit instruction — large bright sclera at least as wide
as the iris on each side, eyes opened wider than the photo, black disc iris —
**made it worse**: near-white in the eye band fell from 13.99% to 4.26% and
4.97%, and the model invented gold collar trim and gold buttons that are not in
the client's shirt. An image model asked for a realistic likeness keeps drawing
photographic eyes; it will not exaggerate them on a real face.

**But the preview overstates the problem.** Rendering the mesh in a single flat
grey shows the geometry is well sculpted: brow ridge, eye sockets, eyelids,
nose, lips, beard and hair strands are all present as relief. The slicer paints
flat colour with no lighting, so a face that looks blank on screen still catches
light on a physical print.

Standing conclusions:

1. **Check the texture, not the render, before promising eyes.** Measure light
   vertices in the face region of the GLB. Zero means no filament will help.
2. **Do not re-render to fix eyes on a realistic bust.** It failed here and cost
   a high-quality generation; it also drifts details that were correct.
3. **Render the mesh in flat grey before judging a face.** Colour preview and
   printed relief are different things, and the difference is largest exactly
   where a face lacks colour variation.
4. Eyes on a realistic bust are a brush job. A stylised character (EXP-061) is
   the opposite: its eyes are graphic in the art and survive to the model.

## EXP-064 — a beard is a gradient, and it needs its own slot

Following EXP-063, the bust still read badly: "no proper eyes beard or mustache".
Zoomed in, the eyebrows, beard and moustache were **ragged patches** rather than
shapes — the moustache had effectively disappeared.

Smoothing was the obvious suspect and was wrong. Raising `--smooth` from 8 to 24
and then 48 changed 766 and 788 faces respectively — nothing. The patches are
far larger than boundary noise, so the data term dominates and ICM cannot touch
them.

The cause is that facial hair is not a region, it is a **transition**. Stubble
is dark hair over skin, so the texture carries a continuous ramp from black to
skin tone, and a four-colour palette splits that ramp arbitrarily: each face
falls to whichever side it happens to land on, producing blotches.

Testing it directly — insert one mid-tone between black and skin:

```
#272725 black      28.31% of area
#6B5344 mid-tone    3.03%   <-- real surface, not noise
#C08553 skin        7.89%
#C1C6A4 shirt      60.43%
#D4A139 gold        0.34%
```

3.03% is the beard. With a slot of its own the moustache reappears and the beard
becomes a solid mass; without one it is scattered into the two slots either side.

**Generalises to any soft-edged feature on skin**: stubble, a hairline, an
eyebrow over a brow ridge. If a feature is a ramp rather than a region, either
give it a slot or accept that it will break up — no amount of smoothing will
assemble it, because there was never a boundary to regularise.

## EXP-065 — same client, same pipeline: stylised succeeds where realistic could not

The client whose realistic bust could not hold eyes (EXP-063) or a beard
(EXP-064) was re-run in Pixar style, from the same photograph. Nothing about
the pipeline changed. The results are not close:

| | realistic bust | pixar figure |
|---|---|---|
| colour islands after cleaning | 787 → 349 (fought for) | **53** |
| faces in islands < 1 mm² | 224 | **77** |
| eye whites on the model | **zero** in the face region | sclera, pupil and highlight all present |
| beard | needed a dedicated mid-tone slot | solid black, no extra slot |
| filaments | 5 (one spent holding the beard together) | 4 |

The cause is the one from EXP-061, now confirmed on a single subject rather than
across two jobs: **graphic art survives Tripo and quantisation; tonal art does
not.** A Pixar face draws the sclera as a large flat white shape and the beard
as a hard-edged black mask, so both bake into the texture and land in a slot. A
realistic face carries the same information as tone, which Tripo smooths away
and quantisation then splits.

Two practical consequences.

**The style choice is a printability decision, not only an aesthetic one.** When
a client wants eyes and facial hair to read at 120 mm in four filaments, a
stylised look delivers it and a realistic one needs hand-painting. Say so before
the render, not after the print.

**Telling the model WHY a constraint exists works.** The EXP-064 beard
instruction was written as an explanation — a soft beard is a gradient, the ramp
splits, the moustache disappears — rather than as a rule, and it produced a
solid hard-edged beard on the first attempt, in both Pixar and the earlier
attempt. It is worth writing prompt constraints that way.

## EXP-066 — decimate to the nozzle for GEOMETRY, but not for COLOUR

EXP-052 established decimating until the median triangle edge meets the bead,
because detail finer than 0.4 mm cannot be extruded. That is right for shape and
wrong for colour boundaries, and this job showed the difference.

At the bead (208,298 faces, 0.429 mm edge) the client reported ragged eyes and
hairline. The cause is that a colour boundary can only turn at a face edge, so
at 0.43 mm faces it zigzags in whole ±1-bead steps — clearly visible on a
hairline at 120 mm. Repainting the undecimated mesh:

| | 208k @ 0.429 mm | 1.40M @ 0.184 mm |
|---|---|---|
| colour boundary length | 119.6 cm | **116.1 cm** |
| colour islands | 31 | **25** |
| islands < 1.5 mm² | 0 | 0 |
| toolchanges | 1,190 | **1,074** |

A *shorter* boundary at 6.7x the faces is the signature of a smoother path: the
edge follows the true line instead of stair-stepping around it. Rendered at
2000x2600 the hairline sawtooth is plainly reduced.

An intermediate build at half the bead (833,190 faces, 0.217 mm) was **not**
better — 122.8 cm of boundary, 32 islands — so this is not a smooth trade to
tune along. Take the mesh as generated.

Also note the smoothing has to be re-tuned with density: `--smooth` counts
disagreeing neighbours, and a finer mesh has more of them per millimetre, so the
same lambda smooths less physical distance. 8 on the thin mesh corresponded to
about 24 on the full one, and `clean_regions --min-area` needed 1.5 → 3.0.

**Cost of shipping undecimated**: Bambu shows its Simplify prompt above 1M
triangles, and `verify_3mf.py` reports `non_manifold=90` where the decimated
mesh reported none — the same dense-mesh discrepancy seen in EXP-052, with
`open_edges=0` and one body by our own count. Print time is unaffected
(EXP-053). So decimate when geometry is the constraint, and keep the full mesh
when a colour boundary crosses a face people will look at.

## EXP-067 — repair_3mf.py is not idempotent; verify, never repeat blindly

Running `repair_3mf.py` twice can destroy a mesh. Measured on one file, same
input, successive passes:

| | inconsistent edges | signed volume |
|---|---|---|
| no repair | 14 | 314,068 mm³ |
| + 1 repair | **5** | 314,069 mm³ |
| + 2 repairs | **5,708** | **22,655 mm³** |

A volume collapse of 14x means large regions ended up inverted, cancelling each
other. And the direction is not consistent: on a different file the *first* pass
left 4,346 inconsistent edges and the *second* fixed it to 14. So a second pass
is sometimes the fix and sometimes the fault.

The winding propagation flips faces to agree with neighbours and then applies a
global volume check; on a mesh where the flood fill can start from either
orientation, successive runs oscillate.

**Until this is fixed, treat repair as a step that must be checked, not trusted.**
After every repair, measure two things:

```python
# inconsistent shared edges: both faces traverse the edge the same way
# signed volume: sum over faces of dot(a, cross(b, c)) / 6, must be POSITIVE
```

`verify_3mf.py` does not catch this — all three files above reported
`ok watertight, bodies=1` and passed, including the one with 5,708 inconsistent
edges and a collapsed volume. Bambu Studio *does* catch it, reporting "reversed
faces detected", which is how it surfaced: a file shipped to the client after one
repair had 4,346 reversed faces while the source geometry had 9.

A colour-only edit cannot change winding, so re-running repair after
`recolor_slots.py`, `clean_regions.py` or any relabelling is unnecessary and
risks exactly this.

## EXP-068

**Inserting a filament change into a toolchanger's G-code: the layer boundary is
the wrong place, and text mode corrupts the file.**

Job: `blessing rayaru`, 5 colours on a 4-toolhead Snapmaker U1. Four filaments
are loaded; a fifth is obtained by swapping one mid-print. Three separate
findings, each of which produced a wrong file before it was caught.

**1. The swap direction decides where the change can go.** The client's first
instinct was right and mine was wrong. Two candidate swaps on the dark slot:

| swap | brown left above the change | how it reads |
|---|---|---|
| brown -> white at Z 70 | 398 mm2 | glaring; dark parts print white |
| brown -> black at Z 76.45 | 244 mm2 | invisible; #4A2410 vs #151515 |

Only the *second* colour matters, not the area. Swapping a dark slot to another
dark colour makes the leftover geometry almost free, so pick the swap whose two
colours are closest in Lab, then choose the height for the *feature* deadline —
here the pupils, which start at Z 84.0 and are painted onto the swapped slot.

**2. M600 acts on the mounted tool, so it must not go at a layer boundary.**
`machine_pause_gcode = M600` on this profile, so the slicer's own "add pause"
emits the right command — at the wrong moment. Each layer here runs four tools
(`T3 -> T2 -> T1 -> T0`), and a pause at the layer boundary fires while
**T3** is mounted: it would eject the skin filament. Worse, the toolchange
block cools the outgoing nozzle before the change:

```
;WIPE_END
M104 S70 T1 ; set nozzle temperature ;cooldown   <- too late, cannot eject
; Change Tool1 -> Tool0 (layer 381)
```

The only correct window is after that tool's last extrusion and wipe but before
its cooldown. `insert_m600.py --tool N` finds it. Verify by re-deriving the
active tool independently from the output file rather than trusting the insert.

**3. Never read G-code with `errors="ignore"`.** Snapmaker G-code carries UTF-8
Chinese comments (`;===== 床面异物检测 ========`). Decoding that in the Windows
default codepage while ignoring errors *drops bytes* -- `\xe5\xba\x8a\xe9\x9d\xa2`
came back as `\xe5\xba\x8a\xe9\xa2`. The file still looked fine and still had a
correct M600. Use `encoding="utf-8", errors="surrogateescape"` on both ends, and
preserve line endings explicitly: Windows text mode rewrote LF to CRLF and grew
a 59 MB file by 2.3 MB, changing every line.

The acceptance test for any G-code edit is byte equality, not eyeballing:
identical before the insertion point, identical after it, and the delta exactly
equal to the inserted block.

## EXP-069 — flat relief art is built from the art, not from Tripo

**Job:** MANYA name keychain (`projects/manya keychain`), moulded-rubber style:
a baby reclining over raised lettering on a flat-backed plate.

**Tripo on the figure crop failed outright.** ~35 credits, output unusable — a
lump with no readable pose and a slab of leftover plaque on its back
(`work/m3_views.png`). Bounding box gave it away before the render did: the
crop was 980 x 545, wider than tall, but the model came back **tallest in Y**
(57 x 100 x 58.5). Tripo had not reproduced the pose at all.

**Cause: the artwork truncates the subject.** The baby's body disappears behind
the lettering, so there is no lower half to reconstruct and Tripo invents one.

> **Rule.** Do not send Tripo a figure crop that the artwork itself cuts off.
> Image-to-3D needs a subject whose silhouette closes. Check the crop for a
> truncating edge *before* spending credits, and sanity-check the returned
> bounding box aspect against the crop's aspect as a cheap first alarm.

**The right build for this class of object is a relief.** A rubber keychain is
2.5D: one flat back, artwork raised on the front. Taking the silhouette, the
lettering and the figure straight from the art gives a part that matches the
reference *exactly* rather than approximately, keeps the lettering crisp (on a
name keychain the letters are the product, and image-to-3D makes text mushy),
costs nothing, and needs no supports — a single-valued height field has no
overhangs by construction.

Rounded, moulded look without a smooth heightmap: distance transform inside each
region through a **circular-cap profile**, `h = H * sqrt(1 - (1 - t)^2)` with
`t = min(d/R, 1)`. Rises steeply off the region's own edge then flattens, and
narrow features never reach full height — a 2 mm finger correctly sits lower
than the head. Stack caps per region (plate, letters, figure, hair, bag).

### Three segmentation traps, all of which produced a *valid* mesh

1. **Skin classifies as red.** Letter red and cartoon skin both satisfy
   `r-g > 55`. They separate on the **green channel**: letter red `g~26`, skin
   `g~153`. Nothing about the mesh was wrong — the face just printed red.
2. **`binary_fill_holes` caps the keyring hole.** The part verifies watertight
   and cannot be threaded. Find the background by **connectivity to the image
   border**, then re-open enclosed regions above a size floor (300 px here).
3. **Near-white regions get punched out.** The handbag is (245,240,236) against
   253 paper; a plain "not white" silhouette test cut a 7 mm hole clean through
   it. Same connectivity fix — do not threshold whiteness, flood the border.

None of these three is caught by `verify_3mf.py`: every one produced a
watertight, single-body, correctly-coloured file. **A relief needs a face-on
render looked at by a human**, which is the gate that caught all three.

### render_3mf.py is blind to flat parts

It orbits the Z axis horizontally, so on a part lying flat it shows only
edge-on profiles — and from the far side the art reads **mirrored**, which
looks like a modelling fault and is not. `projects/manya keychain/relief/topdown.py`
renders the build-plate view (camera +Z, screen X = world X) and is the check
that matters. Confirm a suspected mirror against an explicit camera before
"fixing" geometry that is already correct.

### Decimation makes non-manifold edges

Downsampling a mask leaves cells touching only at a corner. That node is shared
by four wall quads instead of two: `non_manifold=3`. `depinch()` fills one of
the two empty diagonal partners. Unlike Tripo's sub-nozzle slivers these are
self-inflicted and worth fixing rather than leaving to the slicer.

## EXP-070 — the textured GLB is printable; convert_model is not always needed

**Job:** navy shirt man (`projects/navy shirt man`), 120 mm standing figurine.
Stage 3 ran out of Tripo credit *between* its two calls: `image_to_model`
succeeded and the GLB downloaded, `convert_model` was refused with HTTP 403
code 2010. That forced the question of whether the second call is load-bearing.

**It is not, on this model.** `gen_textured_for_color.py` documents the GLB as
Tripo's "raw pre-repair mesh -- many shells, thousands of open edges -- and is
unprintable". Welding it by vertex position and counting edge use:

```
726,075 verts -> 709,442 welded     1,419,000 faces
edges used once  (OPEN):          0
edges used twice (good):  2,128,238
edges used 3+ (non-manifold):   131
connected bodies: 1   (100% of vertices)
```

131 non-manifold edges is the same sliver count Tripo's *repaired* 3MF carries
(chanel baby 94, manya 12-155). `verify_3mf.py` agrees through trimesh:
watertight, bodies=1, passed.

> **Before buying `convert_model`, weld the GLB and count open edges.** It is
> free, takes seconds, and on this model saved the entire second call. The
> "many shells" warning is real for *some* outputs, so measure rather than
> assume either way -- but measure, do not pay by default.

**It also removes the colour fusion step.** Nearest-vertex fusion exists to
carry colour from the GLB onto a SEPARATE mesh. Taking geometry from the GLB
makes colour and geometry the same mesh, so every face already knows its own
colour and nothing is matched across two frames. Quantising face colours
straight to the palette in Lab reproduced `palette_from_input --from-model`'s
predicted coverage to within **0.06%** on every slot.

### Colours that are too close to cluster must be split on a DIFFERENT axis

Hair `#40403E` and navy shirt `#2C3956` are **dE 21.0** apart, inside the
bleed range, so they quantise into one slot (40.26% of the surface) and the
hair prints navy. Two fixes failed before the third worked:

1. **A different print palette** cannot help. The hex that decides *what prints*
   is not the hex that decides *what gathers* (that is the whole point of the
   assign/print split) -- and they fail to gather.
2. **Connected components** cannot help: hair touches the collar at the nape,
   so the dark slot is one island spanning z 45.9..120.0 mm.
3. **Blue chroma does.** Measured on the model, shirt sits at `b* ~ -22` and
   hair at `b* ~ +0.5`, with the transition across z 97..105.

So when two regions are too close in dE, look for an axis in Lab on which they
are NOT close, rather than reaching for a cut plane. A plane at the neck would
have sheared off the sideburns and the hair at the nape; `b* > -11` keeps them,
with `z > 95` as a guard only, so a dark shadow low on the garment cannot be
relabelled as hair.

### Axis permutations: check the determinant

Re-framing a mesh with `v[:, [2,1,0]]` is a **transposition: determinant -1, a
reflection**. It inverts every face normal (so "find the back-facing plane"
finds the front) and mirrors the art -- lettering comes out backwards. A cyclic
permutation like `[1,2,0]` is det +1 and safe. `flatten_back.py` now computes
the determinant and refuses a reflection, naming the negation that fixes it.

## EXP-071 — area-based despeckling destroys eyelashes; lightness saves them

**Job:** wedding couple (`projects/wedding couple`), 140 mm, six filaments.

`clean_regions.py --min-area 4.0` cleared **6,902 speckle islands (25,761
faces, 559 mm2)** off a model whose skin slot had shattered into 3,081 pieces.
It also silently removed **the eyelashes on both closed eyes**, which the client
spotted immediately.

**An eyelash on a closed eye is a thin dark LINE of a few mm2.** By area it is
indistinguishable from a speck, so any `--min-area` large enough to clean a
noisy warm palette is large enough to eat it. Raising or lowering the threshold
does not solve this — the two things genuinely overlap in area.

**They separate on lightness instead.** Of the 30.90 mm2 of dark features that
despeckling absorbed into skin across the two heads, the texture underneath
split cleanly:

```
L*  0-40    17.78 mm2   #2D1C0E .. #724B2D   lash / brow / beard   RESTORE
L* 40-50    13.08 mm2   #915B39              face shadow           keep as skin
```

Restoring only `L* < 40`, as **hair** rather than as each face's original slot
(some had quantised to maroon off a neighbouring turban's bleed), brought the
lashes back at a cost of 17.78 mm2.

> **Rule.** After any despeckle pass on a model with faces, diff the labels
> against the pre-clean version, take the faces that went dark-to-skin, and
> check their texture lightness before accepting the result. Area is the wrong
> discriminator for anything linear: lashes, brows, lip lines, eyeliner, thin
> trim.

The same job also shows the matching positive case. Tripo's texture bled the
groom's maroon turban onto the bride's hair as a genuine **#6B2F17** band — not
a quantisation slip, so no palette change could fix it. The fix keys on the
island's **boundary**: if one foreign colour owns more than 75% of an island's
border and the island is under 120 mm2, it is bleed and is given to that
neighbour. The real turban is never enclosed by hair, while a cut plane or a
bounding box would have caught it, since the turban drapes over her head.

**Boundary for bleed, lightness for thin features, area only for true speckle.**

## EXP-072 — six colors on four tools require layer-use analysis

For the supplied wedding-couple GLB (SHA256
`4A299789E84C865D18DF7F87B30C2C7CAA5864F94FE07AD935D867B12821B733`),
the requested 150 mm white/red variant lives in
`projects/traditional_couple_150mm/`. Geometry was uniformly scaled from the
existing six-color model, keeping original files intact. Blender 5.3 Cycles
renders exposed remaining red beard islands and an over-gold blouse. Local
anatomical/texture-chroma corrections restored dark beard and white blouse
fabric; actual output was re-rendered and independently loaded.

Sampling surface triangles at 0.2 mm intervals found five simultaneous colors
on 321 layers; conflicts occur between 36.3 and 124.7 mm. This is conservative
surface evidence, not sliced toolpath evidence. Six colors total does **not**
establish that two pauses suffice on a four-toolhead U1. A practical swap
schedule must be derived from the actual sliced layer/tool ordering; repeated
in-layer swaps or a revised part/color arrangement may be necessary.

Model dimensions 69.96 × 48.21 × 150 mm; inherited topology warnings remain:
one open edge, seven non-manifold edges, one body. No Snapmaker Orca repair,
slicing or print validation was performed. Blender scene and per-face 3MF
materials are review artifacts, not a verified printer project.

## EXP-073 — closed eyes need a lid line, not an iris-shaped dark patch

On the traditional-couple 150 mm model, coarse dark face assignments made
closed eyes appear partly open. In a separate version, three visible eye
regions were locally subdivided twice and their dark blobs replaced with
skin plus curved dark lid lines (0.29 mm groom, 0.34 mm bride). Two short
lashes were added to the bride's visible eye; her mostly occluded far eye was
preserved. Geometry surface positions and six palette entries were retained.
Multi-angle Blender closeups show a cleaner closed-eye reading. This is a
color-boundary correction, not a reconstruction of the photo's eyelid volume.
Independent 3MF validation and all 25 offline tests pass; inherited topology
warnings remain one open edge and seven non-manifold edges. Fine lash marks
need actual sliced-toolpath inspection at the user's nozzle size.

## EXP-074 — verify colors in the actual target slicer

The traditional-couple 150 mm reference detail pass restored gold earrings,
necklace, forehead detail and red lips, tapered coarse brows, and softened
paint boundaries through local subdivision and normal-compatible label
interpolation. Anatomical bounds matter: raw yellow/red texture thresholds
initially painted a cheek patch and a nose shadow. Restricting the earrings
and tracing the lip profile removed those false positives. All originals
remain unchanged; no volume/pose reconstruction was claimed.

Snapmaker Orca loaded the standard per-face colorgroup 3MF as one turquoise
object despite independent verification passing. The existing
`colorgroup_to_painted.py` bridge preserved all six colors in the actual Orca
viewport. Its minimal project shell did not supply a usable U1 printer/process
profile and the model was out of the default plate volume. Color import is
therefore verified, but printer settings, plate placement, mesh repair and
manual-swap sequencing remain prerequisites for printing. No G-code or print
command was issued. The user took control of the slicer for visual inspection.

Final review artifacts and reproduction steps:
`projects/traditional_couple_150mm/models/final_refined/README.md`.

## EXP-075 — painted closed-eye contours versus eyelid-volume reconstruction

A new explicit face closeup called for curved lash fans on both people and
fuller arched brows. A separate `models/reference_eyes/` version implements
those details. Local eyelid filling initially caused 516 fine triangles to
invert even though the render looked plausible. Smoothing the displacement
field and reducing its strength to 6.25% passed serialized orientation checks:
zero new inverted triangles, min normal dot 0.882, max motion 0.0141 mm.
The principal visible improvement is therefore the painted contour, not a
substantial anatomical reconstruction. Preserve coordinate precision when
packaging subdivided features: the six-digit legacy writer is insufficient
for this geometric comparison, so the job uses a local precise-vertex helper.

The user then supplied a Meshy screenshot and asked whether its model would
help. Request its textured GLB for actual geometry/texture comparison; a
cleaner screenshot alone does not establish better printable facial geometry.

## EXP-076 — inspect supplied face-only busts in neutral material

The user supplied Meshy `Meshy_AI_Royal_Blessing_20261115_texture.3mf`
and Tripo `wedding couple 3d model.glb`. Both are head-and-shoulder busts.
Blender neutral-material closeups favor Meshy for thinner closed eyelids,
beard strands and sculpted jewelry. Tripo has more projecting lid/eyelash
ledges; its texture makes them appear more convincing than gray geometry alone.

The Meshy filename is misleading: the 3MF package has no texture images,
paint_color assignments or material color groups, only one white filament
entry. It has 1,729,636 triangles, zero open edges, six non-manifold edges,
one body; Tripo has 818,262 triangles, zero open/non-manifold edges and one
body after positional welding. Tripo includes a JPEG base-color texture.
Request the original Meshy textured GLB for matching color boundaries.

The Meshy bust's 150 mm height is not the full-body target height. The two
busts are not registered to the existing full model and are not ready-made
head inserts. See `projects/face_model_comparison/README.md` and neutral
side-by-side renders before planning joins or transferring colors.

## EXP-077 — weld a GLB before any CSG, not just before the edge count

EXP-070 established welding Tripo's GLB before counting open edges. The same
weld is required before the mesh reaches Blender, and for a different reason.

The wedding-couple bust stores 429,390 vertices for 818,262 faces because Tripo
splits vertices at every UV seam. Welded by position it is 409,100 vertices,
0 open edges, 0 non-manifold, 1 body. Loaded into Blender straight from the GLB
index arrays it is a shattered surface: **39,958 boundary edges before any
operation**. A bisect then produced 36,711 boundary edges and `holes_fill` left
7,018 of them, against 0 and 0 for the welded mesh. Nothing in the failure
pointed at the GLB — it looked like a bad cut plane.

The free pre-check welds first, so it reports watertight while the join built
from the same file does not. That discrepancy is the tell.

**Weld immediately after `load_colored`, before the mesh is handed to anything
else.** Rounding to 5 decimal places in mm closed this one exactly; average
colour over the merged vertices. See `projects/tripo_body_join/weld_aligned.py`.

## EXP-078 — joining two independent sculpts needs a crossing, not a cut height

Replacing the couple's heads with a separately generated bust is not a cutting
problem. Both are sculpts of the same two people, and their torsos weave in and
out of each other by +-2 mm everywhere. Measured over p = 98..108, the bust's
cut rim stood proud of the body at **every** height tried — 28-83% of it
exposed, up to 2.8 mm. That exposed rim is a flat shelf in the union, which is
what the user saw on the bride's shoulder.

Three further facts, each of which cost a full rebuild:

- **One plane cannot cut both necks.** Groom z ~124, bride z ~109.5. A plane
  tilted enough to reach both runs diagonally through the bride's face. Render
  the band on the mesh and look before trusting any cut field.
- **Unioning without cutting is worse, not safer.** Two closed solids
  overlapping across the whole torso and head gave 766 bodies and 68,575 open
  edges: near-coincident surfaces are the worst case for an exact boolean.
- **Carving one body by containment in the other** gave 1,311 bodies — the
  boundary follows an isosurface and will not refill.

What works: bend the incoming mesh onto the host across a band verified to touch
nothing that shows, with the offset ramping from ~0.9 mm *inside* the host at
the incoming cut, through zero, to ~0.9 mm *outside* at the host's cut. The two
surfaces then cross exactly once — host outside below the crossing, incoming
outside above it, coincident at it — so neither cap is ever exposed and there is
no step to see. Smooth the displacement field over the vertex graph first or the
conform tangles. Result here: base 100% buried, 1.05% of the conformed region
more than 0.3 mm proud, 551 open edges / 10 bodies from the boolean, repaired to
0 / 3 / 1 with the head preserved to 1.3e-6 mm.

Carry-over trap: a head-preservation guard copied between jobs carries the old
job's seam geometry with it. The Meshy guard samples `z + 0.35x > 119`; this
seam follows each neck and reaches z = 115 on the bride, so the guard fired on
legitimate seam repair. Redefine the region on the new cut field and keep the
thresholds.

Full method and failure list in `projects/tripo_body_join/README.md`.

## EXP-079 — choose between generations on the BACK, per job

Barista (`projects/barista/`): one Tripo and one Meshy generation of the same
art, rendered textured from front, side and back at the same scale.

| | Tripo | Meshy |
|---|---|---|
| welded | 13 open / 7 non-manifold | 0 / 0 |
| back of the apron | crossed straps, buckle, tied bow | one flat dark slab |
| face | eyes open, irises read | squintier, heavier wrinkles |

Tripo won on the back, which no front render shows. On the wedding couple the
same comparison went the other way. So "Meshy is cleaner" or "Tripo is better"
is not a rule: render both from behind before choosing. Thirteen sub-0.35 mm
pinholes are a five-minute repair; a missing apron back is a regeneration.

## EXP-080 — a head needs its own tone list, at full lightness weight

Barista, first pass: eyebrows printed pure **white** and half the moustache
with them. The brow band measures Lab 43/6/21 and the moustache 61/5/18 —
warm *greys* — and the body list, built to separate cream shirt from its own
shadows, read them as cream in shade.

The fix is a second tone list applied above a neck height, with **full L
weight**. The 0.5 lightness discount that stops fabric shading from splitting
a garment is exactly wrong on a head, where grey hair and white teeth differ in
L and almost nothing else. Then, because dark brown offered across the whole
head went into crown crevices and under one brow as a second brow, the dark
slot is only allowed inside an eye box and a mouth box.

## EXP-081 — speckle rules must be directional on faces

Two failures, one cause.

Barista: a skin-coloured streak torn through the moustache, 8.25 mm², 1,543
faces, boundary 100% hair (lip highlight bleeding onto hair). The symmetric
"island under 3 mm² takes its neighbour" rule cannot reach it, and **raising
the limit to 12 mm² erases both eyebrows** — the only other components that
size with that purity.

Couple: the bride's brows (measured #6C4E34, correctly routed dark), her bindi
and fragments of lash line all disappeared — graph-cut smoothing swallowed the
thin strokes and the 3 mm² pass flipped what was left to skin.

What separates feature from noise on a face is **direction, not size**: skin is
never an island inside hair; hair is an island inside skin at every brow,
moustache and lash line. So:

- heal skin-inside-hair (≥95% hair boundary, ≤12 mm²), never the reverse;
- inside a face box, **skip the symmetric speckle pass** and run smoothing at
  a third of its weight. Facial features *are* small islands.

Her closed lids also carried a pale sheen (#F4E7D5) matching her blouse white;
barring white inside her face box sent them to skin. Seeding that tone as skin
body-wide would have turned the blouse skin — tried, caught before it ran.

## EXP-082 — edge counts cannot see a flipped face

`topology_report` counts faces per undirected edge. Both separately generated
couple figures passed it at 0 open / 0 non-manifold, and `manifold3d` still
rejected both as `NotManifold`. A boolean needs an **oriented** manifold: every
edge used once in each direction.

Two sources: Tripo itself (2 groom faces, 1 bride face wound backwards), and a
bug in the hole-fill used for the barista and the couple — the fan followed
the boundary in the same direction as the existing face on that edge, so every
patch triangle was inverted. A filling face must run opposite to the boundary
(`[L0, L[i+1], L[i]]`). Fixed in both repair scripts; the barista files were
re-emitted (40 inverted faces → 6, the 6 all on its one known non-manifold
edge).

Check `np.unique(half_edges, counts)`: any directed half-edge used twice is a
flip. Orient by BFS over face adjacency, then make the signed volume positive.

## EXP-083 — a rendered three-quarter view cannot tell touching from 2 mm apart

Couple v3 "nose on her forehead". Measured: the two faces were **1.84 mm
interpenetrated** at the nose, his lips at the same height as her forehead
target but 0.8 mm short. The overlap region was 5.2 mm across along his facing
— easy to misreport as depth.

Easing his head back made it worse: depth falls slower than the move on a
sloped forehead, and the lips left contact before the nose did. The real error
was **relative height** — in the art the matha-patti chain sits *between* his
nose (in her hair) and his lips (on her forehead). Measured on the art, bride ÷
groom height ≈ 0.896; scaling the bride ×0.980 about her own footprint gives
0.894 and puts his nose above the chain and his lips below it. Head contact
went from 57 mm³ to one 12 mm³ patch; hands still fused.

Method that worked: front-on depth-buffered views of each face *alone* (no
partner to occlude), pick landmarks by colour (bindi, lips, pendant) in 2D,
read their 3D points from the depth map; then side renders of candidate poses
against the art. Cross-section slabs were ambiguous — her hair and his skin
are both brown.

## EXP-084 — fusing two figures with manifold3d

`projects/separate_couple_generation/join/union.py`.

- Carry texture colour and a figure tag (0 groom, 1 bride) through the union
  as **vertex properties**; the boolean interpolates them on new vertices, so
  no nearest-neighbour re-match is needed and per-figure tone lists still know
  which face is whose.
- Weld the result with manifold's own `merge_from_vert → merge_to_vert`, **not
  by position**. A position weld fused points where the surfaces merely touch
  and manufactured 6 non-manifold edges.
- Expect a sliver: 74 faces, 0.25 mm, left between the clasped hands. Drop
  minor components.
- Pinch points where the surfaces touch along an edge: opened by moving each
  copy 3 µm toward its own one-ring. Writing the 3MF at `%.6g` (0.001 mm at
  this size) re-collapses some sub-micron neighbours, so `verify_3mf.py` warns
  12 non-manifold edges on the delivered file. Zero volume; triangle indices
  intact; to be confirmed in the slicer.

Result: 3,761,610 faces, one body, 56.94 × 63.47 × 150.00 mm.

## EXP-085 — the couple needs six toolheads; no swap schedule exists

Re-measured on the fused couple (0.2 mm layers): six filaments live together
on **110 layers** (z 37–109), five on 287 more, and **no pair of filaments
never shares a layer**. EXP-072 said this was likely; this says it is certain
for this geometry. A four-toolhead U1 cannot print the six-colour file with
M600 pauses alone. Options are a printer with six slots, painting the smallest
slots by hand (dark brown is 2.3% of surface), or re-dividing the design.

Contrast the barista: once its straps went black, black (9–114 mm) and silver
hair (117–150 mm) became disjoint, and four toolheads plus one M600 sufficed.
Whether a design fits a four-head machine is a property of where each colour
LIVES, not how many there are.

## EXP-086 — a straight seam behind the feet was the camera's clip plane

Hero and turnaround renders (`projects/barista/hero.py`, `sheet.py`) showed a
hard horizontal seam just behind the figure's feet. Diagnosed wrongly three
times — floor-plane edge, cyclorama too tight, shadow-catcher veil — and each
"fix" moved the seam or made it worse. The scene is authored at 1 unit = 1 mm
with the camera ~900 mm out; Blender's default `clip_end` is 1000 units, so
everything ~100 mm behind the figure was clipped. The cyclorama was never
rendered at all. `cd.clip_end = 200000` fixed every variant at once.

Before redesigning a set to hide a straight line, check the clip planes.

## EXP-087 — likeness is lost at the art step, and no later step can bring it back

A wedding-couple bust went through approved ChatGPT key art, Tripo (several H3.0/H3.1 runs), joining,
six-filament colouring, hero renders and a 4-side turnaround. Then the customer rejected it outright:
"totally different people ... I will not use this as an anniversary gift". Against their real photo:

- **Groom.** Real: lean, narrow face, long straight nose, short trimmed beard. The art and the model gave
  him a heavy, wide face with a thick full beard.
- **Bride.** Real: round cheeks and a broad open smile showing teeth. The model had a generic
  closed-mouth smile.
- **Signature details.** The Marathi mundavalya (pearl strings by the face), the velvet turban with gold
  leaf motifs, the pearl mala and the teal/blue paithani were all dropped.

The drift happened in the FIRST image step: the key art was a beautified, generic couple. Tripo then
sculpted that art, more generic still. Everything after (registration, colour, face strokes projected
from the art) was faithful to the wrong faces.

A likeness-first prompt fixes most of it. Feed the real photo plus 4x face crops, describe each face's
distinguishing features, and tell the model not to beautify. The result was recognisably the same people
(`projects/couple_likeness/art/compare_real_new_old.png`), even from a 930 px phone screenshot where each
face was only ~170 px.

**Rule.** Before any Tripo spend, put the art next to the client's REAL photo, face by face, and get the
client (not only the operator) to confirm likeness. Ask for full-resolution originals and clear face
close-ups at intake: likeness is limited by face pixels. A stylised render that the operator likes is not
an approval of likeness.

## EXP-088 — Semi-realistic faces: warm skin shading routes to red, cream shading to skin; third-party skill compared (2026-11-17)

Job `couple_standing_v2`: Tripo H3.1 multi-view of a semi-realistic standing couple, plus a bust.
Palette: Pure White, Black, Nuclear Red, Grass Green, Apricot, Bahama Yellow. No maroon is on the shelf.

**Routing defects on semi-realistic textures**, and their fixes in `couple_standing_v2/filament_color.py`:

1. **Red-blotched faces.**
   - Cause: cheek and jaw shading (L 50-67, a 30-40, b 43-56, hue 47-58°, C 42-66) went to Nuclear Red by nearest colour.
   - Fix: RED only when hue < 45° and C ≥ 55, or when C ≥ 40 and L < 45. Hue 45-72°, C < 70 is SKIN.
2. **Skin patches on the white sherwani.**
   - Cause: cream shading (a* 2-9, C 16-26, hue ~74°) went to Apricot.
   - Fix: skin requires a* ≥ 12 (real skin is a* 16-31). Low-a* creams with C < 30 and L ≥ 55 go to WHITE.
3. **Red-rimmed eyes.**
   - Cause: pink eye make-up went to red.
   - Fix: `face_red_islands.py` sends small red islands bordering lash black to skin. Keep the tilak, bindi and lips: bindi and tilak border skin only; lips sit below the eyes.

**Third-party skill `everything3d/figurine-colorize`**, installed at `~/.claude/skills/e3d-figurine-colorize`, venv `~/.venvs/e3d`:

- `clean_colorize.py`: graph cut with AO deshading. Given our repaired `bust_r` as `--geometry`, the transfer distance was 0.000 mm, so alignment by bounding box works.
- Untuned, with the same palette, it was worse than ours on this model: red faces, skin on the sherwani, black 17.4% vs 13.0%. See `couple_standing_v2/e3d_test/compare_bust.png`.
- `paint_features.py --auto-face` found **0 eyes**. Its `eye3d` needs sculpted eyeballs, which stylised (Pixar/chibi) sculpts have and semi-realistic Tripo faces do not.
- Worth trying on stylised jobs (e.g. the belly dancer topper). Its `--only` / `--forbid` / `--prefer` mm boxes are a good idea to port.

**Faces at full-figure scale:** at 120 mm full height the heads are about 15 mm. Brows and eyes mostly vanish, and green leaves fall below the speckle threshold. This agrees with the bust-scale guidance in memory.

## EXP-089 — Face pass for semi-realistic busts: brows, eye whites, lips per person (2026-11-17)
- The user's complaint on the first bust was "eyes and eyebrows not colored properly". The bride's brows had gone to skin and the eyes were solid black ovals. Cause: global routing plus speckle clean-up.
- `couple_standing_v2/face_features.py` finds each face as the largest FORWARD-facing (normal −Y) skin patch on each side of the couple.
  - "Largest skin component" picked the groom's neck, because the beard splits the face skin.
  - Strokes are L < skin_median − 26, or − 15 in the upper half of the face (brows). C must be < 30.
  - Only small red islands (< 80 mm²) may change, so the turban is never touched.
  - Lips are red only for the bride; the groom gets skin (user rule).
- `eye_whites.py`: Tripo's texture has no bright sclera (eye islands peak at L~48 against skin at ~70). Splitting each eye island at its 60th lightness percentile gives believable whites and irises.

## EXP-090 — Pixar couples: paint 1:1 from the approved 4-view art, not from Tripo's texture routing (2026-11-18)

**Job:** couple_standing_v2 and couple_garland_bust3, Pixar style, 150 mm, 5 shelf filaments: Pure White `#F1ECE1`, Black `#0E0E10`, Nuclear Red `#BB1E10`, Apricot `#DEA485`, Bahama Yellow `#FFCC33`. The user asked for colours "1:1 pixel to pixel" with the art.

**What failed:**
- **k-means routing of Tripo's texture** (filament_color.py) leaked:
  - shaded cream went to gold (texture chroma 47–52, against real gold at 68–77);
  - forehead shine went to white;
  - brown irises went to skin;
  - shaded red on hem undersides went to black.
- **Projecting the ChatGPT side views:** they are not views of the 3D shape. Even after a ±8 mm / ±8 % search, only 48–61 % of squarely-seen area matched.
- **Projection without smoothing** left pixel-level brush-stroke edges wherever the image and the mesh were a fraction of a millimetre apart.
- **Height cutoffs for skin:** a 58 mm cutoff whitened hands that hang that low. Use connected skin areas, and let the art veto inside 45–58 mm.

**What works** (`projects/pixar_paint.py`, then `pixar_face_pass.py`, then `pixar_export.sh`):
1. **Classify the texture with the art's own per-pixel rules**, not k-means. Tripo built the texture from these views, so it is already registered to the shape.
2. **Front and back art decide every surface turned ≥ ~70° toward them** (cos > 0.3). Each image is registered to the mesh silhouette by a scale and shift search against step 1's labels.
3. **Anatomy rules:**
   - no skin below 45 mm;
   - skin areas lying entirely below 50 mm become cloth, unless the art shows skin there;
   - no black below 60 mm;
   - small patches the art can see take the art's colour.
4. **Graph-cut smoothing:** λ 0.35 on bodies removes streaks under 0.7 mm and keeps 1–2 mm borders; λ 0.08 on heads.
5. **Printed-eye face pass:** solid black iris, a white shine dot, black lashes and brows (user reference `projects/style_reference/printed_eyes_example*.jpg`).

**Measured** (`pixar_compare.py`; area the view sees squarely that agrees):

| Model | Front | Back | Sides |
|---|---|---|---|
| Standing | 92.4 % | 93.3 % | 50–61 % |
| Garland | 93.7 % | 94.2 % | 59–61 % |

The sides are limited by the side art, not the paint.

**Leftovers seen in Blender 3/4 views:**
- some skin on sherwani flanks;
- red notches along the saree's gold hem;
- gold spill on shoe tops.

**U1:** all 5 filaments are live together from 63–122 mm (standing) and 78–125 mm (garland), so these designs cannot print on 4 toolheads in one piece. Gold is the smallest colour inside that band (about 1,000–1,200 mm²).

## EXP-091 — garland couple on the U1: tilt, re-saved Orca paint, and Codex vs ours (2026-11-18)

**Tilt moves every swap.**
- The user tilted the 150 mm model −34.5° about X in Snapmaker Orca, giving a 133.65 mm print.
- Rotating the 3MF by that angle reproduced every head's Z range in the G-code to within 0.2 mm. That is how to detect a tilt.
- Upright, red and black had a +2.7 mm gap. Tilted, the sari top and front flowers rise to Z 77.2 while the bride's hair drops to 69.5: a −7.7 mm overlap. The gap is clean only at ≤10° tilt.
- The fix the user chose: move the black swap UP (after Z 76.45), so the flowers and sleeve stay red, and hand-paint about 7 cm² of rear hair black. Black covers red; red over black needs primer.

**Re-saved Orca projects hide paint from our reader.**
- Brush strokes are stored as TriangleSelector trees ("88880C81A8…"). verify_3mf only lists them as unknown codes.
- `scripts/orca_paint_decode.py` decodes them to per-face slot weights.
- The user's re-save changed 50,276 faces' dominant slot, not just the two patches they meant to fix. Always diff a re-saved project against the previous one before trusting it.

**G-code is the final truth.** Mapping sliced paths back to faces (through the build transform) caught two things the model view hid:
- the actual first and last layer each colour is needed;
- which head is mounted at each pause layer.

On the U1 the mounted head turned out not to matter: any head can be swapped at a pause, and it auto-purges on its turn.

**Codex vs ours.** Codex's better colouring came from deciding MATERIALS before colours:
- crease-aware graph cut;
- hand-traced Bézier faces from the art;
- depth-buffered masks;
- random forest + GrabCut at contacts;
- island merge and narrow-band smoothing;
- a two-scale leak audit;
- 10-view unlit inspection.

Ours classified triangles from texture colour, so baked shadows leaked into paint. The merged current-best method is now `docs/COLORING_PLAYBOOK.md`. Update that page after every job.

## EXP-092 — leak cures on the family remake (Tripo f6cc9170, 1.93M faces): crease snap and patch majority (2026-11-18)

**Setup.** One model, three variants, same palette. Script: `scripts/crease_snap.py`.
- Palette: white, black, skin, navy, teal, red, royal blue.
- Each face's colour is the mean of 4 texture samples inside the triangle.

**Variants.**
- **A (baseline):** soft Lab unary plus uniform smoothing.
- **B (crease snap):** cutting is ~free on concave folds (θc 14°) and costly on smooth surface; convex θv 40°; contrast term.
- **C:** B, then patch majority.

**Results.**
- **Hand on overalls:** clean in both A and B; B is a little cleaner at the finger webbing.
- **Glasses:** both good. B cleans the frame base at the nose, but adds a tiny black wedge at a brow end.
- **Beads half red, half blue:** NOT fixed by B. It's texture noise on a smooth sphere with no fold to snap to.
- **Patch majority (C):**
  - **Gotcha:** fold edges never form closed loops, so "components between fold edges" is one giant patch.
  - **Fix:** make the fold FACES a barrier (concave >15°), dilate 1 ring, take components, then hand barrier faces back to the small patch next to them.
  - That gives each bead its own ~50 mm² patch; patches under 80 mm² take their area-majority colour (0.35% of faces changed). The front beads became solid.
  - Bead-to-bead contact caps stay mixed, because touching beads merge into one barrier region.
- **Still open:**
  - The father's white cheek patch is baked in the texture; neither method touches it.
  - The fuzzy hairline needs contour split.
  - Buttons go teal for lack of a grey slot.
  - Irises read teal and need the traced eye pass.
- **Cost:** about 1 minute per variant at 1.9M faces.

**Peer (Codex session) equivalents.**
- `thin_network_lock` (cone-ray thickness, glasses frame < 1.25 mm).
- `part_lock` (hand vs clothes: thin < 7 mm, thick > 10 mm).
- Crease snap restricted to a 6-ring band around boundaries.
- Next A/B: their thickness locks vs this patch majority on beads and the frame.

**Customer rule from this job:** no raised bindis, moles or dots. Remove them from the art BEFORE Tripo (ChatGPT edit "plain smooth skin"), then paint them flat on the model. Tripo turns any dark dot into a bump.

## EXP-093 · Remove a sculpted dot (bindi, mole) from a Tripo mesh without changing topology (2026-11-19)
- **Problem:** the customer accepted a Tripo model (family #00025, Tripo A) but not its raised bindi and moles.
  Regenerating would change the faces they liked.
- **Tried:**
  1. **Laplacian smoothing, boundary fixed.** Leaves a dent on convex skin: the membrane spans the chord.
  2. **Bi-Laplacian fairing.** Leaves pinch creases. Tripo's dots are fused blobs with undercuts.
  3. **Kept:** fit a quadratic height field to the skin ring around the dot. Take a cylinder patch around the dot's axis, so its sides and undercut are included. Re-place the vertices with a Tutte embedding (fold-free), then project them onto the fitted skin.
- **Result:** four dots, 0.54–0.84 mm high, removed with no visible trace. Fit residual ≤ 0.03 mm, 0 folds, watertight, no new self-intersections.
  - Code: `projects/family_portrait_compare/remake/remove_bumps.py` (per-dot x, z, R).
  - Same idea as `remove_lower_teeth.py` in Codex-figurine `claude works/man-with-drink-r2`, which used plain Laplacian smoothing (fine there, because the region was concave).
- **Rule:** the cheapest fix is still in the art before Tripo (`bindi-always-flat-paint`). Use this when the customer has already approved a model's face.

## EXP-094 · Slicing from the command line, checking the G-code, and a delivery gate (2026-11-30)
- **Problem:** every delivery said "NOT sliced". The Snapmaker Orca CLI "segfaulted on our 3MFs", so pauses came
  from the GUI and the escapes only a slicer shows (blank plate, colorgroup imported uncoloured, micro edges,
  colour on the wrong head) reached the owner. Research: `reports/Figurine colouring pipeline improvements.md`.
- **Found:** the crash was the PRESETS, not our files. Upstream OrcaSlicer **2.4.2** (already installed,
  ships U1 profiles) slices our paint_color 3MFs from the command line once:
  - every preset key is flattened (an inherit-only user preset loads with empty G-code and stops with
    "Relative extruder addressing requires G92 E0");
  - `inherits` is kept = the system name, and the process/filament carry `compatible_printers =
    ["Snapmaker U1 (0.4 nozzle)"]` (the CLI compares that list with the printer's *system* name; otherwise
    exit -17 "process not compatible with printer");
  - `--export-3mf` takes a bare file name (it is joined to `--outputdir`).
  - Snapmaker Orca **2.4.1** still crashes (0xC0000005) even with these presets. Its preset files have a UTF-8 BOM.
- **Result (family #00025 v10, 2.52 M faces, tilted -34.5°):** sliced in 77 s: 778 layers, 16 h 3 m,
  1,484 tool changes, 354 g. The slicer turned the part 15.3° about Z when placing it.
  - `verify_gcode.py`: every colour's Z range in the G-code matches the mesh within 0.25 mm; tilt detected
    from the G-code alone as -35.0° (0.5° grid), scale 1.001. Paint check (outer + overhang walls mapped to the
    nearest painted triangle): 229,654 samples, **1.09 % on the wrong tool** with the slicer's own placement,
    1.92 % with the rotation + shift fit used for owner G-code. Both are border effects.
    Overhang walls must be sampled: Orca tags them separately and they are much of a tilted figure.
  - `pause_plan.py` reproduced the hand plan from the session log exactly: navy body ends 98.6 mm, bindi
    starts 143.0 mm at -34.5° (pause ~120.8); upright 96.8 / 126.6.
  - `print_gate.py`: PASS. A planted 38.9 mm² navy patch on smooth white FAILS; the real arms/hands do not.
- **Leak rule needs the fold, not the edge angle:** contour_split borders run through flat triangles, so the
  dihedral across a colour edge is ~0 everywhere. Measure the normal spread of the surface within 0.6 mm of
  the border instead: real parts (arm on dress) had 66–100 % of the border on a fold; the planted leak 0 %.
- **Writer bug fixed:** `mesh3mf._mesh_xml` wrote `%.6g` (six significant digits = 0.001 mm above 100 mm).
  Re-writing v10 in plate coordinates collapsed micro edges into 14,090 degenerate triangles and 277
  non-manifold edges. Now `%.6f`; selftest 25/25 and `selftest_gate.py` 17/17 pass.
- **Tools:** `scripts/slice_cli.py`, `verify_gcode.py`, `pause_plan.py`, `print_gate.py`, `paintcodes.py`,
  `selftest_gate.py` (fixtures: smooth leak, speck, colorgroup-only, empty build, curved sole, duplicate face,
  5-colour bands/stripes, tilt collision, swapped tools, missing pause, writer precision).
- **Rule:** run `print_gate.py --slice` on every deliverable. The owner still slices his own project; ours is a check.

## EXP-095 · Labels from the approved art, registered by optical flow (2026-11-30)
- **Question (research report item 6):** can the customer-approved art, instead of Tripo's texture and
  hand-measured mm boxes, decide the colour of every face the front camera sees?
- **Method (`scripts/art_transfer.py`):** depth-tested orthographic front triangle-ID map (moderngl) →
  figure mask in the art → x/y scale + shift fitted by silhouette IoU → **DIS optical flow from a render of
  the mesh's own texture to the aligned art** (Tripo baked that texture from the art, so they look alike;
  the flow absorbs the shape drift) → art k-means clusters → palette slots → per-face majority vote.
- **Test:** family #00025, H3.5 printable mesh (1.5 M faces), approved art `family_roundneck_5finger_v7.png`,
  reference = the delivered v10 labels before contour split (`final_m.npy`). Front-visible: 509,694 faces,
  28,671 mm².

  | Variant | Agreement with v10 (area) |
  |---|---|
  | affine only (IoU 0.977) | 74.7 % |
  | + optical flow, capped 1 / 2 / 4 / 8 mm | 78.5 / 81.8 / 85.5 / 86.4 % |
  | + two cluster→slot overrides (shaded cream → white, blue-black → navy) | **92.1 %** |

  Of the remaining 7.9 %, 475 mm² is an intended change (art teal baby top, printed white in round 3).
- **What it means:** with one glance at the printed cluster table per job, the art reproduces ~94 % of a
  colouring that took many owner rounds, with no mm boxes. The art also has shading: folds in a white
  T-shirt and the dark side of a navy top fall into skin/black clusters until mapped. Median flow 3.3 mm,
  roughly uniform, so part of it is a global offset the IoU fit missed (the art is cropped at the bottom).
- **Next:** use the art votes (weighted by confidence) as a unary term in the graph cut rather than as
  final labels; keep the texture for hidden faces; save the disagreement sheet into every review
  (`projects/family_portrait_compare/art_transfer/art_vs_v10.png`) — it points straight at intended
  changes and at leaks.

## EXP-096 · Teeth crescent at sub-triangle resolution on a part (couple gown + sherwani round 3, 2026-12-03)

Owner: "fix ... her ... theeth". The texture's teeth were a jagged white patch covering ~3/4 of the sculpted teeth.

| try | result |
|---|---|
| `colour_cleanup.py` `redraw` (front 2-D redraw, face level, sigma 0.3 mm, ppm 40) | WORSE: white shrank, sawtooth spikes (mouth triangles 0.3-0.5 mm) |
| one fold-bounded piece from a teeth seed (`ac/teeth_piece.py`, fold 20-50 deg) | leaks: 139-141 mm2, mostly lips/face. No crease between teeth and lips |
| mouth opening from the front depth recess (closing 0.6-1.5 mm, threshold 0.08-0.3 mm) | fragile: leaks onto the cheek at 0.2, breaks into one tip at 0.3. Teeth bulge forward, so only the groove ring is recessed |
| **outline drawn on the close-up (19 points, corner to corner), gaussian 0.15 mm, painted with `decal_refine.refine` (2 levels) + island merge < 0.1 mm2 (`ac/teeth_decal.py`)** | **one smooth crescent, 6.2 mm2 front, white +2.4 mm2; 1,768,374 -> 1,845,406 faces, watertight, area unchanged** |

Rules: refine on the **130 mm part after `relabel_parts.py`** (refining the whole model breaks relabel's exact
centroid match). Carry per-face keys (`cap`, `src`) through refine by passing own face ids as the "parent".
Edge-on sub-faces the camera misses leave skin streaks inside the white: the island merge removes them (3,585 sub-faces).

## EXP-097 · Autocheck: strands seen edge-on are foreshortening, and a protect mask for designed windows (teal bust, 2026-12-04)
- Problem: the gate's autocheck failed the teal bust on "strands" that were not thin in 3-D:
  - the jaw band in front of the ears is 2.4 mm wide (measured on a side render) but reads 0.3 mm from the front;
  - the beard's back edge seen from behind; the edge of a hand seen from the side.
  - The designed 0.22 mm lash and the iris/teeth edges were also flagged on every view.
- Change 1, `autocheck.py`: `GRAZE = 0.35` (new `--graze`, 0 = off). A strand whose pixels have median |cos(normal, view)|
  under 0.35 is skipped; the views 40-90 deg apart see it face-on and still judge it.
  - Recall on family 70th round-13 owner circles (round-12 file `whole/final_cut.npz`, six views): 13/17 with and
    without it (same 4 misses: gp-1, gm-1, dad-2, mom-2). Strand findings 734 -> 534, leaks >= 0.5 mm2 123 -> 109.
- Change 2, `fig.py gate`: when the working npz has a `protect` array (bool per face), it is passed to
  `autocheck.py --protect`. The bust protects only its designed eye and teeth windows (135 mm2), front-facing.
- Real leak the check found and that WAS fixed: a gold strip along the cuff hem (graph-cut gold zone too wide).
- EXP-097 addendum (teal bust eyes round 2): on a narrow, smiling semi-real sculpt (opening 1.5 mm for 6.8 mm width)
  the 0.8 x opening iris radius (RULES 4.10) printed as a flat-topped block; 0.58 x with the iris resting on the lower
  lid reads round. A 0.22 mm lash vanishes at a 0.4 mm nozzle (preview "as printed"); 0.4 mm on the lid margin stays.


## Appendix: original entries EXP-002 to EXP-015 (recovered 2026-12-05)

Recovered from the earlier repo tejassparky2/Figurine, branch `ccr-1c4b82e1-glr44d` (commit ef6b24e, 17-23 Nov).
This log had been rebuilt from a summary and lacked them. Dates are as written there. The whole original log is in
`docs/research/figurine_repo_nov/auto_coloring_original_nov.md`; it also has original versions of EXP-017 to
EXP-024, which may differ from the rebuilt ones above.

### EXP-002 — texture_model, pbr=false, standard  (2026-06-03)
- **Hypothesis:** disabling PBR flattens the albedo (less baked lighting).
- **Setup:** same but `--pbr false`.
- **Result:** Meaningfully flatter albedo — shirt near-solid black, jeans more uniform, no specular
  streaks. Still has residual shading; not yet N flat colors. Files: `002_pbr_false/...`.
- **Decision:** **adopt `pbr=false` as the default color-hint setting.** Next: quantize this
  albedo to N colors and judge region cleanliness.

### EXP-003 — texture_alignment: geometry vs original_image (pbr=false)  (2026-06-03)
- **What it controls:** `original_image` (default) keeps the texture faithful to the input photo —
  best for surfaces the photo shows (the front); can smear/stretch on unseen surfaces.
  `geometry` fits the texture to the 3D shape instead — more uniform whole-surface coverage, less
  tied to the photo.
- **Setup:** EXP-002 = `original_image` (default); EXP-003 = `--texture-alignment geometry`. Both
  `pbr=false`, standard quality. Compared front renders + extracted albedos.
- **Result:** For this **front-facing portrait input, the two are nearly indistinguishable** — front
  renders almost identical, albedo color composition very similar. The real differentiator (back/
  side faithfulness) isn't visible from the front render or the UV atlas. Files: `003_align_geometry/`.
- **Decision:** Keep default `original_image` for now (front likeness matters most for figurines).
  Revisit `geometry` only if we see back/side artifacts — needs a **back-view render** to judge
  properly, which Tripo's preview doesn't give. TODO: render back view if this becomes a concern.

### EXP-004 — can Tripo give us a *colored* 3MF? NO  (2026-06-05)
- **Question:** the user needs 3MF (Bambu/Orca/Snapmaker), not GLB. Does `convert_model --format 3mf`
  carry the texture?
- **Setup:** `convert` subcommand → `convert_model` with `bake=True`, `texture_format=PNG` on each
  texture task. Inspected the resulting 3MF zip + XML.
- **Result:** **3MF is geometry-only.** Zip contains just `3D/3dmodel.model` (no texture image), and
  the XML has zero color tags (`basematerials`/`colorgroup`/`m:color`/`texture2d` all absent).
  trimesh sees one default color (#666666). **trimesh's own 3MF export also drops color** (sampled
  31k vertex colors fine, exported XML had no color tags). Color only ever lives in the **GLB**.
- **Decision:** **Writing color into the 3MF is 100% on us.** This validates the whole project
  premise. Built `scripts/colorize_3mf.py` (below).

### EXP-005 — quantize GLB → N-color 3MF (k-means)  (2026-06-05)
- **Tool:** `scripts/colorize_3mf.py` — samples the GLB texture to per-vertex colors, k-means to N
  (or snaps to a `--palette`), majority-votes per face, writes a 3MF via the **3MF Materials
  extension** (`<m:colorgroup>` of N colors + per-triangle `p1` index). Also: reorients Y-up→Z-up,
  scales to `--height`, sits on bed, and emits a front|back `--preview` PNG.
- **Setup:** `002_pbr_false/model.glb`, `-n 5 --height 120`.
- **Result:** Produced a valid 5-color 3MF (color confirmed in XML: 1 colorgroup, 5 colors, all
  1.43M triangles carry `p1`). **But blind RGB k-means is not semantic:**
  - merged **hair + shirt + shoes** into one near-black cluster (58% of faces),
  - **over-split skin** into two tones (orange + dark brown),
  - wasted a cluster on tiny highlights (#d0beb0, 0.4% — teeth/eyes),
  - jeans grey came out clean and distinct ✓.
  Net: a "5-color" file that reads as ~4 regions, not the desired skin/hair/shirt/jeans/shoes split.
- **Also confirmed:** k-means is **sensitive to random init** — two runs gave different palette
  allocations. Need deterministic seeding and/or guided palette.
- **Decision:** end-to-end pipeline works and gives a slicer-ready colored 3MF, but **quantization
  needs to be guided**, not blind. Files: `002_pbr_false/colored_n5.3mf` + `_preview.png`.

### EXP-006 — does generating *with texture* yield a colored 3MF? STILL NO  (2026-06-05)
- **Question (user):** EXP-004 converted a *texture_model* task. What if the model is **generated**
  with `texture=True, pbr=True` and then converted — does that 3MF keep color?
- **Setup:** `base --texture true --pbr true` (task `b710434f`) → `convert --format 3mf` → inspect.
- **Result:** **Still geometry-only.** Zip = just `3D/3dmodel.model` (no texture image); XML has zero
  `texture2d`/`colorgroup`/`m:color`/`basematerials`/`uv` tags. Identical to EXP-004.
- **Conclusion:** **Tripo's 3MF exporter strips all color/texture regardless of how the model was
  made.** Color survives only in textured formats (GLB/OBJ/FBX). There is **no Tripo shortcut to a
  colored 3MF** — the GLB→3MF color baking (`colorize_3mf.py`) is mandatory, not optional.
- **Aside:** even a hypothetical textured 3MF wouldn't help printing much — slicers drive multicolor
  from per-object/per-face colors or painted regions, **not** from UV textures. So quantizing to
  flat per-face colors (our approach) is the right target anyway, not preserving the UV texture.
- Files: `010_textured_gen/model.3mf`.

### EXP-007 — colored 3MF *is* possible (texture2d embedding) — correcting EXP-004/006  (2026-06-05)
- **Trigger:** user confirmed Tripo **Studio** downloads a colored 3MF when generated with texture.
  So "Tripo can't give a colored 3MF" (EXP-004/006) was the wrong conclusion.
- **What's actually true:** Tripo's **`convert_model` API** to 3MF strips color (re-confirmed), and
  trimesh's 3MF export does too. But **Tripo Studio embeds the GLB's UV texture into the 3MF** via
  the 3MF Materials extension (`<m:texture2d>` + `<m:texture2dgroup>` + per-triangle UV indices).
  That's a *packaging* step, not a Tripo-API capability. "Conversion is the wrong step" — correct.
- **Solution built:** `scripts/glb_to_textured_3mf.py` — takes the textured GLB (`pbr_model`) and
  writes a textured 3MF itself: embeds `texture.png`, writes `texture2d`/`texture2dgroup` with
  per-vertex UVs (v flipped glTF→3MF), references them per triangle. Also reorients Z-up + scales.
- **Result:** `010_textured_gen/textured_color.3mf` — valid: 1 texture2d, 734k tex2coords, 1.43M
  triangles with UV refs, embedded 2048² PNG. Equivalent to Studio's colored 3MF. *(Render not yet
  verified in a slicer — see below.)*
- **BUT** this is the **full UV texture** = many colors + baked shading — i.e. the *original
  "bad for printing" artifact*. It's great for visualization / a viewer, and some slicers can
  auto-reduce it, but it is **not** the clean N-filament target.

### Two kinds of colored 3MF — pick by purpose
| Script | Encoding | Colors | Use when |
|--------|----------|--------|----------|
| `glb_to_textured_3mf.py` | `texture2d` (UV texture) | full texture (100s) | match Studio; visualize; slicer that auto-reduces |
| `colorize_3mf.py` | `colorgroup` (per-triangle) | exactly N flat | **clean multi-filament printing** (project goal) |

Both are now ours to produce from the GLB. The printing goal still wants the **quantized** one;
the texture2d one mainly answers "how does Studio do it."

### EXP-008 — what color encoding does Bambu actually read?  (2026-06-05)
- **Observation (user):** `textured_color.3mf` (texture2d) opens in Bambu Studio with **NO color**.
- **Research:** Bambu Studio supports **vertex coloring and face coloring on import, but NOT UV
  texture mapping** ([BambuStudio #1892](https://github.com/bambulab/BambuStudio/issues/1892),
  [#4422](https://github.com/bambulab/BambuStudio/issues/4422)). So `texture2d` is a **dead end for
  Bambu** (and explains why a Studio textured 3MF likely wouldn't color there either). Bambu 2.5+ has
  a "Standard 3MF Color Parsing" that maps standard-3MF colors → AMS filament slots; OBJ+MTL face
  color is called out as the **most reliable** import.
- **Likely earlier mistake:** `colored_n5.3mf` used `<m:colorgroup>` (arbitrary *display* colors).
  The element slicers bind to **filament slots** is core-3MF **`<basematerials>`** ("these are the
  print materials"). Switched the default encoding to `basematerials`.
- **Action:** `colorize_3mf.py` now supports `--encoding basematerials|colorgroup` (default
  basematerials) and `--obj` (writes OBJ+MTL, N materials grouped by `usemtl`). Generated both from
  the textured GLB: `010_textured_gen/colored_n5_basemat.{3mf,obj,mtl}`.
- **Status:** awaiting Bambu test of the two new encodings (3MF basematerials vs OBJ+MTL).

### Format scorecard (Bambu Studio) — VERIFIED in-app by user (2026-06-05)
| File | Encoding | Bambu result |
|------|----------|--------------|
| `textured_color.3mf` | `texture2d` (UV texture) | ❌ no color (Bambu can't texture-map) |
| `colored_n5.3mf` | `m:colorgroup` | ✅ **shows color** (softer borders) |
| `colored_n5_basemat.3mf` | `basematerials` | ❌ **no color** (surprise — Bambu ignores it) |
| `colored_n5_basemat.obj` | OBJ+MTL face color | ✅ **best** — color + crispest borders |

**Format decision: OBJ+MTL is primary** (works + cleanest borders). `colorgroup` 3MF is the 3MF
fallback when a `.3mf` is required. `basematerials` is **out** (no color in Bambu). `colorize_3mf.py`
defaults reverted: `--encoding colorgroup`, and `--obj` is the recommended output.

### EXP-009 — quantization quality: RGB vs shading-robust Lab  (2026-06-05)
- **Problem (user):** colors "not very good — skin has darker colors in areas without light"
  (baked shading splits one region into multiple clusters).
- **Setup:** pbr=false GLB, n=5. A = RGB clustering; B = Lab with `--luma-weight 0.4` (downweights
  lightness so lit/shadow skin cluster together). New `colorize_3mf.py` decouples the clustering
  metric (feature space) from the displayed color (true cluster-mean RGB).
- **Result:** B reduced the skin-shadow split slightly (shadow-skin cluster 6.6%→5.2%) **but merged
  more of the grey jeans into black** (jeans 18.6%→12.3%). Net: a wash — helping skin hurts
  dark-region separation.
- **Conclusion:** **blind quantization has a ceiling.** It can't simultaneously (a) keep a
  high-tonal-range region (skin) together and (b) separate distinct *parts* that share a color
  (hair/shirt/shoes, all near-black). No clustering space fixes both at once.

### → Next unlock: segmentation-guided coloring (the original "submesh" idea)
The robust fix is to stop relying on color alone and bring in **geometry**:
- Use Tripo **`mesh_segmentation`** to split into parts (hair, torso/shirt, legs/jeans, etc.).
- Assign **each part one solid color** sampled from the texture / 2D reference.
- This fixes BOTH failure modes: a part = one flat color (shading can't split it), and hair vs
  shirt vs shoes are separate parts even though similarly dark.
This is exactly the user's original instinct (color per submesh). EXP-009 is the evidence it's
needed. **Try `mesh_segmentation` next** and see if part granularity matches the paint regions.

### EXP-010 — segment-based coloring: THE breakthrough  (2026-06-05)
- **Setup:** `mesh_segmentation` on base `person_1` → **11 parts** (GLB sub-meshes). New
  `scripts/segment_colorize.py`: samples each part's dominant color from the textured GLB
  (`002_pbr_false`, via nearest-vertex KD-tree median), groups the 11 parts into N filament colors
  by size-weighted k-means, merges parts into one mesh with per-face filament labels, exports
  OBJ+MTL / colorgroup-3MF + preview.
- **Segmentation quality:** parts map cleanly to real regions — **hair is separate from face skin**
  (the exact thing blind quant couldn't do), plus distinct shirt / jeans / shoes / ears / hands /
  eyes. Per-part dominant colors are clean: face `#a54717`, hair `#1f1611`, shirt `#212018`, jeans
  `#403e3a`, shoes `#14130f`.
- **Result:** the colored preview is **dramatically cleaner** than blind quant — **skin is uniform
  (no shadow-split)**, every region a flat solid color, crisp part boundaries. Solves the EXP-009
  complaint. Files: `031_segment_colored/person1_seg_n5.{obj,mtl,3mf}` + preview.
- **Minor warts:** (1) tiny **hands** part got its own filament (`#7c2707`) instead of merging into
  skin — wastes a slot; (2) the two near-blacks (hair+shoes vs shirt+eyes) split into 2 filaments
  (fine, or merge to free a slot). Both are k-means-grouping nits, easily tuned (force skin parts
  together / pick N / hand-map parts→filament).

### ✅ Working pipeline (v1)
```
image_to_model (texture=false)            # geometry  -> base task
  ├─ texture_model (pbr=false)            # color hint -> textured GLB
  └─ mesh_segmentation                    # parts      -> segmented GLB
segment_colorize.py(segmented, textured)  # per-part color -> N filaments
  -> OBJ+MTL (primary) / colorgroup 3MF   # slicer-ready, flat colors, no shading
```
Color count N is a parameter; segmentation removes both blind-quant failure modes (shading splits,
same-color parts). **Next: verify `person1_seg_n5.obj` in Bambu; tune part→filament grouping.**

### EXP-011 — semantic 3-color (hair / skin / clothes)  (2026-06-05)
- **Why:** user feedback on EXP-010's k-means grouping — beard uncolored (got skin), hands black,
  neck too red. For 3 colors, k-means-by-color fails (hair≈clothes≈near-black). Need **semantic**
  classification: skin by color, then hair-vs-clothes by **height** (head region vs body).
- **Identified all 11 parts** (rendered `parts_grid.png`): 0/10=ears, 4=face (skin); 1/2=eyes,
  8=hair, 5=beard (hair); 3/9=shoes, 6=jeans, 7=torso **with arms+hands fused in** (clothes).
- **Tool:** `segment_colorize.py --scheme semantic3` — `is_skin()` (warm + bright R) → skin;
  else height > `--head-line` (0.45) → hair, else clothes. Configurable `--skin-min-r` excludes
  facial hair from skin.
- **Result:** clean 3-color — hair `#1f1610`, skin `#a64413`, clothes `#2b2923`. **Beard now hair,
  skin uniform (no shadow split), shirt+jeans+shoes one clothes color** (as requested). Files:
  `032_semantic3/person1_hsc.{obj,mtl,3mf}`.
- **Known limitations (honest):**
  1. **Hands stay clothes-colored** — segmentation fused hands+forearms into the shirt/torso part
     (#7), so they can't get skin color from geometry alone. Fix options: a per-face skin-color
     *override* within clothes parts (rescues hands, small risk), or finer segmentation. Not done yet.
  2. **Clothes = 1 color** merges black shirt + grey jeans (the 3-color ask). Bump to 4 (split
     jeans) trivially later.
  3. `--head-line`/`--skin-min-r` defaults are tuned on this model; may need per-figurine nudging
     until we make them adaptive.

### EXP-012 — beard/eyebrow fix + cheap iteration cycle  (2026-06-06)
- **Two problems:** (1) beard & eyebrows still uncolored — they're **texture-only detail baked into
  the face mesh**, no separate geometry, so segmentation can't catch them; (2) the splat preview was
  too speckly to even verify fixes.
- **Cheap cycle:** everything after the segmented + textured GLBs is **local, no API** — one
  `segment_colorize.py` run is **~10s**. Rebuilt `render_preview` (3×3 disk-splat + occlusion +
  supersample, **front-face | side** views) so beard/brows are clearly visible. Iterate freely.
- **Fix:** within-skin override — faces inside a SKIN part whose actual texture color is very dark
  (`max(rgb) < --hair-dark-max`, default 95) get reassigned to **hair**. Catches beard, mustache,
  eyebrows; doesn't touch shaded skin (still warm/brighter). Recolored 64.8k faces here.
- **Result:** clean 3-color with **eyebrows + mustache + beard now hair**, skin uniform, clothes
  dark. Files: `033_semantic3_override/person1_hsc.{obj,mtl,3mf}` + preview.
- **Still open:** hands remain clothes-colored (fused into the shirt/torso part). Same trick in
  reverse (clothes→skin for skin-colored faces) would rescue bare forearms/hands — not done yet;
  they're mostly hidden in-pocket here.

### Current best recipe (per person)
```
base = image_to_model(approved.png, texture=false)
texture_model(base, pbr=false)      -> textured GLB   (color hint, flatter)
mesh_segmentation(base)             -> segmented GLB   (parts)
segment_colorize.py --scheme semantic3 --obj           # hair/skin/clothes + beard override
```
Tunables: `--head-line` (hair/clothes height split), `--skin-min-r`, `--hair-dark-max`.

### EXP-013 — re-segment a part? (user idea) — shatters  (2026-06-06)
- **Idea (user):** beard/brows have real relief, so re-segment the head part on its own to split
  them out. (Correct that they have geometry — my "flat" claim was wrong.)
- **New capability built:** Tripo `import_model` — STS upload (`POST /upload/sts/token` → boto3 to
  the returned bucket → `{"type":"import_model","file":{"object":{bucket,key}}}`), and
  `mesh_segmentation` accepts the imported task_id. So **we can now segment any local mesh.**
  (`/upload` is images-only / size-limited; STS handles models. Decimate first — used
  `fast-simplification` to 60k faces.)
- **Result:** segmenting the isolated head → **205 confetti fragments**, not clean beard/brow/eye
  parts. Tripo's segmentation is trained on whole objects; a lone head over-fragments. **Dead end
  for facial features.** Files: `040_face_reseg/`.

### EXP-014 — clean beard/brow override via connected-components  (2026-06-06)
- **Real problem with the override:** the `<hair_dark_max` test grabs shadowed skin (nostrils, eye
  sockets, lip line) → blotchy face. Morphological erode/close barely helped (dark faces are
  contiguous, not speckle).
- **Fix:** facial hair forms a few **large** connected dark masses; shadows are **many small** ones.
  Keep only dark connected-components ≥ `--override-min-faces` (default **400**); drop the rest.
  (scipy `connected_components` over candidate-face adjacency.)
- **Result:** dropped ~11k shadow specks, kept brows/mustache/soul-patch full and clean. 400 is the
  sweet spot (800 starts eroding the brows). Files: `042_cc_override/mf400.*`.
- **Net:** beard/brows colored cleanly **without** Tripo re-segmentation. Current best for the guy.

### EXP-015 — the girl (person_2): 3-color fails, semantic4 works  (2026-06-06)
- **3-color (semantic3) fails for her:** her **pink top is a warm color → classified as skin**
  (skin-colored torso), and even fixed, one "clothes" color would muddily merge pink top + black
  pants. The guy worked only because all his clothing was dark.
- **k-means N=4/5 also bad:** the shaded pink top fragments into 2–3 shades while hair+pants+shoes
  collapse to one black — wastes slots, over-merges.
- **Fix — `--scheme semantic4`** (hair/skin/top/bottom): warm parts split by height (face=skin
  above `--face-line`, top below); dark parts split by height (hair/bottom). With `--skin-min-r 105`
  to include her darker-pink top. Clean result: dark hair, skin face, pink top, black bottoms.
  Files: `052_p2_colored/person2_sem4.{obj,mtl,3mf}`.
- **Takeaway:** color count should match the subject — monochrome outfit → semantic3, two-tone
  outfit → semantic4. Same machinery, one more height split.

