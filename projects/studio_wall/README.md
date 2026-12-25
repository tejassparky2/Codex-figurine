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
