---
name: check-in-bambu-before-sending
description: "Before giving the owner any print file he will slice on his Bambu A1, slice it with Bambu Studio's own CLI and clear every warning_message (e.g. 'has floating regions'); Orca slicing alone missed it"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b1598c72-b507-4be4-be8a-88c75ece836f
  modified: 2026-12-02T15:30:48.552Z
---

Owner, 2026-12-02: "please open bambu slicer check with it before giving to me". He slices on a Bambu Lab A1 in Bambu
Studio. A file that sliced cleanly in OrcaSlicer still showed "It seems object X has floating regions" in Bambu Studio.

**Why:** the owner should never be the first to see a slicer warning. Orca and my own layer check (at 0.08 mm, with
dilation) missed islands of 0.1-0.2 mm² that Bambu flags.

**How to apply:**
- Slice with Bambu Studio itself:
  `scripts/slice_cli.py <file> -o <out> --slicer-exe "C:/Program Files/Bambu Studio/bambu-studio.exe" --machine "Bambu Lab A1 0.4 nozzle" --process "0.12mm High Quality @BBL A1" --filament "Generic PLA @BBL A1" --filaments 1`
- Then read `<out>/result.json` → `sliced_plates[0].warning_message`. It must be empty before sending.
- For floating regions: `projects/family_portrait_compare/new_frames/floating.py` at Bambu's layers (0.2 mm, then
  0.12 mm, 0.04 mm grid). Fix:
  - an island with nothing below gets a snap-off post;
  - an island over the model (a tiny downward bump) gets shaved.
  - This is how `export3.py add_posts` works.

- When the owner asks for a "print from Bambu with all settings", send the Bambu project 3MF that the CLI exported,
  with the settings embedded through `slice_cli.py --set kind.key=value --label NAME`.
  - Set `curr_bed_type` to "Textured PEI Plate"; the CLI default is Cool Plate, which heats the bed to 35 °C.
  - Check the G-code header: `use_relative_e_distances = 1` and a sane `total filament weight`.
  - Run `new_frames/gcode_islands.py` on the G-code. Bambu's mesh check misses post tips that are too thin to print.

Related: [[glasses-must-be-fused]], [[auto-check-before-sending]].

**Not enough on its own (2026-12-02):** the v4 glasses had an empty `warning_message` and 0 G-code islands, and still
printed as spaghetti on the A1: they stood on thin pins that got knocked over. Also run
`projects/family_portrait_compare/new_frames/gcode_columns.py plate_1.gcode` (must report 0 thin columns) and support
small parts with solid walls on a wide foot, not pins. See `docs/FRAGILE_PARTS.md`.
