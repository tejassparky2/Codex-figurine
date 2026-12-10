# anime_elf_staff A3c: lash rim + brows on the sculpt, leftovers, checks (URGENT, 35 min)

Start: `work/figure_a3b.npz`, `work/staff_a3b_col.npz`, tools `work/tools/a3b_*.py` (face frame, hmap 50 px/mm,
eye dish circles in `work/a3b_eyes.json`). Renders only, no export/slice/git. Checkpoint to "main" at ~15 min.
Coordinator review of `renders/a3b_face_vs_sculpt.png`: iris on the dish + catchlight = GOOD, keep exactly.
1. LASH (main fault): in the grey sculpt the UPPER LID is a raised band (the lid rim ring above each eye, from the eye
   crease up to the outer lid crease) carrying sculpted spikes. Colour that whole raised band + the spikes BLACK, one
   connected component per eye: grow from the eye crease outward over the relief step (height above a ~0.8-1.0 mm
   smoothed copy, or the band between the two closed crease loops), include the spike ridges (top-hat 0.2-0.3 mm as
   ssm r1d), stop at the outer crease. Then close 0.3 / open 0.2 / gauss 0.15 so the outline is clean; both eyes the
   same construction. The small sculpted lower-lid bumps stay skin. The R eye: restore the white strip on its inner
   side (opening = inside the lid crease, not the dish crease).
2. BROWS: raised sculpted pads -> WHITE, exact pad, both matching: trace the R pad (11 mm²), find the L pad by its
   own relief, align a mirrored copy of the R design on the L pad centroid/orientation (not the face midline), union
   with the L pad relief; report both areas (should match within ~15 %). Remove leftover brow paint.
3. Leftovers: the 1.24 mm² face gem and the black flecks near the outer lash ends -> skin (anything dark within 4 mm
   of an eye that is not iris/lash/opening).
4. Checks: colour_cleanup (protect masks), autocheck (report), hair_edge_score, view_sawtooth face (`--views=`),
   pause plans (figure -45 0 stops, staff 0), gem area on cuffs/collar only.
5. Trims (relief + csmooth) ONLY if time remains; else report not done.
Renders (do NOT overwrite older render names: prefix `a3c_`): face vs grey sculpt at the a3b yaws, eye close-ups,
hero FRONT assembled, 4-side turnaround, art side by side. Report + PROVEN rows.
