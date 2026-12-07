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
