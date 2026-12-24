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

## PRINT VERSION, order 47 (2026-12-23), folder `print/`
Owner: "make clock print file", then "The clock no need running battery or clock module it's just a show piece", then "Try minimum parts to glue".
- **2 pieces, 1 glue joint**: the whole clock in one print, flat back on the plate, no supports; the hands are one red piece on a square pin (angles come right by themselves) + 2 posts hidden under them. Printed on the same plate.
- `models/print_ready/AeternumClock-200mm-A1-v1.3mf`: A1, 0.16 mm, 12 h 40, Cool White 102 g, Black 11 g, Red 219 g (waste and tower included), 119 colour changes, 6.9 MB. NOT sent yet: pictures first, file after his OK; not on the website list yet.
- Shapes = the approved render (`match/clock.py`). Changed on purpose: tagline and RACING bolder (0.7-0.8 mm strokes, tagline 4.2 instead of 3.3 mm high), blade ridge 2.2 instead of 3.5 mm, hands turn round the true middle (4 mm lower), closed flat back (render: recess, movement, hanger), hands plain red with a red cap. The clear front is optional: a black seat for a 150 x 2 mm disc is there. The wire stand is not printed.
- Build: `parts.py` (outlines, 15-piece version, 11.5 h, kept as fallback) -> `onepiece.py` -> `plate.py` -> `scripts/a1_volumes_project.py print/a1/4_dial.3mf OUT WORK one/p_clock_white.npz:1 one/p_clock_black.npz:2 one/p_clock_red.npz:3 one/p_hands.npz:3:2 seam_position=back wipe_tower_x=6 wipe_tower_y=205 part3.sparse_infill_density=7%`.
- Checks (`check_print.py`): nothing starts in the air, no step wider than 0.35 mm; colour from the front as designed, 0.0 mm2 wrong away from the edges (`scripts/qa/printed_view.py` draws the G-code); Bambu warning empty; verify_3mf passed; first layer 286 cm2. Not opened in Bambu by hand.
- Measured: red infill 10 % -> 7 % saves 37 g and 1 h 26. 0.20 mm = 12 h 18 against 14 h 06 at 0.16 (both 10 %). 0.20 mm only in the plain drum saves 40 min (not used, his rule is one layer height).
- Failed: Bambu's command line crashes on a hand-made project without project settings and plate -> the new tool copies them from a finished project. `min_gap` of manifold3d on the big ring: > 2 min, use point distances.

### v2 + stand (2026-12-23 ~02:00; owner: "make sure all settings are perfect and it won't print bad and what about stand?")
- `models/print_ready/AeternumClock-200mm-A1-v2.3mf`: 13 h 59, White 113 / Black 9 / Red 234 g. Against v1: infill 7 % only below 31 mm and 10 % above, 15 % inside the white, outer walls and top surface 120 mm/s (were 200), avoid crossing walls (no strings over the white dial), more purge into red and white, all seams at 6 o'clock on the stand.
  `a1_volumes_project.py ... seam_position=back wipe_tower_x=6 wipe_tower_y=205 low=31:sparse_infill_density:7% part1.sparse_infill_density=15% flush=0,200,300,700,0,600,700,250,0 reduce_crossing_wall=1 outer_wall_speed=120 top_surface_speed=120`
- `stand.py` -> `AeternumClock-Stand-A1-v1.3mf`: black, 2 h 13, 51 g; look of the approved wire stand (two ball tips, 14 deg), rods 8 x 9 mm; 2 mirrored halves lie flat, 3 cross bars meet in the middle with square pins (0.15 mm play a side), glued once.
- Simulated with the clock's outer shape: rests on the rails and uprights, balls 1.75 mm in front of it, 3 mm free under the clock.

### v3 (2026-12-23 ~02:20): `models/print_ready/AeternumClock-200mm-A1-v3.3mf`, 16 h 29, White 130 / Black 10 / Red 233 g
His photos: red waste bits brown after black, and the label of the red (40-100 mm/s). Against v2: `flush=0,200,400,900,0,1000,900,250,0 outer_wall_speed=100 top_surface_speed=100 filament3.filament_max_volumetric_speed=7.2`. The slicer now orders the colours so that red never follows black.

### v4 (2026-12-23 ~02:20): `models/print_ready/AeternumClock-200mm-A1-v4.3mf`, 17 h 01, White 130 / Black 10 / Red 245 g
Against v3: `flush=0,200,600,900,0,2500,900,250,0` (more purge before the see-through Dream Polymers red; the 2500 keeps the slicer from ever printing red straight after black: with 1000 it did so 14 times).

### U1 or split? (2026-12-23 ~02:30, owner: "How much time it might take in u1? And will time reduce if we split to 2-3 perfect fit part?"), sliced, not guessed
| | whole + hands | 3 parts (red body with rings and lip / white bezel / dial) |
|---|---|---|
| A1 | 17 h 01 | 10 h 39 + 1 h 39 + 3 h 43 (with hands) = 16 h 01 |
| U1 | 11 h 15 (118 head changes) | 9 h 10 + 1 h 31 + 1 h 23 = 12 h 04, hands not included |
Splitting saves 1 h on the A1 and nothing on the U1: the red body is most of the time, and a colour change costs about 3 min on the A1, seconds on the U1. `print/split3.py` = the test split (0.2 mm gaps, parts slide in from the front, checked). `a1_volumes_project.py ... slicer=orca centre=135` with a U1 READY file as template slices the same bodies for the U1 (all bodies in one group when `low=` is used: the prime tower needs one layer plan).

### Do the hands fit? (2026-12-23 02:55, `print/hands_fit.py`, on the A1's own lines of v4)
Pin 3.61 mm, pocket 3.88-3.90 mm = about 0.14 mm a side; pin 1.7 mm high, pocket 2.0 mm deep; free way in from the front; both posts 100 % hidden and at the same height as the hub. The square pin takes the hands in 4 positions (I had told him "only one way": wrong). Right one: long hand to the 2 o'clock mark, both posts covered. Next time: a keyed pin.

### v5 THIN (2026-12-23 ~03:00, owner: "dont need this much space no clock module goes it just a show piece"): the files to print
- `AeternumClock-200mm-A1-v5-thin.3mf`: red body 12 mm instead of 34.4 (whole clock 26.8 instead of 49.2 mm), 14 h 05, White 130 / Black 10 / Red 169 g. `onepiece.py RED_H`; no `low=` range any more. Front, hands and colours unchanged; all checks PASS again.
- `AeternumClock-Stand-A1-v2-thin.3mf`: hooks 21.7 mm further back to match, 2 h 09, Black 49 g; the clock sits 3 mm over the table, balls 1 mm in front, tips past 34 deg back / 24 deg forward (simulated). The first stand (v1) is too deep for the thin clock.
- My miss: when he said "show piece" I kept the depth that was only there for a movement.

### v6 ONE PIECE (2026-12-23 ~03:10, owner: "Can't the hand directly print on clock why seperate?"): the clock file to print
`AeternumClock-200mm-A1-v6-onepiece.3mf`: hands solid down to the dial (`onepiece.py HANDS_ON`), 3.0-4.6 mm high against 1.6 mm for the logo, no supports, nothing to glue; thin body as v5; Grid infill (his choice; Cross Hatch was 27 min slower). 13 h 37, White 129 / Black 10 / Red 170 g. All checks PASS. Stand: `AeternumClock-Stand-A1-v2-thin.3mf`.

### Folding stand (2026-12-23 ~03:35, owner: "Can we make stand foldable with heinge but strong so it will be easy to ship folding"), `print/fold.py`
`models/print_ready/AeternumClock-FoldingStand-A1-v1.3mf`: black, 2 h 39, 81 g, 3 pieces (2 flat panels 9 mm thick + 5 mm pin, 110 mm long), no supports, NOT sent yet (picture first).
Book hinge: 5 knuckles over the full 112 mm height; the bevelled tails meet at 29 deg a side, so it stops by itself and the clock's weight holds it open. Folded 18 x 136 x 112 mm, open 132 x 122 x 112 mm. Pin drops in from the top, closed at the bottom, one drop of glue on the TOP knuckle only.
Simulated: folds free from 0 to 29 deg, blocked at 29.5; clock 4.5 mm over the table, 2 mm play to the balls; tips past 18 deg sideways/back, 21 deg forward.
Mistake caught in the print picture: panel B was laid on the plate with the same hand as A (a mirror error the 3D render cannot show). `fold.py` now proves that every printed part turns into its place by a pure rotation.

### Folding stand v2 with the approved look (2026-12-23 ~03:55, owner: "Na keep the stand same as render just make it open and close with heinge"), `print/fold2.py`: THE STAND TO PRINT
`models/print_ready/AeternumClock-FoldingStand-A1-v2.3mf`: black, 1 h 58, 53 g; two rod frames with ball tips 7 cm apart (as the render), one hinge post 62 mm tall at the back, 5 mm pin from the top, one drop of glue on the top ring. Closed 18 x 136 x 117 mm, open 80 x 132 x 117 mm.
Simulated: folds free 0-15.3 deg a side and stops there; clock 4.8 mm over the table, 1.75 mm play to the balls; tips past 14 deg sideways, 24 forward, 38 back (the fixed stand: about 20 sideways). Both frames proven opposite hands. Not test printed.
Not used: `fold.py` (solid panels, balls 12 cm apart: owner refused the look), `hinge.py` (hinge across the top: closes only to 55 mm).
Seating simulation trap: after pushing the clock against the uprights it "stood" 13 mm too high because the allowed overlap was used up; ease off 0.1 mm and lower again. (The numbers of `fold.py` above have this error.)

### Folding stand v3 STRONG (2026-12-23 ~03:50, owner: "It should be strong and heige should not break"): THE STAND TO PRINT
`models/print_ready/AeternumClock-FoldingStand-A1-v3-strong.3mf`: black, 2 h 38, 81 g. Same look and folding as v2; hinge post 80 mm tall (was 62) with 5 rings (was 3), braces from the post into the bottom and the back rod, 8 walls = the 8 mm rods are solid.
Calculated for a 2 kg pull outward on one ball (not tested): hinge rings 1.0 MPa, bevelled ends 1.3, pin 2.8, rod beside the post 19 MPa; PLA about 50 along / 15-25 across the layers. So the hinge has roughly 15 times reserve and a rod would give first, at about 5 kg on a ball.

### Folding stand v4 (2026-12-24 ~02:00, v3 failed 3 times on the A1: the back frame tore off): THE STAND TO PRINT
`models/print_ready/AeternumClock-FoldingStand-A1-v4.3mf`: black, 2 h 53, 83.5 g + brim. Same stand, hinge and pin (`print/fold4.py` = fold2.py with a 0.25 mm instead of 1.2 mm chamfer on the plate side), parts turned to the middle of the plate (`print/plate4.py`), settings in `print/slice4.sh`. Folds free, pin free, stops open: simulated again. v3 in `old/`.
v4 PRINTED (2026-12-24, his photo): complete, brim rests on the edges. He stood it with the hinge ON TOP and asked "How this stand holds clock?": the file was sent without a picture of how to stand it. Sent `print/pics/Clock-stand-how-to.jpg` (hinge upright at the back, balls in front). Lesson: a folding or assembled part always goes out with a how-to picture. Clock on the printed stand: not seen yet.
