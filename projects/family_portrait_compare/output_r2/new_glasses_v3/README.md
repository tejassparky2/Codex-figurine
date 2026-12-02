# Family #00025: glasses version 3 (2026-12-02)

## What the owner said about version 2, as printed

- "frame should not have very wide in front"
- "make the end frame wider so I get enough space to glue it" (an arm broke off at the hinge)
- "change print position, the sheet look is getting on it" (printed face-down on the textured plate)
- "make the specs more like this previous model" (the r3 print, photo)

## What changed

| | r3 (earlier print) | version 2 (printed) | version 3 |
|---|---|---|---|
| rim width face-on | 1.20 (dad) / 1.28 (mom) | 1.44 / 1.54 | about 1.25 / 1.30 (as traced, not widened) |
| front | curved | flat (for face-down printing) | curved, as traced |
| depth | ~1.6 | 2.5 to 2.7 | at least 2.0 (strength is hidden behind the rim) |
| arms | part of the print | one piece with the front, printed standing up | separate, printed on their bottom edge |
| print | part of the figurine | front face down on the sheet | front STANDING UP: side-wall finish like r3, no sheet pattern |

- **Joint:** behind each end piece is a joint block. The frame side is 2 mm long, about 0.5 mm taller and 0.8 mm
  thicker than the arm, and the arm's first 1.5 mm matches it. The glue face is about 2.6 x 2.5 mm, against
  2.3 x 1.7 mm for the plain arm. The block grows only up and inward, so from the front the frames are no wider.
- **Nose marks:** still covered. The rim is carried 0.3 mm past each mark and brought forward up to 0.7 mm there
  only. Visible from 9 angles: at most 0.46 mm² (dad, from below at a grazing angle).
- **Arms:** unchanged from version 2. They run to the front of the ear, and their inner faces are cut to the hair
  (glue seat on black).

## Files

- `Family-00025-glasses-v3-all.3mf`: two fronts and four arms on one plate, black PLA.
- `new_glasses_v3_preview.jpg`: the pairs on the faces, and the plate.
- `r3_v2_v3_compare.jpg`: earlier print vs version 2 vs version 3, front and 3/4.
- `export_v3_report.json`; `_slice012/` (OrcaSlicer 2.4.2 CLI slice).

## Checks run

- `verify_3mf.py`: passes, 6 watertight bodies.
- Slice (OrcaSlicer CLI, 0.12 mm, supports off): 92 layers, about 15 min, 1.1 g. The lens tops print as bridges.
- Not run: `print_gate.py`, which is for painted multi-colour figurines. Not opened in the Snapmaker Orca GUI or
  Bambu Studio. Not printed.

## Print

- Black PLA, 0.12 mm layers, supports OFF, brim ON. Leave the pieces as laid out.
- Wall loops 3 or 4, infill 100 %.
- Slow overhangs and full cooling (the lens tops bridge about 13 mm).
- If the lens tops sag, turn on tree supports "on build plate only" for the two fronts only.

## Glue on

1. Shave old stubs flush.
2. Dry-fit the front: the nose pads sit on the marks.
3. Glue the front at the nose with gel super glue and activator.
4. Glue each arm: a dab of gel on the joint face, butted against the frame's joint block, and a thin line along the
   arm's inner face onto the hair. Mist activator on the hair and joint spots only (white haze otherwise).

## One-piece version (owner: "ok with support, no need double glue") - `Family-00025-glasses-v3-onepiece.3mf`
- Same as version 3, with the arms joined to the frame through the strong joint block. One piece per person, so no
  arm gluing.
- Front surface: version 3 printed with bumps ("why the frame seems broken uneven"). The traced front of the old frame
  was uneven (0.14 mm RMS dad, 0.24 mm mom, bumps up to 0.5 mm). It is now a smooth fitted curved surface, and the
  outline is smoothed too.
- Checked against the earlier print (the bracelet one): about the same shape and width, slightly deeper.
  `onepiece_vs_earlier.jpg`.
- Copying that print's frame outline directly was tried and dropped: on mom it took in bumps where the frame met the
  brows, and the nose marks showed more (up to 0.6 mm²).
- Print: each pair STANDS UP as worn (front is a side wall: glossy, no sheet pattern).
  - Supports ON: tree, "on build plate only" (they go under the arms).
  - Brim on, 0.12 mm.
  - OrcaSlicer CLI: 92 layers, about 38 min, 4.4 g with supports.
- `verify_3mf.py` passes, 2 watertight bodies. Marks visible from 9 angles: at most 0.43 mm² (dad, from below).
- Glue: gel super glue on the nose pads and along the arms' inner faces on the hair; activator on hidden spots only.

### One-piece, update (same evening)
- "why it seems broken here": the nose-mark pad stuck out as a lump under the bridge, and the rim walls showed fine
  diagonal steps. Fixed:
  - the pad is now blended into the rim (closing 1.0 mm, smoothing 0.4 mm);
  - the outline is a smooth distance field (no 0.05 mm pixel steps on the walls);
  - the sliver removal no longer touches normal surfaces;
  - stronger mesh smoothing.
- "make back of strap wider which we glue": the last 6 mm of each arm is now a glue paddle, 2 mm taller (it grows up
  into the hair, clear of the ear) and 0.4 mm deeper into the hair, cut to the hair's shape.
- "its getting too much support": slicer supports OFF. Four built-in snap-off posts per pair hold the arms (1.3 mm
  stem, 0.6 mm tip at the arm, 3.2 mm foot). Bend them sideways to break them off; the spot is under the arm, in the
  hair. Picture: `posts_on_plate.jpg`.
- Checks: `verify_3mf` passes (1 body per pair). OrcaSlicer CLI at 0.12 mm with supports OFF: 91 layers, 18.5 min,
  1.4 g (the owner's tree-support slice was 3.6 g, 2.4 g of it support). Marks visible at most 0.34 mm².

### One-piece, second update (owner circled dad's lower inner corner: "still it seems broken here")
- Cause: the old frame was sunk into the side of dad's nose there. The nose surface sits only about 0.5 mm behind the
  frame front, so the head cut left the rim very thin, and the sliver removal then cut it to a waist (seen by dumping
  each build stage).
- Fix:
  - the front comes forward evenly 0.6 to 0.7 mm (for the cover over the marks);
  - a gentle swell (up to 0.55 mm, spread over about 5 mm) keeps at least 1 mm of frame in front of the nose;
  - near the nose the cut follows one smooth face surface, never closer than 0.6 mm behind the front;
  - near the nose the sliver removal only takes hair-thin bits.
- Glue ends: the last 8 mm of each arm is a paddle, 2.5 mm taller (upward, into the hair), its inner face cut to the
  hair with an even 0.14-0.15 mm gap (ideal for gel super glue). Glue seat on the hair: 78 mm² (dad), 98 mm² (mom),
  none on skin. Picture: `closeups_nose_and_glue_ends.jpg`.
- Checks: `verify_3mf` passes, 1 body per pair. Supports OFF with the built-in posts: 91 layers, 19 min, 1.6 g. Marks
  visible at most 0.23 mm².

### One-piece, third update (owner circled a step under dad's corner, seen from below)
- Cause: the edge of the nose-only smooth-cut zone left a step. Now one smooth face cut covers the whole front except
  the outer ends, where the old arm sits behind the end piece. The back surface is smoothed too, so the face-shaped
  areas no longer start and stop as ragged cliffs.
- Checked from the front, below-left, below-right and straight below: `closeups_nose_all_angles.jpg`.

### Bambu A1 print file (owner: "send print from bambu with all settings") - `Family-00025-glasses-v3-Bambu-A1-print.3mf`
- A Bambu Studio project, sliced by Bambu Studio itself, with the settings inside. Open, Slice, Print.
  - Printer: Bambu Lab A1, 0.4 nozzle, Textured PEI Plate (bed 65 °C).
  - Process: 0.12 mm High Quality, supports OFF (built-in snap-off posts), outer brim 3 mm, 3 walls, 100 % infill
    (zig-zag), Arachne walls, seam at the back.
  - Filament: Generic PLA, black.
- The pairs are turned so the fronts face the front of the bed; the "back" seam lands on the inner faces.
- Glue ends: smooth inner face that follows the hair (median gap about 0.3 mm), no strand pattern.
- Post tips widened from 0.6 to about 0.9 mm. At 0.6 mm Bambu dropped the top layers of two of dad's posts, so in the
  G-code they stopped short of the frame.
- Checks:
  - Bambu Studio CLI slice: no warning, 21.8 min, 1.68 g.
  - G-code island check: one 0.15 mm² dot under mom's arm, in the hair; nothing else starts in mid-air.
  - `verify_3mf` passes, 1 body per pair.
  - Nose marks visible at most 0.23 mm².
- Not opened in the Bambu Studio GUI; not printed.
- Command: `scripts/slice_cli.py <onepiece.3mf> -o _bambu_print --slicer-exe "C:/Program Files/Bambu Studio/bambu-studio.exe" --machine "Bambu Lab A1 0.4 nozzle" --process "0.12mm High Quality @BBL A1" --filament "Generic PLA @BBL A1" --filaments 1 --label glasses --set process.enable_support=0 --set process.sparse_infill_density=100% --set process.sparse_infill_pattern=zig-zag --set process.wall_loops=3 --set process.brim_type=outer_only --set process.brim_width=3 --set process.brim_object_gap=0.1 --set process.seam_position=back --set process.wall_generator=arachne --set filament.filament_colour=#000000 --set "process.curr_bed_type=Textured PEI Plate" --set "machine.default_bed_type=Textured PEI Plate" --extra --curr-bed-type "Textured PEI Plate"`
