# Family #00025: glasses version 5, for the Bambu A1 (2026-12-02)

Owner: "The new glass for family of 3 broken replacement you gave is printing spaghetti."

## Why v4 turned into spaghetti

Measured on the v4 G-code that was sent (`new_frames/gcode_columns.py`):

1. **The pairs stood on pins.** 16 snap-off posts, printed cross-section 0.34-1.2 mm² (one loop of plastic, about
   0.5-0.8 mm wide), 3.2-6.0 mm tall: height 4-10 times the width. 10 of them fail the new check.
2. **Nothing was tied together.** Up to 22 separate islands per layer until 7 mm. The arms only started at 3-7 mm,
   on top of those pins. Travel was 700 mm/s at 10 000 mm/s², 0.4 mm lift, 95 layers.
3. **Small first layer.** 109 mm² for both pairs, in 14 dots of 4.6-11 mm². The feet stayed on the plate in the
   photo, so the plate grip was not the first thing to fail: the pins broke above the feet.
4. Once one pin went, the arm above it printed in the air and dragged the rest (the tangle in the photo).

The slicer's "floating regions" warning and `gcode_islands.py` only ask whether every layer has something under it.
They do not ask whether that something can stand. That is why both passed.

## What v5 changes (the glasses themselves are the v4 pair, unchanged)

- Same one-piece pair, same standing position: the front is a side wall, never on the textured sheet.
- **No pins.** One solid support wall under each arm and hinge block:
  - 1.0 mm wide at the top, 2.2 mm lower down, on a 0.44 mm foot plate about 7 mm wide;
  - 20-24 mm long, 6.2-8.7 mm tall, wall base 62-78 mm², foot 178-217 mm² each;
  - the wall top stops 0.16 mm under the arm (peels like slicer support), and 7-10 fused teeth per arm
    (0.9 mm, 0.64 mm² each, under 1 mm tall) hold the arm down.
- First layer without brim: **809 mm² per set** (v4: 109 mm²), in 8 pieces instead of 14.
- The front now faces the FRONT of the bed, so the seam ("back") is on the glue side. In v4 it was the other way.
- Slower and gentler: outer wall 30 mm/s, inner 50, travel 150 mm/s at 3000 mm/s², lift 0.6 mm, first layer
  20 mm/s, nozzle 220 °C (225 first layer), at least 12 s per layer.
- Brim 6 mm, joined to the part (no gap). Under each lens bottom the brim is what holds the frame down.

## Files

- `Family-00025-glasses-v5-Bambu-A1-print-2sets.3mf`: **print this.** Two of each pair (one spare each).
  2 h 8 min, 8.6 g.
- `Family-00025-glasses-v5-Bambu-A1-print-1set.3mf`: one of each. 1 h 10 min, 4.3 g.
- `Family-00025-glasses-v5-1set.3mf`, `-2sets.3mf`: the same plates without slicer settings.
- `v5_preview.jpg`: both pairs on the faces from the front, each pair as it prints, the plate from above.
- `_bambu_1set/`, `_bambu_2sets/`: G-code, `result.json`, the presets used.

Both print files: A1 0.4 nozzle, Textured PEI 65 °C, 0.12 mm, slicer supports OFF, 3 walls, 100 % zig-zag, Arachne,
black PLA. Do not let Bambu Studio auto-arrange or auto-orient the plate.

## Checks run

| | v4 (failed) | v5, 1 set | v5, 2 sets |
|---|---|---|---|
| Bambu Studio CLI `warning_message` | empty | empty | empty |
| `gcode_islands.py` (starts in mid-air) | 0 | 0 | 1 (0.89 mm², third layer of a lens bottom, lying on the brim) |
| `gcode_columns.py` thin columns (under 2 mm² for over 2 mm) | **10** | 0 | 0 |
| first layer without brim | 109 mm² | 809 mm² | 1618 mm² |
| time, plastic | 33 min, 2.4 g | 70 min, 4.3 g | 128 min, 8.6 g |

- Per object: 49 x 33 x 11.6 mm (dad), 52 x 33 x 11.5 mm (mom); plate contact 451 / 411 mm²; height over the
  shorter side of the footprint 0.35.
- Most slender piece left: a lens side of the frame itself, 3.4 mm² and 1.4 mm wide, free for 5.8 mm (ratio 4.1)
  before it joins the rest. v4 had the same; it is the frame, not a support.
- Strength, `rim_sections.py`: weakest rim section 2.89 mm² (dad), 2.72 mm² (mom); median 5.03 / 4.75 mm².
  Same as v4.
- `verify_3mf.py`: passes for both plates (0 open edges, 1 body per object).
- **Not done:** not opened in the Bambu Studio window, not printed. The 0.16 mm gap under the arms is the usual
  support gap, but it has not been tried on this printer.

## At the printer

1. Wash the textured plate with dish soap and hot water, dry it, do not touch the middle. A thin coat of glue stick
   where the parts go is fine and helps.
2. Open the 2-sets file, check it says A1 / Textured PEI / supports off / brim 6 mm, and send it. Do not re-arrange.
3. Watch the first layer: four long foot plates and four small lens dots per set, each with a brim, all flat. If a
   lens dot or its brim lifts, stop and restart.
4. Look again at about 15 minutes (2 mm): eight frame sides standing between the walls. If one pair has failed,
   skip that object on the printer and let the rest finish.
5. Let the plate cool before taking the parts off. Flex the plate; do not pull on the frames.
6. Supports: hold the frame by the arm, cut each tooth with flush cutters at the wall, then lift the wall away.
   Trim the brim under the lens bottoms with a blade. All the marks are under the arms and under the rims.
7. Glue as in the v4 notes: gel super glue along the back of the rims and along the inside of the arms.

## Made by

`new_frames/export5.py <out> --copies 1|2 --sites extra_sites_v5.json`, then `scripts/slice_cli.py` with the Bambu
Studio exe, A1 presets, and `--extra --arrange 0 --orient 0`. Preview: `new_frames/preview_v5.py`.
