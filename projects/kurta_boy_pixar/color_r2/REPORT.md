# Kurta boy r2 (owner circles 12-15: fringe hairline, temple strip, hand at the pocket). Saved by the coordinator ~18:30. Renders only.
work/kurta_r2.npz (150 mm, ~1.75 M faces, watertight). Reproduce: bash ../tools/run_r2.sh from color_r2/work (from color_r1/work/kurta_r1.npz). Commit d73ac27.
| circle | state | evidence |
|---|---|---|
| fringe both sides | DONE | one smooth edge on the sculpted lock tips; half-skin strands + hidden walls black; colour_cleanup crease cut -> fringe_fill.py (decal_refine) -> fringe_walls.py -> edge_cut |
| temple strip (his R) | DONE | temple_edge.py: edge row-wise onto the strongest concave crease within 0.9 mm, smoothed along height; decal_refine |
| hand in pocket (viewer L) | DONE | crease cut skin/white: 11.1 mm2 skin->white, 2.5 white->skin; bump_gate sawtooth at (-9.5,-6.2,44.7) gone |
| other hand | same cut | 6.6 -> white, 0.3 back; sawtooth at (16.4,-1,48.2) gone |
| eyes/brows/palette | unchanged | eye_rules identical |
| pause plan | 0 stops at -45 | ranges within 0.3 mm of r1 |
| outside boxes | 1.7 mm2 changed | temple edge continuation by the ear |
Gates: bump_gate FAIL 40 (= r1); rough skin/white 0.43 -> 0.399, skin/black 0.464 -> 0.533, hairline 0.366 -> 0.493 (new
edges; 80 px/mm close-ups: < 0.05 mm zigzag from sub-triangle paint). clay_check HOLD uncoloured 4.2 / spill 7.2 /
off-crease 1.85 (strands now all black = no edge on relief; spill = forehead under the big lock, seen only from below).
face_gate hair-wall 37.5/34.5/47.9/5.2 (r1 34/63/6/34). Failed: colour_cleanup crease cut at the temple (moved edge into hair,
strip wider); temple_edge v1 turned loose strand tips skin (fixed). Open: sub-nozzle ticks under the lock (from below) and at
the temple wall at yaw 40. Renders: r2_hero_front.png, r2_fixes.jpg, r2_turnaround.jpg, r2_face.jpg, r2_face_vs_art.jpg.
