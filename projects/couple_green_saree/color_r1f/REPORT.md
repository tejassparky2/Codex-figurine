# couple_green_saree round r1f: bride eyes + brows to the art (owner: "Please match her eyes and eyebrows to art grooms looks ok")

Worker Opus high, 47 min. Saved by the coordinator.

## Result
- `models/parts_r1f/couple_green_saree-r1f-bride-U1.3mf` (56.67 x 44.43 x 189.63 mm, 1,223,842 faces, watertight, 1 body)
  + the r1e groom copied unchanged. Gate --slice PASS, readback PASS, hair_edge OK, autocheck 0 undeclared, verify PASS.
  Fixtures rows FAIL (none exist, as before). Pauses unchanged: 2 stops at -25 (147.72 + 155.04 share a window, 165.28).
- Colour areas outside the eye/brow box identical to r1e (bindi 0.349 mm² unchanged).

## Design (`f1_design.py` -> `f2_ball.py` -> `f3_specks.py`)
- Art measured (0.234 mm/px): visible iris 0.35-0.42 x eye width, top ~25 % hidden, opening h/W 0.38.
- Eyes: one mirrored almond per sculpted opening; iris r 0.74 mm (d = 0.405 W), centred (same gaze), 25 % under the
  upper lid, touching the lower; white 0.73 / 0.78 mm each side; lash 0.42 mm, 25 deg / 0.38 mm outer lift, square ends;
  no lower black. The brief's 0.5 W would fill this sculpt's 1.1 mm opening (the rejected r1e look).
- Brows on each sculpted pad's top crease (deg-3 fit), 0.55 -> 0.43 mm, square ends, 98-99 % on the clay pad.
- Coordinator mid-round fix: brow tails hooked at y+-35 -> tails end where the temple wrap starts (|a| 5.3-5.5),
  tail dip halved. Trade-off: face-on the brows end ~0.6 mm inside the outer eye corner (the art runs past it); the
  peak sits at 0.5 of the length (art 0.65) because the pad fixes it.
- New declaration `bride.r_brow_inner_past_forehead_r1f` (0.54 mm², one connected brow split by the forehead
  silhouette at a+90): coordinator accepted (real designed feature, one component in the mesh).

## Rejected
Taubin smoothing of the serrated pads (moved 0.25 mm, teeth stayed); ball filter R 0.2 on eyes (ate the white); sphere
fit of openings; relief-threshold openings (leaked); first lash flick (hook); tails -6.25/6.12 (hook); TFLAT 0.6.

## Minor flaws left
0.25 mm notch on the right lash top (from above only); small teeth at the outer lash ends at y+-35/60; thin white line
under the outer half of the right lash at y35/60; 0.05 mm step on the left brow top.

## Renders
`renders/r1f_face_vs_art.png`, `r1f_eyes_vs_art.png`, `r1f_face_views.png`, `r1f_turn_bride.png`; sweeps in `work/sweep_final/`.
