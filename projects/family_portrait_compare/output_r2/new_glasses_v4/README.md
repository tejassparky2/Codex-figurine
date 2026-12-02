# Family #00025: glasses version 4, strong (2026-12-02)

Owner, after printing the one-piece v3: "The 3 of family specs got broke, it has no depth or strong ... i want it
strong as that baby bracelet model" (the r3 print, where the frames were printed as part of the heads).

## Why v3 broke

v3 was a thin pair floating in front of the face, held only at the nose and at the arm ends:
- rims 2.0 mm deep;
- arms 1.7 mm thick;
- the back touched the face only where the face was within 1 mm.

The r3 frames were as slim, but they were part of the head, so the face held them all round. The weakest places were
the lower inner corner of each lens beside the nose. The traced rim there was only 0.95-1.07 mm wide, and the nose
sits 1.75 mm behind the front, so the rim could not get deeper there.

## What changed (same outline and curved front as v3)

| | v3 (broke) | v4 |
|---|---|---|
| rim depth | at least 2.0 mm | at least 3.2 mm; the back follows the face wherever it is within 3 mm, so the frame rests on nose and cheeks like the r3 |
| contact with the face (glue) | 26 mm² dad, 30 mm² mom | 64 mm² dad, 61 mm² mom (2-2.5x) |
| thinnest rim, face-on | 0.95-1.07 mm | 1.25 mm (only the thin spots widened, by up to 0.25-0.34 mm) |
| weakest rim cross-section | 1.95 mm² dad, 2.05 mm² mom | 2.89 mm² dad, 2.72 mm² mom |
| typical rim cross-section | 2.6 mm² | 5.0 mm² dad, 4.75 mm² mom |
| arms | 1.7 x 2.35 mm | 2.2 x 2.75 mm (dad), 2.2 x 3.2 mm (mom); about 2-2.5x stiffer |
| hinge block | +0.5 mm taller, +0.8 mm wider | +1.0 mm taller, +1.0 mm wider, 2.5 mm taper into the arm |
| volume | 555 / 571 mm³ | 854 / 851 mm³ |

The cross-sections were measured across the rim at every point of its centre line, through the full depth
(`new_frames/rim_sections.py`). From the front the frame looks the same as v3. The extra depth is behind the rim.

## Files

- `Family-00025-glasses-v4-Bambu-A1-print.3mf`: the Bambu Studio project with every setting, for the A1.
  - A1 0.4 nozzle, Textured PEI 65 °C, 0.12 mm layers.
  - Supports OFF: built-in snap-off posts, 9 under dad's pair and 7 under mom's.
  - Outer brim 3 mm, 3 walls, 100 % zig-zag infill, Arachne, seam at the back, black PLA.
  - **Nozzle 230 °C** (was 220) for stronger layer bonding.
- `Family-00025-glasses-v4-strong.3mf`: the two pairs on the plate, standing up as worn, without slicer settings.
- `v3_vs_v4_preview.jpg`:
  - the glasses alone from the side and from above, v3 next to v4;
  - v4 on each face from the front, both 3/4 sides and the side.

## Checks run

- `verify_3mf.py`: passes, 2 watertight bodies.
- Bambu Studio 2 CLI slice (`scripts/slice_cli.py`, A1 presets):
  - `warning_message` is empty (no "floating regions");
  - 33 min, 2.4 g.
- `new_frames/gcode_islands.py` on the real G-code: 0 islands that start in mid-air.
- Not opened in the Bambu Studio GUI. Not printed. Not checked by slide-on: the old glasses are still in the head
  model.

## Print and glue

- Print as laid out. Snap the posts off with flush cutters, cutting at the post, not twisting the frame.
- PETG is tougher than PLA if you have black PETG. Use the same file, with the filament changed to Generic PETG.
- Glue:
  1. Dry-fit. The nose pads go on the old marks.
  2. Gel super glue along the whole back of the rim where it rests on the nose and cheeks.
  3. Gel super glue along the arms' inner faces on the hair.
  4. Activator only on hidden spots.
- Once glued all round, the face braces the frame the same way it braced the r3 frames.

## Made by

`new_frames/build4.py dad|mom --one`, then `new_frames/export4.py <out> --one --extra-posts extra_posts_v4.json`.
The extra posts file holds one post under mom's pair, at an island found only in the G-code.
