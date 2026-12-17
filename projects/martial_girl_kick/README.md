# Kick girl (Pixar, cartwheel kick, white tee + trousers, yellow rope belt) 2026-12-17
Owner: "Make 3d model this 1 urgent order", "Add that nose piercing", "Any other filament closest match for render hair color?"
State: colours done (r1), pictures sent, WAITING for the owner's OK on the colours and the size. No print file yet.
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
## For the print file (after the OK)
- 5 colours, 1 stop: Yellow -> Black on one head. At 150 mm: yellow ends at 76.1 mm, black starts at 86.4 mm (upright); tilted -45: 59.3 and 79.4 mm. So one pause works upright AND tilted. Scale the heights with the size.
- Feet + floor hand: only 37 % of the sole area lies flat; plane cut about 2.3 mm for 80 %.
- Still to do: size, sole cut, fragile check (belt ends, fingers, ponytail tip), export, gate, check_ready.
