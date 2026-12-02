# Garland couple (maroon groom): U1 swap plan

**Print file:** `FINAL_garland_maroon_150mm_U1_painted.3mf`
- Format: Bambu/Orca `paint_color`, 4 filament slots.
- Size: 93.09 × 51.15 × 150 mm.
- Watertight, one body; `verify_3mf` passed.
- Not yet sliced or opened in a slicer.

**True-colour reference:** `FINAL_garland_maroon_150mm_6colour_painted.3mf`.

## Printer and filaments
- Printer: Snapmaker U1 (4 toolheads), one plate, one piece, no glue.
- Filaments (Numakers PLA+):
  - Pure White #F1ECE1
  - Nuclear Red #BB1E10
  - Imperial Red (maroon) #6E0B05
  - Bahama Yellow (gold) #FFCC33
  - Apricot (skin) #DEA485
  - Black #0E0E10

## Toolheads by height

| Height | T1 (G-code T0) | T2 (T1) | T3 (T2) | T4 (T3) |
|---|---|---|---|---|
| 0 to 41.8 mm | Pure White | Nuclear Red | Imperial Red | **Bahama Yellow (gold)** |
| **Swap 1 at 41.8 mm:** T4 gold → Apricot (skin) | | | | |
| 41.8 to 77.8 mm | Pure White | **Nuclear Red** | Imperial Red | Apricot |
| **Swap 2 at 77.8 mm:** T2 Nuclear Red → Black | | | | |
| 77.8 mm to the top | Pure White | Black | Imperial Red | Apricot |

- 41.8 mm is the lowest skin point (the bride's fingertips). Every gold face above it is set to white in the file.
- 77.8 mm is the lowest black point (hair, beard). Every red face above it is set to white in the file.
- The slicer will show slot 2 as red and slot 4 as gold for the whole height. The real colours change only at the two pauses.

## Inserting the pauses (after slicing)
Use `scripts/insert_m600.py`. The slicer's own "Pause" leaves the load and unload controls disabled, so it can't be used for a swap.

The `--tool` index is assumed to be 0-based, the same as the slicer's T0–T3 G-code. Check it against the G-code before printing.

`--z` must be the top of the **last layer that still needs the old filament**: the layer just below 41.8 and 77.8 mm. With 0.2 mm layers that's 41.6 and 77.6 mm. Use your actual layer height.

```
python scripts/insert_m600.py sliced.gcode -o step1.gcode --z 41.6 --tool 3 --note "T4 gold -> Apricot"
python scripts/insert_m600.py step1.gcode -o final.gcode --z 77.6 --tool 1 --note "T2 Nuclear Red -> Black"
```

- Leave `--purge` at 0. Purge by hand at the M600 prompt, especially for red → black.
- Keep the prime tower on.
- On the U1, check each toolhead's `z_offset` after any firmware update.

## Hand-paint after printing
These areas print **Pure White** under the paint.

- **Gold, about 53 cm²:** all gold above 41.8 mm.
  - Sherwani and saree borders above the knees.
  - The garland's gold flowers.
  - Bangles, necklace, tikka, headband, earrings and the turban brooch.

  Gold below 41.8 mm (hems, shoe trims, lowest garland flowers) prints in real gold, about 48 cm².
- **Red, about 3 cm²:** the bride's lips and bindi, the groom's tilak and lips, and the few red garland flowers above 77.8 mm.
  - Paint these red. Never maroon on the faces.
- **Order:** clean with IPA, paint the gold, paint the red, then matte or satin varnish.

The paint map is in `FINAL_garland_maroon_print_and_paint.png`: the top row is what prints, the bottom row is what to paint.

## Area per slot (from `FINAL_print_plan.json`)
- T1 White 32.6 %
- T2 Red/Black 26.1 %
- T3 Imperial Red 20.6 %
- T4 Gold/Skin 20.7 %
