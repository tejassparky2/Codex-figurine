# anime_elf_staff A2 report (Opus xhigh, ~50 min): staff separate with a D-key

Tools work/tools/a2_build.py [clearance] (+ a2_walls, a2_pose, a2_coupon, a2_renders, a2_pause, a2_probe, a2_overlap;
frame work/a2_frame.json). Fists along the axis: lower t -10.3..-0.3, upper t 13.7..28.3.
- staff_a2.npz: 3,301 mm3, 1 body; D-rod r 2.25 with a 0.6 mm flat below t 29.6 (slides in from the top), A1 top
  above t 29 (ribbon cut flat at t 29, above the upper fist), bottom finial slimmed to the D-profile (gold last 6 mm).
- figure_a2.npz: 100,329 mm3, 1 body; D-socket r 2.40 / flat 1.80 (clearance 0.15) through both fists; assembled
  overlap 0.000 mm3. Tripo fists wrap only part of the rod: socket open on 27 % (lower) / 47 % (upper) of the
  perimeter, walls 0.71 / 0.81 mm median -> a 1.2 mm skin sleeve was added (REJECTED by the coordinator: tan "mugs").
- Print pose: flat down, D-flat 4.67 mm above the plate (orb/crescent stand proud), supports on the flat 249 mm2.
- Socket at -45: 37.8 deg from vertical, should bridge (not sliced).
- fit_coupon.3mf: 4 D-channels (0.10/0.15/0.20/0.25, notches 1-4) leaning as at -45 + a 33 mm rod stub raised 4.67 mm
  on supports like the staff; verify_3mf PASS.
- Fragile: staff PASS; figure 3 FAIL (cape 39.5 mm, skirt hem 60 mm spans; upper hand span 13.5 > 13).
- Pause: staff gold + red 0 stops; figure with hair white is still 5 colours because of the red cuff gems -> gems
  must print gold (4 colours, 0 stops) or be hand-painted.
- Faults: D-flat visible from the figure's right (y90); sleeves visible; tails/locks/ears/sheets not done; 1.83 M faces.
-> A2b (A2B_BRIEF.md): no sleeves, thicken the hand itself (open C-grip, rod shows through the fingers), flat toward the
body, leftovers, decimate.
