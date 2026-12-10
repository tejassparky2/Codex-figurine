# anime_elf_staff A3d: CLEAN lash bands (designed on the sculpt), then checks (URGENT, 35 min)

Start: `work/figure_a3c.npz`, tools `work/tools/a3c_eyes.py` (face frame, hmap, dish circles, openings in
`work/a3c_eyes.json`). Renders only, prefix `a3d_`, no export/slice/git. Checkpoint to "main" at ~15 min.
KEEP unchanged: iris + catchlight (locked faces), eye openings (R inner strip restored), brows (L 9.87 / R 11.0),
staff, leftovers cleanup.

Coordinator review of `renders/a3c_face_vs_sculpt.png`: the lashes are NOT shippable: ragged outer edges, skin holes
between the spikes, a white patch at the R upper outer corner, and the two lashes look different. Relief masks give
ragged shapes; the owner rejects "not smooth and even".

## Fix: DESIGN the lash, placed by the sculpt (proven RULES 4.9 + design_fig.py from white_tee_jeans)
1. Per eye, take the upper arc of the opening (lid crease) from corner to corner. Lash = a band from that arc
   outward, thickness profile t(s) shared by BOTH eyes (s = 0 inner corner .. 1 outer corner): ~0.5 mm at the inner
   corner, rising to the sculpted lid-rim height at mid/outer (measure the L and R rim heights from the relief and
   use their MEAN), with a short tapered flick at the outer corner following the sculpted outer spike direction.
   Outline = smooth curves (no pixel noise): build it as an offset polyline of the smoothed arc, rasterise, gauss 0.1.
2. Spikes: only the big sculpted spikes (the ones visible on the grey sculpt above each eye, typically 2-3 per eye):
   locate their tips from the relief, draw each as a smooth tapered triangle from the band to the tip. Same count
   and similar shape on both eyes (mirror the L set onto R if the R sculpt spikes are weak).
3. Inside the outline: EVERY face (any depth, recesses included) -> black. Outside within 1 mm: anything dark ->
   skin. The R upper outer white patch -> covered by the band or set to skin (it is not eyeball).
4. conforming_cut on the outline field, mean-vertex labels, protect mask. Report: lash area L/R, thickness profile
   samples L/R, spike count L/R.
5. Then checks: colour_cleanup (protect masks), autocheck (report), hair_edge_score, view_sawtooth on the face
   (`--views=`), pause plans (figure -45 0 stops; staff 0), gem area (cuffs/collar only, 52.9 mm²).
Renders: face vs grey sculpt at the a3c yaws, eye close-ups (both eyes side by side, same scale), hero FRONT
assembled with the staff, 4-side turnaround, art side by side, staff close-up. Report + PROVEN rows.
