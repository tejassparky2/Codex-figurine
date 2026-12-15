# Krishna r1e (owner circles 12-15: eyes, beard, strands). Worker report saved by the coordinator ~18:10. Renders only.
Mesh color_r1e/work/krishna_r1e.npz. Chain r1d -> s1 strands -> e1_eyes.py -> e2_beard.py -> face_features --parts corners
--corner-length 0 --refine-edge 0 --no-clay-snap (A). ~23 of 45 min. Commit 32e66ec.
| # | row | state | evidence |
|---|---|---|---|
| 1 | eyes | DONE | semi-real rule on the r1b clay opening: iris 0.45 x mean opening = 2.57 mm both, 17 % under upper lid, lower lid clips 21.7 % L / 16.5 % R, centred (white equal both sides), upper lash 0.40 (0.45 drew a second line on the bead row at yaw +35), no lower lash. eye_rules r1d FAIL 5 rows -> r1e PASS (iris d/W 0.48 / 0.47, white 0.8-0.95 mm, lash p05 0.395) |
| 1b | brows | unchanged | no clear difference vs art; tails R 0.236 L 0.043 |
| 1c | corners | DONE re-applied | eye redo brought the L inner wedge back (0.43); now R 0.012/0, L 0.01/0 |
| 2 | beard | DONE | skin only on the lips + 0.45 mm band under the fitted lower-lip bottom; lobes black (11.3 mm2 skin -> black) |
| 3 | strands | DONE | new scripts/qa/strand_gate.py (bead chains by touching collinear similar neighbours). Reverse of the brief: L shoulder: green had spilled onto the inner gold strand (2 beads) and outer gold strand (3) -> back to gold (gold | green | gold as art). R chest: green strand turned gold over the shoulder (5 beads -> green); big bead at the hand end (part 1217, 35 mm2 merged, gold/yellow) -> green |
| 4 | pause plan | unchanged | STRAIGHT 3 stops 52.80 / 77.76 / 104.48 fit (window 2 now 69.33-85.92); none at -45 |
Gates r1d -> r1e: eye_rules FAIL 5 -> PASS; strand_gate 6 -> 4; face_gate 9 -> 8; bump_gate 144 -> 149; two-colour gold
bumps 16/87.4 -> 14/61.1 mm2, green 3/7.7 -> 4/12.8; rough skin|black 0.472 -> 0.481, gold|green 0.534 -> 0.557 (whole-bead
recolours put borders on creases; metric not crease-aware).
strand_gate left (not circled): yellow run in a gold chain at the dhoti 43.7 mm2; 2 black beads under hair at the R strand end;
1 skin bead back of R shoulder; 1 crown bead under hair.
Finding: eye_rules seeds at the eye point and lands in Tripo's sculpted pupil dish (W 1.1 mm); seeding in the white 0.25 mm
above the lower lid (work/frames_below_iris.json) gives W 5.24 / 5.32. Kurta worker hit the same. eye_rules.py not edited.
Small: black specks on the lash-bead row at yaw +-35 (below print resolution, also in r1d); small white tail at the L inner corner.
Renders: renders/r1e_hero_front.png, r1e_face_vs_art.jpg, r1e_strands.jpg; check/chain_map_*.jpg, eyes_zoom2.jpg, cv_e2.jpg.
