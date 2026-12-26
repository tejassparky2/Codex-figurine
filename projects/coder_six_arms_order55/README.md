# Order 55: coder with six arms, solo, 150 mm (2026-12-23)
Order: ships by 30 Dec, needs it by 28 Dec; no base text in the order. Customer picture: `input/approved_render.jpg` (seated, laptop, console, code tablet, green app tile, crisps bag; round base "Code Play Learn Snack" with 4 books and a mug).
**State 13:45: front + back pictures made in ChatGPT, WAIT FOR THE OWNER'S OK + 70 Tripo credits (balance 2040; Studio > HD Model > second tab "multi-view": Front + Back, same price). Nothing generated.**
- `art/front_v2.png` (face closer to the customer than v1), `art/back_v2.png` (hands corrected: thumbs are in front), both upscaled `_4k.png`; outline of front and mirrored back overlap 0.87 (small shifts of the held things and shins).
- Simplified for print: white T-shirt without print (10 mm wide on the model), no stubble, solid hair, thicker neck, plain blocks in the hands, no yellow lines.
- Plan: logos + code lines + laptop sign as thin flat coloured plates (A1), glued on the FRONT of the plain blocks; books, mug and base as own pieces (A1). Book titles would be ~2 mm high = not readable at this size: ask / bigger letters.
- Watch in Tripo: 6 arms from shoulder to hand, 5 fingers per hand (front + back picture both show finger tips), neck, forearms ~6 mm, flat seat. Fill `model_check.json` first.
- Colours: skin, black, light blue, navy, white, dark grey, red, green, bright blue = 9 on one body: pause plan decides which held things are printed apart.

## 13:55 owner: "No he wants all logo and text just simplified", then "Keep shirt plain"
- **Look to follow: `art/full_v2.png`** (ChatGPT, all logos + texts in thick flat shapes, base, 4 books, mug; T-shirt plain). Waits for his yes + 70 credits.
- Tripo still gets the plain `front_v2_4k.png` + `back_v2_4k.png`; the four things, books, mug and base are our own flat pieces with the logos in them (glued: tell him).
- `stroke_check.py full_v1.png 15 1180` at 150 mm: logos and base text 0.6-2.0 mm lines = fine; book titles 0.47-0.52 mm, 3.5 mm high = the limit: use a bolder type, print the spines flat, face up.
- Replaces "white T-shirt ... no logos" above: only the shirt stays plain.

## 14:35 owner: "Remove black band from all hands"
All six wristbands removed. NEWEST: look `art/full_v3.png`; Tripo input `art/front_v3_4k.png` + `art/back_v3_4k.png` (v2 = with bands, old). No wristbands = black is gone from the arms: at arm height the man has skin, light blue, white (+ black hair). Still waits for his yes + 70 credits.

## 15:35 customer (through the owner): "Face shape is odd can you check once", "Match this photo for beard not below the lip"
- Head traced again from the customer photo (`art/head_v4.png`, own chat, "trace, change only the surface"), then put on our body by `head_swap.py` (no redraw of the body). Widths of the face at 4 heights: photo 935 / 949 / 949 / 878, new 932 / 949 / 949 / 876, old v3 922 / 949 / 949 / 848 with a flat square chin (my prompt said "square chin": wrong).
- Beard = one solid black band along the jaw and under the chin where the photo has stubble; no patch below the lip.
- NEWEST: look `art/full_v4.png`; Tripo input `art/front_v4_4k.png` + `art/back_v3_4k.png`.
- Skin: the owner asked the customer to choose between our two skin spools; answer open.
- LESSON: a face edit inside the whole picture drifts; send the head ALONE, large, "trace it", then paste it on the body.

## 16:05 MODEL MADE (customer approved the v4 picture)
Tripo multi-view front + back, 70 cr (2040 -> 1970), task in `models/tasks.json`; one FREE RETRY is still open on it. `models/order55_v1_tripo.glb` sha1 cee929b0: 1,999,324 faces, 125.3 x 75.0 x 150 mm, open 0, non-manifold 1 edge (repair), 1 body.
Checked from 8 sides + every hand (`model_check.json`, `intake/look8.jpg`, `hands1/2.jpg`, `below.jpg`, `lap.jpg`): six complete arms, thumb + 4 fingers on every hand, ears, back of hair and shirt clean. Two pictures (front + back) = the first model with a finished back: keep this way.
Numbers: neck 17.8 x 17.0 mm at z 88; forearms 7.6-9.8 mm; held blocks 4.8-7.5 mm thick (console y 9-15, tile 11-17, tablet 4-9, bag 3-10); laptop lid 3.3 mm; eyes 17.4 mm apart, openings 7.3 x 2.4 mm; soles 22 % on the floor = flat cut needed.
Odd but only from straight below: the raised hands are smooth underneath (finger tips in front, knuckles behind). Jeans have a fine leather grain (about 0.1 mm).
NEXT: skin spool (customer chooses), colour step, cut the four blocks out and make our own pieces with the logos, books, mug, base.

## Coloured, round 1 (2026-12-23 ~16:35, pictures sent, waits for his OK)
Newest: man `color_r1/work/c3.npz` (labels skin, black, white, shirt, jeans, grey, red, green, blue), `pieces/man.npz` = the same without the four blocks + sign on the lid, and `pieces/{console,tile,tablet,bag,books,mug,base}.npz`.
Chain (about 3 min): `color_r1/chain3.sh` (tex_cut a1 -> tools/hair_pads.py brows, moustache, beard -> tools/small_pieces.py -> spot_fix s1..s5 -> eye_cut -> edge_finish = c2) -> tools/flatten_loose.py = c3.
Looked at: auto_review 72 spots, zoom_sweep 20 sheets, off_fold 36 places (ankle at the shoe collar and the drawn hair edges stay). Found by looking and repaired: hair undersides, hair behind both ears, shirt edge, tee hem, jeans cuff, both brow tails.
Pieces: `pieces/frames.py` (plane, tilt, size of every block) -> `trace.py` (logos straightened out of the approved picture, proportions within 2 %) -> `build.py` (one closed body per colour, logo 0.8 mm deep) -> `body.py` (slots in the hands) -> `objects.py --fit` (base, books, mug; overlap with the man 0) -> `pics.py`.
Sizes: console 27.9 x 14.3 x 4.4, tile 19.4 x 16.8 x 4.8, screen 27.0 x 24.4 x 4.3, bag 22.1 x 24.7 x 5.9, books 34 x 14 x 25, mug 18.4 x 19.5, base 140 x 84 x 14 mm (rounded rectangle, not round: books + mug on a round base need about 170 mm).
Laptop shown BLACK (no dark grey spool; black is loaded for the hair, saves a colour on the man). Book titles: letters 3.3 mm, BIM & Construction squeezed to 57 %.
NOT DONE: skin spool (customer), slide-in path of the 4 pieces (tablet: hand above it), pause plan, flat cut of the seat (22 %), fragile check, no print file, nothing sliced.

## Round 2 (2026-12-23 ~16:55): round base + leak check from every side (pictures sent, waits for his OK)
Base: round, 142 mm across, 14 mm high, centre (0,-12), text 90 mm bent round the front; books 2.5 mm and mug 3.2 mm inside the rim; overlap with the man 0.
Leak check: 25 zoom sheets from 22 directions, then the model turned upside down (`scripts/qa/look_under.py`) so the undersides are lit, 3 more sheets; every sheet looked at. Found and repaired: skin patch in the hair behind each ear, a back tooth in skin colour, skin on one heel, a jeans notch in the tee hem, both ankle edges at the shoe collar, right brow end. Hair, beard and brow edges smoothed.
Chain: `color_r1/chain4.sh` (first two steps, picks in s6) then `chain5.sh` (picks in s7) -> c5.npz -> pieces/man.npz. Left: 2 hidden places (shirt hem under the laptop, under a foot).

## Round 3 (2026-12-23 ~17:35): irises 10 % smaller (pictures sent, waits for his OK)
Owner: "Reduce the size of iris slightly in both eyes". Iris 3.99 -> 3.58 mm in both eyes (0.54 -> 0.48 of the eye width; approved picture 0.46). `color_r1/chain6.sh`: c5 -> eye_cut (eyes.json, old design = eyes_r2.json) -> `scripts/auto/iris_rim.py` (Tripo's iris is a disc 0.26 mm proud; its rim moved with the paint, no ring left in the white) -> small_pieces -> c7 -> pieces/man.npz.
The white light dots were lost in round 2 (small_pieces took them as crumbs, 0.46 mm2): back, now 0.55 mm2 (over the 0.5 mm2 gate limit). Outside the eyes every colour area is the same as in r2; open edges 0.

## Round 4 (2026-12-23 ~17:45): even teeth (pictures sent, waits for his OK)
Owner: "Fix theeth please". Tripo's mouth had pointed eye teeth, an uneven lower edge, gaps to the lower lip and open corners. `color_r1/chain7.sh`: c7 -> `scripts/auto/teeth_fill.py` (old crowns cut back, one dental arch y = -12.65 + 0.062 dx^2 around x 0.8 from lip to lip, corner to corner, soft grooves at 0, 2.1, 3.8, 5.2 mm; lower lip edge evened by up to 0.3 mm) -> c9 -> pieces/man.npz.
Checks: open edges 0, no colour piece under 0.5 mm2, `scripts/qa/colour_diff.py` r3 against r4 = nothing changed outside the mouth. `pieces/body.py` repaired: slot walls in the hands took a colour of the man by chance (540 mm2 jeans blue in the first try); now always skin.
Look at the slice: the upper lip hangs about 1.3 mm over the teeth.

## Round 5 (2026-12-23 ~17:55): teeth traced from the approved picture (pictures sent, waits for his OK)
Owner: "Try to make theeth as same as art". `color_r1/teeth_art.json` = lip lines, 10 upper teeth, lower-row lines traced from the approved picture (10x crop); `chain7.sh` lays them on the model's lip lines with `teeth_fill.py --art .. --corner black`: every upper tooth a cushion with round edges, lower row 0.42 mm behind, mouth corners 1.3 mm deeper and black as in the picture (about 1.7 mm2 each). Middle teeth 2.0 mm wide, then 1.4, 1.1; the two outer ones each side 0.5-0.75 mm will melt together in print. r4 (plain even row) = same line without --art, kept as `work/man_r4.npz`.
Checks: open edges 0, no colour piece under 0.5 mm2, nothing changed outside the mouth. Lips stay skin colour (pink would be a sixth colour).

## PRINT FILES (2026-12-23 ~22:25): five files in `models/print_ready/`, on the website list, sent (owner "Ok" to "Can I make the print files?")
Skin spool still open (Apricot in the pictures; Matte Beige = the other photo): only the spool changes, not the file.
| File | Printer | Time | Spools | Stops |
|---|---|---|---|---|
| Coder-Man-150mm-U1-upright-READY-v1 | U1 upright (tilt -45 has 5 colours at one height) | 14 h 23 | Pure White, Royal Blue, Apricot, Light Blue | layer 125 (+2 h 53) Pure White -> Black; layer 237 (+5 h 23) Royal Blue -> Pure White |
| Coder-Books-U1-v1 | U1 | 1 h 16 | Royal Blue, Black, Pure White, Pink | the last 3 layers but two: 87 Royal Blue -> Red, 88 Black -> Dark Green, 89 Pure White -> Yellow |
| Coder-Base-Mug-A1-v1 (base, text strip, mug) | A1 | 5 h 10 | Black, White | none |
| Coder-Chips-Tile-A1-v1 | A1 | 1 h 39 | Red, Yellow, White, Dark Green | none |
| Coder-Console-Screen-A1-v1 | A1 | 2 h 20 | Black, White, Red, Bright Blue | layer 22 (+2 h 11) Red -> Dark Green and Bright Blue -> Yellow (black is in the hotend, both slots are free) |
Chain: `ready/build_print.py` (hand pieces for 0.2 layers) -> `ready/man.sh` (slots, laptop sign 78 % and 3.3 mm higher, shoes cut flat 2 mm) -> `ready/base_print.py` (pockets 1 mm for the shoes, hidden seat pad 0.9 mm, 0.8 mm places for books and mug) -> `ready/put_pieces.py` (fit) -> `ready/ready.sh` (man) -> `ready/plates.py` + `ready/slice_plates.sh a b c d` -> `ready/pics_ready.py a|b`.
Checked: man verify, check_ready, plate map, line check, settings listed, colours read back 0.00 mm2 wrong, 0 patches start in the air on all five files, no support on eyes, nose, mouth or in the hand slots. Strength gate: 16 of 17 thin features pass; the laptop lid is flagged, measured: 38.7 x 2.9 mm = 110 mm2 at its foot, held by both hands as well = strong; its "trapped" supports are two finger tips, open to the outside. Pieces: overlap in place 0, each has a free way out. Man in the base: overlap 0, drops in from above, glue area shoes 213 mm2 + seat 133 mm2.
Glue order: hand pieces (console, tile up and out of the hand; screen from his right side; bag from his left side), then the man on the base, then books, mug, text strip (1.2 mm, bends round the front into its own place).
Changed against the pictures he saw: green and yellow bar of the screen stand 0.6 mm proud; mug handle has a 45 degree root; the lowest 2 mm of the T-shirt behind the laptop are shirt blue (four spools are enough); the text sits on a strip with a hair line round it.

## MINIMUM SPLIT (2026-12-23 ~22:45, owner "See for minimum split"): 9 pieces -> 5, 8 glue joints -> 4, five prints -> three. THESE are the files to print; the v1 files are in `models/print_ready/old/`
| File | Printer | Time | Start | Stops |
|---|---|---|---|---|
| Coder-Man-150mm-U1-upright-READY-v2 (with the ChatGPT tile) | U1 | 15 h 19 | Pure White, Royal Blue, skin, Light Blue | layer 125 (+2 h 50) Pure White -> Black; 237 (+5 h 18) Royal Blue -> Pure White; 554 (+10 h 52) Light Blue -> Dark Green |
| Coder-Base-Books-Mug-U1-v2 (base, books, mug, text: one solid) | U1 | 4 h 20 | Black, Pure White, Royal Blue, Yellow | layer 121 (+3 h 00) Yellow -> Dark Green; 160 (+3 h 32) Dark Green -> Pink; 200 (+4 h 03) Pink -> Red |
| Coder-Console-Screen-Bag-A1-v2 (three loose pieces, one plate) | A1 | 2 h 47 | Black, White, Red, Bright Blue | layer 22 (+2 h 17) Black -> Dark Green and Bright Blue -> Yellow (red is in the hotend) |
Why three hand pieces stay loose: at the height of the hands the man already needs skin, white and shirt blue (or black); console adds blue + red, screen adds four bar colours + black, bag adds red + yellow = 5 to 7 colours at one height, the U1 has 4. The tile adds only green, and the shirt ends 8 mm below it.
Why not man + base in one print: 5 colours beside the books, 5 stops, supports standing on the base top, 20 h in one go.
Chain: `KEEP=--keep-tile bash ready/man.sh` -> `ready/ready.sh`; `ready/one_base.py` + `slice_plates.sh e`; `ready/build_print.py` + `ready/plates.py` + `slice_plates.sh g`; pictures `ready/pics_ready.py a|b`.
Checked: man verify, check_ready, plate map, line check, colours read back 0.00 mm2 wrong, 0 patches start in the air (all three), strength gate 16 of 17 (laptop lid flagged, measured strong), supports touch the tile 5.6 mm2 underneath, base one solid, man drops in with overlap 0, three hand pieces overlap 0 with a free way in. Standing letters drawn from the G-code (`scripts/qa/wall_print.py`): book titles, mug, base text and the tile logo readable, nearly as clean as lying.

## FLAT SOLES (2026-12-23 ~23:35, owner "always make shoes like flat to glue"): man v3 + base v3 are THE files; v2 in `old/`
Shoes on the floor 222 -> 526 mm2 (`pipeline/solecut.flat_soles` in `ready/m2_colours.py`), pockets of the base follow. Man 15 h 04: layer 125 (+2 h 45) Pure White -> Black, 237 (+5 h 10) Royal Blue -> Pure White, 554 (+10 h 40) Light Blue -> Dark Green. Base 4 h 20, stops as v2. Man v3 and base v3 belong together (v2 base pockets are too small). Whole chain: `ready/v3.sh` (after `man.sh` made m1.npz). Checks as v2, all PASS; colours 0.00 mm2 wrong; soles: flat.

## Hand pieces v3 (2026-12-24 ~02:00): `Coder-Console-Screen-Bag-A1-v3`, 3 mm brim, slow first layer, fan off for 3 layers; stop at layer 22 (+2 h 19), 2 h 49 in all. v2 in `old/`.

## v4 (2026-12-24 ~00:35): the seat is flat too. Man v4 + base v4 are THE files; v3 in `old/`
Owner: "make sure all gluing botton are flat to perfectly glue". Flat on the floor now shoes 276 + 286 mm2, seat 345 mm2 (was hanging 1.1 mm over the base on a small pad); every one stands in its own place, 1 mm deep, 0.3 mm room. Man 15 h 15: layer 125 (+2 h 46), 237 (+5 h 14), 554 (+10 h 48), same spools as v3. Base 4 h 19, stops as before. All checks PASS, colours 0.00 mm2 wrong, overlap man / base 0.

## v5 (2026-12-24 ~17:25): plain palms, connector pins, no black in the mouth (pictures sent, man's print file waits for his OK)
Owner: "make sure all glues perfectly to hand if need use connectors"; two circles on the hands: "When front has fingers back should he plan palm proportions to fingers"; "that's chatgpt mistake it generated him with 9 fingers 5 fromt 4 behind".
Cause: our back picture for Tripo (`art/back_v3_4k.png`) shows four fingers behind every hand, so Tripo made fingers on both sides. My `model_check.json` counted "thumb + 4" from the front only.
Chain (about 2 min, `ready/v5/`): `h1_palms.py` (convex hull of the back half of each hand, rounded, added behind the piece only; the bag hand's torn little finger end cut away and capped) -> `h2_smooth.py` (points slide onto a smoothed surface; slot walls and floor never move) -> `h3_pins.py` -> `h4_mouth.py` = `n4.npz`.
Pins = bits of 1.75 mm filament, holes 2.1 in the hand, 2.2 in the piece, straight down: console 1 x 10 mm; screen 2 x 7 mm; bag 2 x 7 mm. Plastic round every hole at least 0.58 mm. Fit: overlap 0, each piece drops straight down with its pins in (screen: 4 mm of room under the upper hand, comes from his right side).
Before: hand touched the piece on 34 (console), 37 (screen), 75 mm2 (bag) within 0.35 mm.
A1 file `Coder-Console-Screen-Bag-A1-v4.3mf` (2 h 50, same colours and stop as v3): Bambu warning empty, verify PASS, first layer ok, 0 patches in the air. v3 has no holes: in `old/`.
Failed on the bag hand: closing alone (grooves are too shallow), the mirrored palm of the screen hand (too bulky), cutting only the flake (slivers).
OPEN before the man's file: face_lines rows 25-129 (1-24 looked at: clean), then print_chain, base unchanged (v4).

### v5, second step (2026-12-24 ~18:15): ONE printed connector instead of filament bits; the bag's palm as full as the others
Owner: "It's in right prorostion and plan has good support for glue?" -> measured (palm wide x high x thick, front fingers): console 13.2 x 9.6 x 3.4 / 11, screen 14.6 x 9.6 x 3.8 / 15, tile 14.2 x 10.2 x 3.8 / 12; the bag's palm was 1.6 thick -> now 2.8 (rounded sections in `h1_palms.py`).
Owner (circle on the pin picture): "can't you print connector and right hole to fit in prints it self so it slides perfectly and glues both side in connector hole and hand palm so it stays strong" -> `h2b_floor.py` (the hidden notch under the piece filled) + `h3_keys.py` (replaces `h3_pins.py`).
Key 6.0 x 2.0 x 7.0 mm, the same for all three, printed lying; slot 6.3 x 2.3 x 3.2 deep in the palm, 6.3 x 2.4 x 4.2 in the piece. Palm round the slot at least 1.08 mm; overlap 0; key + piece drop straight down free. Order now: h1 -> h2 -> h2b -> h3_keys -> h4 = `v5/n4.npz`.
A tab printed ON the piece does not work: flat on the plate it would sit in the back skin of the palm (console 2.5 mm wide at most, bag none).
A1 file `Coder-Console-Screen-Bag-A1-v5.3mf`: 3 pieces + 5 black keys (2 spare), 2 h 52, same colours and stop; warning empty, verify PASS, first layer ok, 0 patches in the air. v3 and v4 in `old/`: they do not fit this man.
Load at a 120 g knock: bag 3.5 g = 51 N mm; the key alone takes about 200 N mm (4 mm3 x 50 MPa, calculated).

### v6 (2026-12-24 ~18:00): the connector is PART of each piece (THE files to print: A1 v6 + man v6)
Owner (slicer photo of v5): "Why the connectors printing seperate i want them print together so i can glue slide in hand and it fits and stays perfectly please see how slicer connectors works" -> plug on the piece, hole in the palm: `ready/v5/h3_tabs.py` (replaces `h3_keys.py`).
Tab about 6 mm wide, 3.0 mm deep in the palm, slot 0.15 mm bigger all round. Console and screen: 0-3.2 mm from the plate up. Bag: 45 degree underside, top 4.4 mm (its palm starts farther in). No support. It fits only because `h2b_floor.py` filled the notch under the pieces (before that: console 2.5 mm wide at most).
Fit: overlap 0, straight down free; palm round the slots at least 0.98 / 1.15 / 1.04 mm. The screen comes in from the outer side of his hand, 3.4 mm high, then down.
Back of the hand: a version with soft knuckles after a ChatGPT picture (`art/back_hand_ref_chatgpt.png`) was tried and dropped: "No chatgpt gave back reference leave back hand as it is now".
A1 `Coder-Console-Screen-Bag-A1-v6.3mf` 2 h 50, stop layer 22 as before; the slicer shows slot 4 (Bright Blue, then Yellow) as blue, so the Lay's looks blue there: he asked three times. Say this with every file that uses a slot twice.
Man `Coder-Man-150mm-U1-upright-READY-v6.3mf`: chain h1 -> h2 -> h2b -> h3_tabs -> h4 -> weld -> export -> `print_chain.sh`. Colour changed only at the two mouth corners (3.87 mm2) and new skin on the hands (1049 mm2). 129 face places looked at. No support and no plastic in the slots (read from the G-code). Thin parts: laptop lid flagged as before (measured strong), console palm flagged for support touches (thinnest cut 12 mm2 or more).
Slot room 0.22 mm all round, not 0.15: NEW `scripts/qa/printed_plug.py A1.gcode U1.gcode` turns the outer wall lines of both slices back into plastic and slides the tabs in: 0.15 left 0.06-0.10 mm at the tightest spot, 0.22 leaves 0.17 / 0.17 / 0.13 mm, nothing in the way. Palm round the slots at least 0.89 mm.
Man v6 final: 15 h 20; stops layer 97 (+2 h 18) Pure White -> Black (moved from layer 125 so that a start at ~1 AM stops before 4 AM), 237 (+5 h 19) Royal Blue -> Pure White, 554 (+10 h 55) Light Blue -> Dark Green. verify, check_ready with the answered face list, line check, plate map, colours read back 0.00 mm2 wrong, 0 patches in the air: PASS. v4 in `old/`. Base v4 unchanged (soles and seat not touched).
Base v4 checked again (2026-12-24 ~18:55) on a fresh slice: check_ready PASS (4 h 19, stops 121 / 160 / 200), verify PASS, 0 patches in the air, colours and letters looked at from four sides. Mug handle: thinnest cut 10.4 mm2, breaks at about 57 N. fragile_gate flags the mug's open rim (126 mm round, 12 mm2 wall): a wall, not a wire, no change.

## v8 (2026-12-25 ~21:45): THE man file; v7 in `old/`
Owner: "make sure the file is perfect no leaks no uncolored egdes all glues perfectly and front looks clean". Paint read back from the v7 file itself, then looked at: 18 zoom sheets (16 directions), clay beside paint on nose, mouth, eyes, beard, shirt hem.
Found: black ran 0.4-0.9 mm past the moustache onto the UNDERSIDE of the nose (7.6 mm2, seen only from below; my v6 answer said "black up to the nose crease", it was past it). `ready/v8/nose.py`: grows the skin from under the nose over faces that look down (smoothed normal z < -0.25), stops at the fold; the middle of the moustache stays black. `patch3mf.py` = paint only, shape and supports as v7.
Checks on v8: colours read back 0.00 mm2 wrong, check_ready PASS with 164 face places looked at, verify 1/1, 0 patches start in the air, no support on the face, hand pieces A1 v6 slide in with 0.17 / 0.17 / 0.13 mm room (G-code of both), man into base v4: 0.3 mm room, stands on 908 mm2, overlap 0; the test does fail at 0.35 mm sideways or 0.02 mm deeper.
Known and left: the lowest 2 mm of the T-shirt behind the laptop are shirt blue (no white spool loaded there).
Stops unchanged: 176 (+3 h 42) Pure White -> Black, 237 (+5 h 19) Royal Blue -> Pure White, 554 (+10 h 55) Light Blue -> Dark Green; 15 h 22. First use of the new spool: about 10, 5 and 41 min after continue.

## v9 (2026-12-25 22:41): THE man file; v8 in `old/`
Light dots moved in (`ready/v9/dots.py`): black to the white 0.97 mm (was 0.46-0.53), dot 0.9 mm. Same paint elsewhere (234 triangles), shape, supports, spools and stops as v8. check_ready PASS (164 face places), colours 0.00 mm2 wrong, eyes looked at from the print lines: round pupil, dot alone.

## v10 (2026-12-25 22:57): THE man file; v9 in `old/`
Owner (circle on the right cheek, 22:43): "Make both side bear connecting correctly as proportional". `ready/v10/beard.py`: one outline in the side view for both cheeks, about 6 mm wide like the sideburn above it, cut in with a smooth edge: jaw band -> in front of the ear -> sideburn (94 + 82 mm2 skin -> black). From the front only a thin line at the outline of the face is new. The approved picture shows the front only, there the beard fades out at the jaw.
15 h 24; stops 176 (+3 h 39) Pure White -> Black, 237 (+5 h 16) Royal Blue -> Pure White, 554 (+10 h 51) Light Blue -> Dark Green. check_ready PASS (160 face places, 13 new ones looked at), colours 0.00 mm2 wrong, verify 1/1, 0 patches in the air.

## v10 AS THE OWNER REPAIRED IT = THE FILE (2026-12-25 23:05), PRINTING on the U1 since 23:06
"there were leaks in here i fixed them": in Orca he took 9.27 mm2 of black off the smooth lip under the moustache (8.55 middle and right, 0.73 at the left end); nothing else changed (read triangle by triangle). Saved over `models/print_ready/...-v10.3mf`; safe copy `ready/v10/...-OWNER-PAINTED.3mf`, mesh with his colours `ready/v10/owner.npz`. NEVER rebuild over it. His slice: 15 h 31, stops 176 (+3 h 43), 237 (+5 h 21), 554 (+10 h 58).
`bare_edge.py` had found 6.19 of the 9.27 mm2; I had answered it away as "one joined line".

## v5 LETTERS LIE FLAT (2026-12-26 ~14:00): base = `Coder-Base-Mug-Plaque-A1-v5` (A1) + `Coder-Books-U1-v5` (U1); base v4 in `old/`
Owner: "Can't base be printed in a1?", "letters not printing good muffin words come no good so make letters print correctly and stand out", photo of the printed MUFFIN harness (ragged), "See that's why I print base plaque seperate".
Cause: MUFFIN = 0.5 mm strokes printed STANDING; the flat plaque ("Happy Birthday ...") came out clean. Base v4 had the same fault coming: flush standing letters, "BIM & Construction" squeezed to 54 %.
| File | Time | Spools | Stops |
|---|---|---|---|
| A1: base + mug (one piece) + front text as a flat strip | 5 h 14, 74 colour changes | Black 83 g, Pure White 41 g | none |
| U1: books lying on their backs, titles up | 1 h 08 (+ real 1 h 10) | Royal Blue, Black, Pure White, Yellow | layers 76 / 77 / 78, one after the other: Royal Blue -> Red, Black -> Dark Green, Yellow -> Pink |
One piece (v4) on the A1 instead: 13 h 05, 243 g, 280 changes. `ready/v11/letters.py` (geometry) + `go.sh` (slices, letter picture) + `sheet.py`.
- Font = Bahnschrift bold, narrow (DIN): every stroke equally wide. Impact and Segoe Black failed: thin cross strokes vanish, holes close (seen with `scripts/qa/wall_print.py --top`, now reads Bambu files too).
- Titles 3.6 mm high, 0.64 mm proud, strokes about 0.7 mm; plaque 6 mm letters, 0.6 mm proud, strip 0.8 mm thick, bends round the rim into a 0.9 mm deep place; mug letters 4.4 mm, 0.4 mm proud, still printed standing (the weakest spot).
- The lowest book stands 0.64 mm back, so its yellow is done before red, green, pink are needed: 7 colours with 4 heads and three quick stops at the very end.
- Books 34.7 mm wide (was 33), 1.0 mm from the shoe, 1.3 mm from the rim, stand 0.8 mm deep on 394 mm2. Overlap man / base / books / strip 0. verify 2/2, check_ready PASS, Bambu warning empty, 0 patches in the air on the books; base: 2 inside the closed body.
- Not printed yet.
- One printer instead of two (sliced 2026-12-26 14:01, owner asked): both on the A1 = 5 h 14 + 4 h 48 (books: 127 changes, 70 g for a 14 g part); both on the U1 = 1 h 10 + 2 h 57 (base 78 g, no stops). One plate is not possible: the books swap black for green at 12.2-12.5 mm while the base still needs black to 14 mm and the mug to 33 mm.
