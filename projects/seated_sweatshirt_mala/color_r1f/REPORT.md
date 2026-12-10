# seated_sweatshirt_mala r1f report (Opus xhigh, ~24 min): equal pupils
Owner on r1e: "ok but pupil size are different on 2 eyes". Only the irises changed (0.67 mm², 0.0 outside the eye boxes).
- One shared r 1.765 leaves visible areas 6.65 % apart (lids clip differently, opening H 1.71 / 1.86); best +-0.1 mm
  centre shift 5.28 %. So radii split minimally: L 1.79 / R 1.74 mm (r1e 1.706 / 1.825); centres moved 0.10 mm on
  the dish (L a -8.891 -> -8.791, R 8.990 -> 8.890), b unchanged; gaze 0.387 / 0.401 (r1e 0.373 / 0.415).
- Visible (lid-clipped) iris: r1e 5.200 / 5.898 mm² (13.4 %) -> r1f 5.465 / 5.580 (2.1 %). Render pixels: face yaw 0
  12.2 % -> 0.8 %; owner view 6.1 % -> 4.9 % (estimate 1.77/1.76 would give ~3 %, not run).
- Method: c1_trace.py eyes stage re-run on r1e (matched r1e labels 100 %), iris boundary rebuilt, conforming_cut 671
  faces, mean-vertex labels, f5_specks fixed 4 slivers (0.0026 mm²).
- Checks: 1,442,748 faces, 0 open, 1 body; islands = r1e; view_sawtooth eyes 4 spots 0.045 mm² all at the brow tails
  (known r1e), head 6 spots = r1e. Output final_r1f.npz; crops renders/r1f_*.png.
