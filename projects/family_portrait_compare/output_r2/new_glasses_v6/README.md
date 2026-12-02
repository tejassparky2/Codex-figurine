# Family #00025: glasses version 6, for the Bambu A1 (2026-12-03)

Owner: "The new glass also didn't got printed" (v5, photo in `../new_glasses_v5/print_photo/`). Third failure in a
row: v3 broke in use, v4 was spaghetti on pins, v5 lost the front.

## Why v5 failed

The photo shows one set: on both pairs the arms and their support walls printed, the standing front (the lens
rings) is a tangle. Measured on the v5 G-code with the new check `new_frames/gcode_overhang.py`:

1. **The lens bottoms were printed in the air.** Each ring touched the plate on a dot of 4.6-11.3 mm² (5 dots,
   38 mm² for both pairs). The second layer (z 0.32) already reached 1.0-1.7 mm past that dot with nothing under it,
   and the ring kept growing sideways at 77-82° from vertical for 5-11 layers (to z 0.8-1.04). 6 such places per set.
2. **The same at the top.** Where the rings close (z 6.4-10.0) each layer reached 1.1-1.4 mm into the air, at
   78-82°. 7 places per set.
3. **Tall on a dot.** The ring sides stood 4.8-7.3 mm tall on those dots before they joined anything: height over
   contact width up to 5.2. The brim held the dot down, but a 0.2 mm brim cannot stop a lever.
4. Overhanging layers curl up; the nozzle hits the curl and pushes; a tall piece on a dot comes off. Then the rest
   of the front prints into nothing.
5. In total 257 mm² of unsupported overhang summed over height, in 52 chains; the check lists 28 failures (13 in the air,
   10 long shallow overhangs, 5 tall stacks on a dot).

The arms held because they sat on wide walls (131-170 mm² of plate, height over width under 0.9).

Why no check caught it: the slicer warning and `gcode_islands.py` ask "is there something under it", and
`gcode_columns.py` looks for thin pins. None measured how far a layer hangs past the one below, or how small the
footing of a standing piece is. `gcode_overhang.py` does both: v4 FAIL (40), v5 FAIL (28), v6 PASS.

## What v6 changes

The glasses are the same v4/v5 pair (same rims, same back fitted to the face). They are now **three flat pieces
per pair** instead of one standing piece:

- **Front, lying face UP.** One flat cut 4.6 mm behind the front, through the two hinge blocks. The two cut faces
  (12-14 mm² each) lie on the plate; the back of the rims (the glued, hidden side) is on slicer supports
  (median 1.7 mm above the plate). The piece is 5.8 mm tall and 33-34 mm wide: nothing stands.
  The front is the top surface, never on the textured sheet.
- **Two arms**, each standing on its own straight bottom edge: 50-56 mm² on the plate, 5.2-5.7 mm tall,
  no support under them. Dad's arms get a small support block beside the inner (glue) side.
- **Joint:** the arm's flat end is glued to the flat face of the hinge block, behind the end piece of the front.
  The arm is also glued along its inside to the hair, as before. All glue is hidden.
- A side effect that helps: the rim loops are now printed as closed rings inside each layer. In v3-v5 the layers
  ran across the rims, the weak direction.

### Compared by measurement (same slicer settings, with slicer supports)

| | (s) one piece standing, as v5 | (a) one piece upside down | **(b) v6: front face up, arms separate** |
|---|---|---|---|
| height | 11.5 mm | 16.0 mm | 5.8 mm |
| glasses' own plate contact | 24 / 16 mm² | 3.5 / 1.4 mm² | fronts 24 / 27 mm², arms 50-56 mm² each |
| `gcode_overhang.py` | FAIL: 4.8 mm tall on 6.7 mm², 1 island in mid-air | FAIL: 3.7 mm tall on 2.7 mm², 1 island in mid-air | **PASS** |
| unsupported overhang summed | 21 mm² | 4 mm² | 0.8 mm² |
| supports touch | inside the lens rings and under the rims (seen) | the top of the brow bar (seen from above), inside the rings | only the back (glued) and the inner side of dad's arms |
| time, 1 set | 70 min | 72 min | 56 min |

A one-piece pair cannot lie flat: the arms stand at right angles to the front, so either the front or the arms
must stand 16-28 mm tall. That is why the pair is cut.

## Files

- `Family-00025-glasses-v6-Bambu-A1-print-2sets.3mf`: **print this.** Two of each pair (one spare). 1 h 44 min, 8.0 g.
- `Family-00025-glasses-v6-Bambu-A1-print-1set.3mf`: one of each. 56 min, 4.0 g.
- `Family-00025-glasses-v6-1set.3mf`, `-2sets.3mf`: the same plates without slicer settings.
- `v6_preview.jpg`: both pairs on the faces from the front and from the side (arm tinted), and the plate as it
  prints, drawn from the G-code, with each piece named.
- `_bambu_1set/`, `_bambu_2sets/`: G-code, `result.json`, the presets used, `overhang.json`.

Both print files: A1 0.4 nozzle, Textured PEI 65 °C, 0.12 mm, **slicer supports ON** (normal, threshold 40°, top gap
0.12 mm, 3 interface layers, expansion 0.8 mm), 3 walls, 100 % zig-zag, Arachne, brim 5 mm joined to the part,
black PLA, 220 °C (225 first layer), outer wall 30 mm/s, travel 150 mm/s at 3000 mm/s², lift 0.6 mm.
Do not let Bambu Studio auto-arrange or auto-orient the plate.

## Checks run

| | v4 (failed) | v5 (failed) | v6, 1 set | v6, 2 sets |
|---|---|---|---|---|
| Bambu Studio CLI `warning_message` | empty | empty | empty | empty |
| `gcode_overhang.py` | **FAIL, 40** | **FAIL, 28** (2 sets: 40) | PASS | PASS |
| unsupported overhang, summed over height | 268 mm² | 257 mm² | 0.8 mm² | 1.5 mm² |
| worst single layer past the layer below | 1.81 mm | 1.72 mm | 0.39 mm | 0.39 mm |
| longest bridge | 2.7 mm | 2.7 mm | 0.8 mm | 0.8 mm |
| most slender standing stack (height / contact width) | 4.9 (7.3 mm on 5.1 mm²) | 5.2 (7.3 mm on 5.1 mm²) | 2.0 (arm, 5.7 mm on 41 mm²) | 2.0 |
| `gcode_columns.py` thin columns | **10** | 0 | 0 | 0 |
| first layer without brim | 109 mm² | 809 mm² | 2043 mm² | 4057 mm² |
| height | 11.5 mm | 11.5 mm | 5.84 mm | 5.84 mm |
| time, plastic | 33 min, 2.4 g | 70 min, 4.3 g | 56 min, 4.0 g | 104 min, 8.0 g |

- Pieces: dad front 34.3 x 16.0 x 5.84 mm, arms 23.8 and 23.5 mm long; mom front 32.8 x 14.3 x 5.84 mm, arms 24.9 and
  19.6 mm long. Front + two arms = the v5 pair exactly (dad 448.1 + 215.9 + 190.0 = 854.0 mm³; mom 850.7 mm³).
- Joint faces: dad 11.8 and 12.1 mm², mom 13.8 and 13.3 mm².
- Strength: the rims are the v4 mesh, not changed. `rim_sections.py` on v4: weakest section 2.89 mm² (dad),
  2.72 mm² (mom); median 5.03 / 4.75 mm². Not re-measured here.
- `verify_3mf.py`: 4 of 4 files pass (0 open edges, 1 body per object; one warning: 2 non-manifold edges on mom's
  front).
- `gcode_islands.py` lists 10 small islands (0.16-1.2 mm²) "with nothing under them" on the 1-set plate. That tool does
  not know about the support gap: each sits on support one layer (0.12 mm) lower. `gcode_overhang.py`, which
  counts support under a gap, finds 0.
- The front of the glasses spans about 0.9 mm in height as it lies (it is slightly curved), so it is printed as
  about 8 layer steps.
- **Not done:** not opened in the Bambu Studio window, not printed. The butt joint has not been tried in the hand.

## At the printer

1. Wash the textured plate with dish soap and hot water, dry it, do not touch the middle. A thin coat of glue stick
   where the parts go is fine.
2. Open the 2-sets file. Check it says A1 / Textured PEI / **supports on (normal)** / brim 5 mm. Send it. Do not
   re-arrange.
3. First layer: per pair one wide support patch with two small solid squares in it (the hinge blocks), and two
   thin strips with a brim (the arms). All flat. If an arm strip lifts, stop and restart.
4. The whole print is under 6 mm tall. If one piece fails, skip that object on the printer and let the rest finish.
5. Let the plate cool, then flex it. Take off **one pair at a time** and keep its three pieces together: the rows
   are, from the bed front, dad, mom (then dad, mom again in the 2-sets file).
6. Front: peel the support off the back with a fingernail or tweezers. It leaves a rough back; that is the glue
   side. Trim the brim at the two block faces with a blade.
7. Arms: trim the brim along the bottom edge. Pull the small support off the inner side of dad's arms.
8. Glue the front on the face first, as in the v4 notes: gel super glue along the back of the rims.
9. Then each arm: the arm lying LEFT of the front on the plate goes on the front's LEFT end as it lay there. The
   thick end, which pointed to the back of the bed, is the hinge end. Gel glue on the flat end face and along the
   inside of the arm; push the end against the block and press the arm onto the hair. Each arm's inside is shaped to
   its own side of the head, so a swapped arm will not seat.

## Residual risks

- **Not printed.** Three versions passed their checks and failed on the printer. The new check is built from one
  failure; its limits (1.0 mm in the air, 55° for 1.5 mm, 25 mm² footing, height 2.5 x width) are strict but not
  proven the other way round. It also counts slicer support as solid.
- The front of the glasses is now a top surface: fine line pattern and about 8 small layer steps instead of the
  smooth side-wall look. No sheet texture. If the owner dislikes it, ironing the top is the first thing to try.
- The back comes off the support rough, and can sit 0.1-0.2 mm proud. Gel glue fills that; scrape if a rim rocks.
- Three pieces per pair: the arm must be placed by hand. The joint line sits behind the end piece, black on black;
  it can show as a hairline from the side.
- The arms stand 5.2-5.7 mm tall on a strip about 2.2 mm wide (the check measures 2.9-3.6 mm, height/width 1.5-2.0).
  It is the most slender thing on the plate. It is a plain solid rib with 41-47 mm² on the plate plus brim.
- The seam is set to "back": on the lower edge of the rims and at the hinge end of the arms. Not checked by eye.

## Made by

```
python new_frames/export6.py output_r2/new_glasses_v6 --copies 1      # and --copies 2
bash   new_frames/slice6.sh  output_r2/new_glasses_v6/Family-00025-glasses-v6-2sets.3mf output_r2/new_glasses_v6/_bambu_2sets
python new_frames/gcode_overhang.py output_r2/new_glasses_v6/_bambu_2sets/plate_1.gcode
python new_frames/gcode_columns.py  output_r2/new_glasses_v6/_bambu_2sets/plate_1.gcode
python scripts/verify_3mf.py output_r2/new_glasses_v6/*.3mf
python new_frames/preview_v6.py output_r2/new_glasses_v6 output_r2/new_glasses_v6/_bambu_1set/plate_1.gcode output_r2/new_glasses_v6/v6_preview.jpg
python new_frames/compare_v6.py <dir>      # the two one-piece candidates of the table
```
The print file is `_bambu_*/sliced.3mf` copied under its delivery name.
