# seated_sweatshirt_mala r1c: eyes, brows, moustache traced to the sculpt (Opus xhigh, ~34 min, renders only)

Owner: trace to geometry, not to the photo. Final `color_r1c/final_r1c.npz`: 1,426,484 faces, 0 open / 0 non-manifold,
1 body. skin 13.62 %, black 25.24 %, white 57.03 %, red 4.11 %. Changed 64.35 mm² (eyes 14.64, brows 36.22, moustache
14.26); outside the boxes 0.0000 mm².

- Eyes: opening = sculpted eyeball (eyefit sphere r 5.09/4.90, rms 0.048/0.056; box widened 4.2 -> 4.9 mm), notch
  smoothing (1-D close/open 0.6 mm + 0.15 gauss), last 0.35 mm at each corner designed to a point. Width 7.36/7.06 mm,
  height 1.71/1.86. The sculpt HAS an iris (dished disc): circle fit r 1.71/1.83 mm (r1b 1.00), clipped by the lids,
  white both sides 1.04|2.91 and 1.11|2.30 mm. Lash = upper-lid margin to the first crease, clipped 0.40-0.60 mm
  (median 0.60/0.585), tapered. decal_refine where edges > 0.08 mm (1.30 -> 1.41 M faces), conforming cut.
- Brows: s_brows2 (seeded from own paint), crease ring did not close (strand-carved pads) -> relief plateau, 2 passes,
  + touching raised pieces, close 0.3 / open 0.2 / smooth 0.10. Length 10.26/9.82 mm, median width 2.42/2.24
  (r1b 1.36/1.37, art 1.44), 3D area 35.3/30.6 mm². No skin rim on the walls.
- Moustache: s_brows2 base failed (plateau -0.043 mm, lips push the base up); ball relief fragmented (21/42 mm²);
  kept r1b band + touching raised strands, watershed to the crease, close 0.45 / open 0.3 / smooth 0.15. 53.6 mm²
  projected, median thickness 2.75; lip guard: nothing below the corner chord (sculpted curls 1.3 mm below stay skin).
Checks: islands same as r1b; hair_edge OK (0 notches; brows 0.153, lash 0.090, moustache 0.179); autocheck 93 (same 2
>= 0.5 mm² strands as r1b); view_sawtooth FAIL 3+3 spots of 0.006-0.009 mm² (brow top edge, brow inner end, moustache
top) after 2 tries.
Faults: sawtooth flecks; moustache corner curls left skin (owner call); brows/moustache heavier than the art (they
follow the sculpt, as asked); brow tails follow the strand tips; designed 0.35 mm eye-corner points.
Renders: renders/r1c_face_y*_e*.png (grey | r1b | r1c, 50 px/mm), r1c_hero, r1c_turnaround, r1c_art_vs_model,
r1c_face_vs_art, r1c_eyes, r1c_brows_mouth, r1c_face_sheet, r1c_nape.
