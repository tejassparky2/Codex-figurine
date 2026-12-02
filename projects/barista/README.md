# barista — 150 mm standing barista figurine

Client art: `approved/barista_art.jpg` (the approved render; Stage 3 input).
Source meshes: `src/dl/tripo.glb`, `src/dl/meshy.glb`, both downloaded from the
client's Drive folder on 2026-11-16.

## Deliverables

| file | filaments | for |
|---|---|---|
| `barista_150mm.3mf` | 6 | the faithful one — needs 5 toolheads (see below) |
| `barista_150mm_u1.3mf` | 5 | Snapmaker U1: 4 toolheads + one M600 |

Both are 70.19 × 53.95 × **150.00 mm**, 943,354 verts / 1,886,746 faces,
**0 open edges, 1 non-manifold edge, 1 body**, `verify_3mf.py` passed.

## Which generation, and why

Tripo beat Meshy here — the reverse of the wedding-couple job, so this is not a
rule about either service, it is a per-job test:

| | Tripo | Meshy |
|---|---|---|
| faces (welded) | 1,886,753 | 658,802 |
| open / non-manifold | 13 / 7 | 0 / 0 |
| median triangle | 0.150 mm | 0.188 mm |
| **the back** | crossed straps, buckle, tied bow, jeans pockets | one flat dark slab, no straps |
| face | clean, eyes open, irises read | squintier, heavier wrinkles, noisy hair |

The back decided it. Meshy's apron back is not the apron in the art. Tripo's
thirteen defects are all sub-0.35 mm pinholes in the apron and legs, closed by
`repair.py` (cut the faces on each non-manifold edge, fan-fill the boundary,
repeat); one non-manifold edge survives and is harmless.

Both models are already finer than a 0.4 mm nozzle resolves, so neither buys
detail the printer can print — the comparison is about what is *modelled*, not
about triangle count.

## Palette — spools, not art hexes

Printing hexes are the filament actually on the shelf (see the stock photos of
2026-11-16), not the art's own colours. There is no cream spool, so the ivory
shirt, towel, sneakers and cup all print Pure White. **Jeans are black at the
client's request**, not the art's navy.

| slot | filament | hex | where | area |
|---|---|---|---|---|
| 1 | Pure White | `#F4F2ED` | shirt, towel, sneakers, cup, teeth, sclera | 32.8% |
| 2 | dark chocolate | `#3B281D` | apron, towel stripes, eyes, mouth | 15.3% |
| 3 | tan | `#A0683C` | straps, belt, rivets, pocket trim, crema | 6.9% |
| 4 | black | `#1C1C1C` | jeans | 17.3% |
| 5 | Apricot Skin | `#E8A87C` | face, neck, hands | 12.8% |
| 6 | Simply Silver | `#A5AAAE` | hair, moustache, brows, milk jug | 14.8% |

## How the colour was derived

`prep.py` → `repair.py` → `color.py` → `u1.py`, all idempotent.

Gathering tones are measured on **this** model at K=22 with z and radius
recorded per cluster, then routed by position as well as by colour. Three
things are the same colour in Lab and must not be: grey hair (z 118–148), the
steel jug (z 68–82, r 21) and deep fabric shadow (neutral, L≈14, everywhere).
z told them apart.

Above the neck the model gets a **separate tone list and full lightness
weight**. With one global list the eyebrows printed pure white and half the
moustache with them: the brow band measures Lab 43/6/21 and the moustache band
61/5/18 — warm *greys*, which the body list reads as cream in shadow. The 0.5
lightness discount that stops fabric shading from splitting a garment is
exactly wrong on a head, where grey hair and white teeth differ in L and almost
nothing else.

Dark brown is offered above the neck **only inside an eye box and a mouth box**.
Given the whole head it went into the hair crevices on the crown and into the
shadow under one eyebrow, where it read as a second brow.

Finally a speckle pass: a connected component under 3 mm² whose boundary is
≥70% one other filament takes that filament. That removed the last brow streak
and the grey flecks in the whites of the eyes — 1,322 faces in total.

## Printing it on the U1

`layers2.py` reports, over 0.2 mm layers, which filaments are live and which
pairs never share one. A pair that never shares a layer can share a toolhead
behind a single M600; a pair that overlaps anywhere cannot.

**`barista_150mm_black_u1.3mf` � four filaments, no change at all.** Max four
live in any layer. One spool per toolhead:

| toolhead | filament |
|---|---|
| 1 | Pure White |
| 2 | dark chocolate brown |
| 3 | Black |
| 4 | Apricot Skin |

**`barista_150mm_u1.3mf` � four toolheads and one M600.** Once the straps went
black, black runs 9.2�114.2 mm and silver hair 117.2�150.0 mm: disjoint. So
toolhead 3 starts with black and swaps to Simply Silver anywhere in
**114.2�117.2 mm** (use 115.5). Max four filaments live in any layer.

| toolhead | filament |
|---|---|
| 1 | Pure White (the jug prints white here) |
| 2 | dark chocolate brown |
| 3 | **Black, then Simply Silver at z 115.5 mm** |
| 4 | Apricot Skin |

`scripts/insert_m600.py` puts the change into the sliced G-code on the right
toolhead.

The two five-filament files keep the steel jug as its own colour and need five
toolheads; they are the reference versions, not the ones to slice.

## The black-haired variant

Silver does two unrelated jobs and they separate cleanly by height: hair, brows
and moustache above z 117 (10.5% of area), the steel milk jug at z 66�90
(4.2%), and 0.07% of flecks low down. So "make the hair black" is a recolour of
the head band only � the jug stays steel in `barista_150mm_black.3mf`, and goes
white only in the four-filament cut.

## Deviations from the approved art

- **jeans black** instead of navy, and **apron straps black** instead of tan �
  both asked for after seeing the renders;
- ivory shirt / towel / sneakers print **white** (no cream spool);
- the crema on the cup is dark brown, not tan;
- a black-haired alternative exists that the art does not show.

## Renders

Two kinds, and they are not interchangeable.

`render_lab.py` is flat, even and orthographic. Its job is to show which
filament a face is in, and every colour decision in this folder was made from
it, full-frame on the head rather than from a thumbnail.

`hero.py` is the customer-facing one: three-quarter perspective on a 196 mm
lens, four area lights, a vertical gradient backdrop and a shadow-catcher floor
so there is no floor seam, only a contact shadow. **Never judge colour from a
hero render** -- the falloff hides exactly the speckle the flat render exists
to show.

`sheet.py` renders all four sides in one Blender session and **locks a single
lens across them**. Fitting each angle separately makes the figure a different
size in every frame, which defeats the point of a turnaround -- the customer
cannot compare the back to the front if the back renders 8% larger. Camera and
lights orbit together, so each side is lit the same way.

The backdrop took four tries. A plain floor plane leaves a hard tonal line
where its far edge meets the world, right behind the feet; a cyclorama at
420 mm, then 1100 mm radius only moved the line, because from a camera this
close the curve subtends almost no screen space, and raising the camera did not
help either. Catching only the shadow removes the seam by removing the floor.

### Render cost

About three minutes per view: Cycles path-traces 1,886,746 triangles at 380
samples. Switching to OPTIX on the RTX 3050 made **no measurable difference** --
still three minutes -- so the cost is not in the ray tracing. Eight views is
half an hour.

If that becomes a problem the fix is to render from a decimated copy. A
1200x1600 frame cannot resolve 0.15 mm triangles; 150k faces would look
identical and render in a fraction of the time. The delivered 3MFs keep the
full mesh either way -- this would be a render-only decimation.

## Checks run

`selftest.py` not re-run (nothing in `scripts/` was changed).
`render_3mf.py` → `views.png`, `views_u1.png`. Blender Cycles flat-filament
renders → `final_0.png`, `final_180.png`, `final_u1.png`, `lab_head.png`,
`lab_torso.png`, `eyes.png`. `verify_3mf.py` passed on all four files.

**No file here has been opened in a slicer.**

## Eye fix (2026-11-17)
User: "fix the left eye, make it same as right eye". The figure's right eye (image-left from the front) had
its iris pushed into the inner corner, with white only at the outer corner. `fix_eye.py` copies the good
eye's pattern across in normalised (across, up) coordinates, smooths it, and whitens everything outside the
good eye's iris band (t 0.26-0.67) below the lash line. That changes 178 + ~170 faces in `labels.npy`
(backup `labels_before_eyefix.npy`). Then `variants.py` rebuilds all four files; areas are unchanged to
0.01%. `black.py` is SUPERSEDED: it predates the black-straps decision, so don't run it.
Close-up: `eyes_before_after.png`, hero: `hero_black_u1_eyefix.png`. verify_3mf passed 4/4. Not opened in a slicer.

## Round 3 (2026-11-21): owner feedback from Snapmaker Orca
- `barista_150mm_black_u1.3mf` used `<m:colorgroup>`; **Snapmaker Orca imports that uncoloured**. Deliver
  `Barista-U1-150mm-paint.3mf` (Orca `paint_color`, T1 Pure White, T2 dark chocolate, T3 Black, T4 Apricot), centred
  on the U1 plate (printable 0.5..270.5 x 1..271).
- Owner: "eyes should be black not brown, leaks in coffee, hair/moustache/eyebrow edges not smooth and not painted";
  then (circled): skin patches in eyes, skin between moustache and teeth, brow tails missing, lash line.
  `tools/fix_r3.py` (EXACT level-set cuts through the triangles, surface unchanged):
  - hair, brows, moustache from the texture (grey chroma ~1 vs skin ~53; < 25, brows < 30 in brow boxes), 0.45 mm
    gaussian on the vertices, cut at 0.5; moustache taken down to the teeth;
  - eyes: semi-realistic recipe -- white opening (skin holes filled), round black iris r 0.80 mm (0.62 x opening
    height, same both eyes) clipped by the upper lid, 0.22 mm lash line, no catchlight;
  - coffee: brown crema circle + exact white heart (was skin foam, black specks, shapeless rosetta).
  `tools/export_r3.py` writes the 3MF. verify_3mf passed (0 open edges, the 1 known non-manifold edge, 1 body).
- Customer request: "all about coffee" on the apron. `tools/add_text.py`: white (T1) Arial Black, two lines, on the
  lower apron below the strap end (owner moved it there from the bib), box x -5.5..18.5, z 43.6..54.0 mm: "all about"
  3.6 mm tall, "coffee" 5.0 mm. Mesh refined to 0.1 mm edges under the text, exact SDF cut; only front-facing faces
  (no white on the inside of the apron sheet: 0.00 mm2 back-facing). Export: SRC=tools/r4.npz python tools/export_r3.py.
- Review leaks fixed in fix_r3.py: black line under the teeth -> skin (never black in a mouth), black patches in both
  shirt cuffs -> white.
- 2026-11-22: Orca flagged 12 non-manifold edges (Repair). Do NOT use Orca Repair on painted files. tools/fix_topology.py: micro edges <0.005 mm welded (1118), the inherited 4-face edge split with each fan nudged 0.01 mm; now 0 open / 0 non-manifold, watertight, 1 body, even after slicer-style vertex welding. Eyes: semi-realistic rule inside the approved (sculpted) opening, iris r 0.91 = 0.8 x visible height.
