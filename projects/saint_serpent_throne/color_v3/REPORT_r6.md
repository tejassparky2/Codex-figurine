# Saint r6 (owner: "for saint do whichever better and looks same like art from front"). Saved by the coordinator ~20:35. Renders only. Commit f8f27f5.
Options (r6_plan.py 4 heads, margin 0.3, gap 1.0; glue_fit --pairs --slide):
r5 joint: slide FAIL >= 2,073 mm3 any direction (saint 2/2 stops, serpent 0/0).
(a) robe behind the loops -> serpent: serpent gains orange 364, brown 132, skin 45, red 42, white 7 mm2; seam through the orange robe at
the hips (yaw +-35): rejected. (b) loops stay on the saint: saint no plan (6 colours, 5 at one height): rejected.
(e2) +y heightfield saint|serpent joint (slide 0.001 mm3) + hip loops cut as -y pieces: best direction, NOT finished: 246 mm2 coil black
still on the saint (210 visible) -> saint no plan; with it removed saint 2/2 stops (checked). r6_dirs.py (78 directions): no single
direction frees more than L loop 62 %, R loop 88 %, strip x 16-30 z 57-65 (56 mm2) 40 % -> L loop needs 2 pieces, strip cannot come off
in one piece. Coils sit on the seat: 272 mm2 brown seat top goes to the serpent (serpent = black, orange, white, brown). Serpent skin/red
slivers 11 mm2. glue_fit e2: rest overlap 0 all pairs; slides saint|serpent 0.001 (+y), loops 0.0 (-y), pot|L loop 0.001; FAIL saint|pot
19.65 mm3 (old pot-seat undercut, r5 10.66); cap-gap p95 0.24-1.5 mm on serpent|loop and saint|L-loop (medians 0.01-0.02; probably the
3-part cap filter, unproven). Pot + loops print together 0 stops.
Small fixes: R pupil straight cut FIXED (r6_fix.py: both pupils = the round L ellipse 1.188 x 1.169 mm + edge_cut 143 tris); lap red
speck NOT found as a separate piece; V / eyelid teeth 0.1-0.3 mm below print resolution.
RAM: a ball-cut try started at 2.36 GB free fell to 0.08 GB; stopped (own process). Final method is a low-memory heightfield.
Work: work/r6g_*.npz (loopL, loopC = R loop, loopR = strip). Renders r6_options.jpg, r6_hero_front.png, r6_turnaround.jpg, r6_parts.jpg,
r6_face.jpg, r6_lap.jpg, r6_art_vs_model.jpg, r6_back_vs_ref.jpg.
