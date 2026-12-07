# Mom's clip-on watch (hides the wrist glue line)

Owner 2026-12-07, photo of the printed mom + boy with the wrist line circled: "Now to hide that line give me watch".

- The real wrist seam is the 18.5 mm2 cap at (62.06, -14.21, 61.32) in `color/parts/mom.npz` (her hand prints on the
  boy part). NOT the 99 mm2 cap at z 78 that `joint_check.py` names "mom's wrist": that one is the boy's head on her chest.
- Her wrist is ~5.6 x 4.6 mm and touches her shirt at the back (0.2-0.3 mm). A closed ring cannot go on, so the watch
  is a C-clip open toward her body: it slides on from the FRONT, straight back, covering front/top/bottom of the seam.
- `wrist_measure.py` (axis + sections) -> `build_watch.py` (union of wrist sections t -1.8..+0.6, swept toward the
  body so it can slide on, +0.20 mm clearance, 0.9 mm wall, arms clipped at w 3.0, gold dial 3.0 x 0.55 mm on the
  front tilted up) -> `wrist_views.py` (renders on the figure) -> mesh3mf paint_color -> `tilt_project.py --tilt-x 0`.
- Checks: 0 figure vertices inside the watch, 0.18 mm to the shirt; verify_3mf PASS; check_ready PASS (15 layers
  0.16, 5 min, 0.59 g black + 0.34 g gold, no supports, no stops).
- File: `models/print_ready/Family70-Mom-Watch-U1-READY.3mf` (head 1 Black #141414, head 2 Gold #D9A520).

## v2 (owner: "I want it to fit correctly and hide the lines and should look clean good with outfit")
- v1 problem: arms swept straight back (no flex) stuck out toward her body as a chunky C; gold slab face.
- v2 `build_watch2.py 1.1`: strap hugs the wrist at 0.15-0.18 mm all round, 0.75 mm thick, 2.2 mm wide (t -1.45..+0.75),
  smoothed outline, rounded edges; open side toward her shirt; tips 1.1 mm narrower than the widest wrist chord
  (5.42 -> 4.32 mm) so it CLICKS on (estimated bending strain 1.7 %, PLA ~3 %); domed cushion face 2.7 mm with a
  strap-coloured rim (face = slot 2). Tips at w 1.96 (SNAP 0.7 -> 1.50 left the seam visible from her right).
- Checks: 0 figure vertices inside, 1.26 mm to the shirt; seam hidden from front, left, above, below; a thin crevice
  next to the shirt is still visible looking along the arm from her right. verify PASS, check_ready PASS (14 layers,
  4 min, 0.55 g + 0.24 g, no supports, no stops). Printed flat so the ring bends within a layer (strong).
- Colour sheet `renders/mom_watch_v2_colours.jpg`: A gold/white (file default), B red/white, C black/gold, D white/gold.
  Red blends into the red stripes behind the wrist; gold matches grandma's cuff.
- File `models/print_ready/Family70-Mom-Watch-v2-U1-READY.3mf` (v1 file superseded). Not fit-tested on a real print.
- Owner chose red strap + black screen ("Keep red one but make screen black color not white"): Family70-Mom-Watch-v2-Red-U1-READY.3mf (head 1 Red #C8202C, head 2 Black #141414), same geometry as v2, verify + check_ready PASS (4 min). Sent with renders/mom_watch_v2_red_black.jpg.
- Owner then: "Na white was better revert" -> same file name re-made as red strap #C8202C + white screen #F4F4F2 (option B); check_ready PASS. FINAL watch colours: red / white.

## A1 file (owner 2026-12-08: "give me family watch that hides line print file of a1 and say how to put it")
- `a1_lite.py`: watch2_print.npz had 550 k faces (0.02 mm marching-cubes edges). Each colour decimated on its own with
  the red|white border locked (pymeshlab quadric, preserveboundary) -> 63,040 faces, watertight, 0 open / 0 non-manifold,
  deviation p99 0.0025 mm / max 0.0056 mm. Placed at the origin (positive xy, z 0).
- File `models/print_ready/Family70-Mom-Watch-A1.3mf` (Bambu project: slot 1 Red #C8202C strap, slot 2 #F4F4F2 face).
  verify_3mf PASS. OrcaSlicer 2.4.2 with its Bambu Lab A1 0.4 / 0.16mm Optimal @BBL A1 / Generic PLA profiles, 3 walls,
  gyroid 10 %, Textured PEI: sliced OK, 14 layers, 24 min (17 min model), 1.48 g red + 1.15 g white (mostly prime tower).
- NOT checked in Bambu Studio: its CLI (bambu-studio.exe of 2026-11-24) now crashes with 0xC0000005 inside
  BambuStudio.dll (+0x1bf4960) on EVERY file, including Family70-base-U1.3mf that sliced on 2026-12-06; same with a
  clean --datadir and with BambuStudio.conf set aside. Crash dumps in %APPDATA%\BambuStudio\log\*.dmp. Probably a
  repair/reinstall of Bambu Studio is needed; until then, check A1 files with Orca's BBL profiles.
