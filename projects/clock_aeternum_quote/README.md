# Aeternum racing clock: ROUGH quote model (2026-12-16)
Owner: "Customer want this clock just make a rought model in forma/sculta ... just to estimate filament and hour print so i can quote", then "Customer need clock 20cm". NOT a print model.
Made with the Forma MCP at 250 mm, scaled to 200 mm in build.py, sliced with Snapmaker Orca and the owner's settings (depth about 39 mm).
| Part | 0.16 mm | 0.20 mm | g (0.16) |
|---|---|---|---|
| Housing, red | 5 h 27 | 5 h 13 | 146.9 |
| Bezel, white + red | 2 h 28 | 2 h 12 | 55.9 |
| Dial with logo, white / black / red | 1 h 45 | 1 h 42 | 63.9 |
| Inner ring + hands, red | 0 h 31 | 0 h 29 | 16.8 |
| Total | 10 h 11 | 9 h 36 | 283.5 (red 172, white 110, black 1.3) |
Suggested quote basis: 12 h and 350 g (margin is a guess). Not included: quartz movement, clear front (about 155 mm disc), design time, postage.
Trap: the template's purge tower sits inside a round 200 mm part; tower.py moves it to x 14, y 222.

## Display model matched to the customer's picture (2026-12-17, owner: "Now match with this 1:1"), folder `match/`
Owner also asked "Send that clock model render" (the rough quote model was sent first).
- Method: `fit.py` finds the picture's camera from the hour marks (lens 2500 px, turned about 24 deg) and flattens the dial; `zoom.py` = flattened picture with a grid for tracing;
  parallax gives the heights (`on()` in `clock.py` moves a traced point to its true place at height h). `clock.py` builds and renders: `blender -b -P clock.py -- match|front|angle OUT.png SAMPLES SCALE`.
  `bash cmp.sh NAME SPP` = render + stack + overlay. Font: Montserrat Italic (OFL, downloaded, not committed: weights 440 / 500 / 700 cut from the variable font).
- Result at 1500 px width: picture edge to our edge median 2.0 px, 82 % within 5 px, 94 % within 10 px. The picture itself is not exact (12 o'clock mark is 11 px off a true circle).
- Failed: white ring by boolean + bevel = torn edges (two tries). Worked: one height field over angle x radius, each edge rounded by its distance to the outline.
- Failed: a light mirrored in the glass for the pale sheen = grey haze on all blacks. Worked: a thin film with its own brightness, straight edge at the place of the picture.
- Unit = hour-mark radius, x 67 = mm at 200 mm; case about 38 mm deep plus 11 mm front (from the picture, so an estimate). Guessed: the bottom of the clock and most of the top red panel are cut off in the picture, mirrored from what is visible.
- NOT a print model: open / overlapping parts, no room for the quartz movement. Before printing: tagline strokes about 0.35 mm (< 0.4 mm nozzle) need a thicker font or a decal; hand centre sits 3 mm above the true middle as in the picture, a real clock needs it in the middle; hands / spikes need real thickness; re-slice (the quote was made on the rough model).

## White background, all sides (2026-12-17, owner: "White background the one you sent looks like taking there photo and expanding background with ai i want all 4 side 3d render of clock")
- `match/sides.py` (clock alone, turns in front of fixed camera and lights) + `match/sheet4.py` -> `match/white/`. Lesson: never render a customer's product on the background of their own photo; it looks like an edited photo. Plain white, 4 sides.
- The back is OUR proposal (not in the picture): recessed red back, standard 56 x 56 x 16 mm battery movement, hanger loop. Failed: cutting the recess by boolean = wrinkles on the rim; worked: the housing turned again as one profile.
