# Kick girl (Pixar, cartwheel kick, white tee + trousers, yellow rope belt) 2026-12-17
Owner: "Make 3d model this 1 urgent order", "Add that nose piercing", "Any other filament closest match for render hair color?"
State: READY file at 180 mm sent 2026-12-17 (`models/print_ready/PRINT_NOTES.txt`: 25 h, 340 g, 1 pause). Open: base (text not given).
- Model: `models/kick_girl_textured.glb` (Tripo H3.5, 2 M faces, 70 credits, task in models/tasks.json; 1 free retry unused). Watertight, 1 body. 158.8 x 76.5 x 150 mm at 150 mm height, about 362 cm3 solid.
- Palette: skin Matte Beige #C1A084 (owner 2026-12-17: "the skin color is beige matte"; first pictures were Apricot), hair Dark Brown #4C2C21, white Pure White, black Black, yellow Yellow.
- Hair colour measured on the art (95k pixels, dE2000 median / lit parts): Dark Brown 9.6 / 5.4 (closest), Black 10.3 / 16.4, Maroon 19.8 / 17.1, Rust Copper 24.5 / 18.2, Tan 30.7 / 24.1.
## Run (from color_r1)
`a0_thumb.py` (once) -> partmap (scripts/auto/partmap.py) -> `bash tools/run_r1.sh` -> `bash tools/hero.sh r1 '#4C2C21' girl`. Face work happens in a head frame (`tools/hf.py to|back`), because the head is tilted about 25 degrees.
## What worked / failed
- Tripo gave the raised hand a 6th digit (second thumb at the back, not visible from the front). Removed with a harmonic membrane + distance-weighted smoothing, black wristband as the stop line. Failed first: blending by mesh rings (ragged), clamping by height (left a ledge). ALWAYS look at each hand from 8 sides after intake.
- Nose stud: the art has it, the model not. Added as a white dome, radius 0.75 mm, height 0.75 mm, on the nostril wing (in the crease it looked ragged). Under about 1.5 mm it would not print.
- partmap gave the hair as black (prompt key "brown", palette name "hair"): use the same names in both files.
- Leak sheets found 5 things the front picture hid: bare tooth tops under the lip (9 mm2), white specks on the lip underside (4.5 mm2), a bare hair fold beside each ear (7.3 and 0.5 mm2), a white speck in the ponytail (1 mm2), brow tails bare from the side (9 mm2). Fixed in `c_fix.py` and `b_tail.py`.
- Moles of the art were left out (owner rule: flat paint on request only).
## Print file, 180 mm (owner: "Looks for any leaks any uncolored edges size 180mm")
- Leak round 2 (`color_r1/tools/d_fix.py h4 -> h5`): hair fold beside each ear traced on the clay, temples / ears / teeth edges smoothed. Failed first: everything behind the traced line to skin (bare patches; limited to .45 mm), lash tips by distance (black spill 27 mm2; now by height).
- `ready/s0_scale.py` (x1.2) -> `fig.py soles --cut 2.0` -> `d2_jitter.py` + `weld_safe.py` -> `bash ready/r1_ready.sh ready/w1.npz` -> `readback.py`, `solid_check.py`, `leak_sheet.py`.
- Orca refused the first slice: the tree supports of a 190 mm figure grow into the template's wipe tower. `set_tower.py` moves it (222, 40).
- The planned pause was missing from the export: `scripts/kit.py` wrote it only for groups. Fixed for every export; `r1_ready.sh` stops when plan and file differ.
- Solid HEIGHT band for the neck = also the whole big head solid: 481 g, 27 h 35. `solid_boxes.py` (modifier boxes, only the limb) = 340 g, 25 h 01.
- My first neck measurement (244 mm2) was the CHIN: the search drifted 14 mm. `neck3.py` proves each cut really takes the head off: ~970 mm2.
- After boxes are added, readers that take all vertices of the .model file are wrong (fragile gate said PASS on 0.0 cm3): run the gate on the file before the boxes + the final G-code.
