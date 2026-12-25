# Studio wall (owner 2026-12-25: "I want to revamp my wall with my y3d logo and everything cool ... so my walls looks good revamped in reels and videos")
- `w/calib.py`: camera and wall size from the two 12 x 18 inch posters in his phone photo (fit within 2.7 px): wall about 1240 mm wide from the door frame to the corner. The poster size is assumed, so he measures before anything is printed.
- `w/clean.py`: posters taken off the photo. `w/parts.py`: logo from `yourideas3d/public/brand/header-logo-gold.svg` + hexagon shelves + figurines in wall millimetres. `w/scene.py` (Blender, same camera) + `w/comp.py` (render / empty render x photo) = the pictures. `w/est.py` = rough print time.
- Set: Y mark 340 x 332 mm (4 pieces, bed 256), word 520 x 96 mm (3 plates), 4 hexagon shelves 244 x 211 x 110 mm, warm LED strip behind the logo. Black + Silk Molten Gold.
- Rough time, one colour, 0.28 mm, A1: mark about 11 h, word 4.7 h, one shelf 9 h and 363 g as drawn (6 mm walls, closed back).
- Looks shown: A cream wall as it is, B charcoal paint with a gold line. Waiting for his choice; no print file made yet.

## THE SIGN (owner "Dark", 2026-12-25 05:20): `sign.py` -> `plates.py` -> four A1 files `Y3D-Sign-<n>-A1.3mf` (also in Desktop/PRINT NOW)
| Plate | Time | Grams (black / dark brown / Molten Gold / light beige) |
|---|---|---|
| 1 Y stem | 4 h 15 | 76 / 14 / 41 / 0 |
| 2 Y left arm + "rs" | 3 h 30 | 64 / 12 / 24 / 4 |
| 3 Y right arm + "3D" | 3 h 54 | 78 / 8 / 28 / 4 |
| 4 "You" + 5 wall tubes | 2 h 51 | 55 / 5 / 21 / 0 |
- Y 341 x 340 mm with its rim, word 510 x 102 mm. One colour per height (black 0-6.8, dark brown -8, gold -11.8, light beige -13.2): 3-4 colour changes a plate instead of 2 per layer.
- Flat tabs (3 mm) printed on the stem / word pieces go under the next piece (slot 3.4 mm, 0.2 mm round, 0.15 mm at the seams): super glue, all lying on their backs. `w/fit.py`: 0 overlap at 8 heights, 841 mm2 glue per arm, 416 mm2 per word joint.
- Hanging: 5 screws (4 x 50 mm, head up to 9.5 mm wide and 3.2 mm thick) through 20 mm tubes, keyholes in the back; `Y3D-Sign-drill-plan.png`. LED strip on the back, 14 mm inside the edge: Y 117 cm, word 111 cm.
- Checks: Bambu warning empty, verify PASS, first layer ok (163-341 cm2 on the plate), no supports. Not printed yet.
- Shapely + svgpathtools are not in the e3d venv: `pip install --target DIR shapely svgpathtools svgwrite mapbox-earcut` and PYTHONPATH=DIR.
- 2026-12-25 13:45 owner: white in place of Light Beige (the two top faces of the Y arms, plates 2 and 3, 4 g each). No change to the files: every change flushes 900 mm3. Same white on both plates.

## LETTERS WITHOUT A BACKING (owner 2026-12-25 13:43: "For yours3d i don't want white background let the wall be it's background" / "Don't want black bg i mean")
- "Yours3D" = 7 loose letters, all Silk Molten Gold, 12 mm thick, flat backs, taped or glued straight on the wall. `sign.py` (`WORD_BACK = False`), `plates.py`, `w/show2.py` (picture, hanging plan, paper guide 1:1 on 2 x A4), `w/thumb.py` (the right small picture in the file).
- The Y keeps its black rim (plate 1 is printed); its two arms are byte-for-byte the same as before, so they fit plate 1.
| Plate | Time | Spools |
|---|---|---|
| 2 Y left arm | 2 h 25 | black 39, dark brown 10, gold 17, white 4 g |
| 3 Y right arm | 2 h 06 | black 33, dark brown 5, gold 17, white 4 g |
| 4 letters + 3 wall tubes | 3 h 37 | gold 93 g, no colour change |
- 7 h 56 -> 8 h 08 in all instead of 10 h 15 for the three old plates (in `old/`). Hanging: 3 screws (only the Y). LED strip only behind the Y (117 cm).
- **THE WALL STAYS CREAM** (owner 2026-12-25 "No i don't want to paint"): all-gold letters are weak on cream, so every letter has a 2 mm black edge like the big Y, still no plate behind (`EDGE = 2` in `sign.py`; 0 = all gold for a dark wall). Plate 4 = `Y3D-Sign-4-Yours3D-letters-A1.3mf`, 4 h 05, black 68 g + gold 44 g, one colour change. Picture of the three kinds: `w/choice.py` -> `Y3D-Sign-cream-wall-3-choices.jpg` (local). My pick = 2, his OK is open.
- **DECIDED (owner 2026-12-25 ~13:55): "give dark one only but i don't want to paint".** Letters = all gold, no edge: `Y3D-Sign-4-Yours3D-letters-gold-A1.3mf` (3 h 37, gold 93 g, `EDGE = 0`); the black-edge file is in `old/`. The dark wall comes from a cover, not paint: offered matte black self-adhesive film (my pick), a black board about 4 x 4 ft, charcoal louvre panels (5 inch x 8 ft, about 290-350 rupees each on IndiaMART, 5 cut in half cover 124 cm; loose letters hold badly on the ribs).
- **Dark cover = matte black self-adhesive film** (owner looked at a 30 x 152 cm roll on Amazon; silk-texture and glossy ones refused: they shine in video). `w/film.py 4` = 4 rolls and the sign drawn to size in his tall photo -> `Wall-black-film-and-sign.jpg` (local, his room: not for posting).
  Measured in that photo (posters taken as 12 inch wide, +-8 %): window frame to corner 132 cm, end of the curtain rod to corner 121 cm, under the wall socket to the table 158 cm. 4 rolls = 118 cm: from the corner to just before the rod, top edge right under the socket. He measures corner to rod before ordering.
- **CHANGED BACK (owner 2026-12-25 14:04: "give file to print the one you gave before i saying no dark let me wall background"):** the FIRST version with the black plate behind "Yours3D". Current files: `-2-Y-left-arm+rs-` (3 h 30), `-3-Y-right-arm+3D-` (3 h 54), `-4-You+tubes-` (2 h 51); 5 screws, `Y3D-Sign-drill-plan.png`. The loose-letter files and the paper guide are in `old/`. `sign.py` stands on `WORD_BACK = True`; the plate list of these files is in git 21f42031 (`plates.py`). On the black film the plate hardly shows and keeps the letters in line. White instead of light beige: the same white on plates 2 and 3.
- **FINAL (owner 2026-12-25 ~14:15, after the picture on black film: "Then give that version"):** loose gold letters. Files: `-2-Y-left-arm-` (2 h 25), `-3-Y-right-arm-` (2 h 06), `-4-Yours3D-letters-gold-` (3 h 37 with 3 wall spacers); 3 screws + tape; plan and paper guide in PRINT NOW. The black-plate files are in `old/`. PRINTED so far: plate 1, the stem, clean (photo); its brim must come off the four tabs before the arms go on.
- **Gold = the old Haiteng Silk Gold, not Molten Gold** (owner 2026-12-25, photo of the spool on the A1). Needs: arms 17 g each, letters 93 g. The arms must be this gold (the stem is). The letters only if at least 8 mm of gold is left on the core after the arms, else the whole word in Molten Gold; never two golds inside the word. The saint's Molten Gold is free, so the letters can print the same evening.
- **2026-12-25 ~20:40: stem and LEFT arm PRINTED** (photo: clean, brim still on; the arm with the wide brown side is the left one). I first read the photo as three pieces: it was two, the arm lay on the stem. Next: right arm (2 h 06, gold 17 g), then the letters (gold 93 g) if at least 8 mm of the old gold is left. Tab fit not tried.
- **TAGLINE (owner 2026-12-26 00:00: "Also make tagline for wall yours3d one "Printing Layer By Layer""):** `tagline.py` -> `Y3D-Sign-5-tagline-A1.3mf` (also in PRINT NOW), 1 h 58, black 14 g + gold 28 g, one colour change (layer 9). Lora italic 700, as wide as Yours3D (500 mm), 28 mm under it, 7 mm thick.
  Every word is ONE piece: 1.6 mm black foot under the letters + two black rails and links to the i dots behind (hardly seen on the black film; on a cream wall they would show). 4 pieces instead of 22 to line up. Checks: slicer warning empty, verify 1/1, 8 closed solids, layer 1 108 cm2. Not printed yet; needs 28 g more of the old gold after the letters (93 g), else the whole line in Molten Gold.
  `w/show_tag.py` = pictures from the file, `w/guide.py` = new paper guide with both lines (`Yours3D-and-tagline-paper-guide-A4.pdf`, replaces the letters-only one), `w/film.py 2 395 600` = the wall with 2 rolls of 60 cm.
- **2026-12-26 ~01:50 the old Haiteng gold ran out during the letters; the owner went on with Silk Molten Gold** ("i used molten gold on left layers let's see how it comes out"). All seven letters print layer by layer together, so their fronts are one gold; the line between the two golds is on the sides at one height. The big Y stays old gold. Tagline (`-5-tagline-`): Molten Gold too, 28 g. About 840 g of Molten Gold left before this (the saint needs 34 g, on the U1 from ~14:30).
