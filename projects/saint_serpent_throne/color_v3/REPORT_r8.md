# Saint r8 (close r7's open rows). Saved by the coordinator. Commit 03307d3. 60 min (box 45).
SEAT RIM DONE: r6_split.py b8 pulls the joint in front of every brown seat face: brown on the saint 114.3 -> 0.2 mm2 (rim is part-1 geometry,
orange line gone). Red robe hem on the seat front (z 8-11) moves with the rim into part 1 and stays red -> part 1 plan 0 -> 1 stop
(at -45: brown 0-59.45, white from 70.03, window 59.75-69.73). Saint plan unchanged (2 stops, turn 0 / -48). Front diff only in the seat band < z 30.
POT: no carve-free path (saint wraps it: faces within 1.5 mm skin 170, orange 237, red 40, black 146 mm2). Sub-assembly: glue the pot into the
hand first, then saint+pot slides into part 1 along +y (0 from 5 mm; 0.36-0.39 mm3 at 0.5-1 mm). 64 directions ranked (r8_potdirs.py):
best (-0.60,-0.48,0.64), clear after 12.25 mm, carve 271.3 mm3 = 11.1 % (r7 dir 15.5 %, straight up 54.5 %, pot as part of the saint
0 plans / 32). Carved faces 0 px visible at yaw 0/+-35/+-60. Touching glue faces p95 0.217 (saint) / 0.25 (part 1) mm, but glue_fit
FAIL p95 0.869 / 0.779 because the path opens a hidden 317 mm2 channel inside the hand (no contact; glue fills it).
LOOP WALLS NOT CLOSED: thin because a glue face lies close behind (heightfield joint ramps between 0.4 mm z rows -> 0.5-2 mm shelves).
Left 66.3 mm2 < 1.2 mm (25.2 %), right 20.0 (10.5 %), strip 34.9 (71 %). Failed: per-column push back (worse 24 -> 36 %), per-node ray
rule along y (no change), iterated node targets (no convergence), voxel opening -> part 1 (walls pass, front 0 px, but slide 12.9 mm3 and
49 mm2 skin on part 1), thicken 1 mm on the saint (still < 1.2). -> r9 to Fable (owner rule 2026-12-15: failed 2+ = hard task).
Renders color_v3/renders/r8_*.
