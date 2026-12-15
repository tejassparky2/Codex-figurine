# Saint r7 (owner: "why saint not able to glue 3 parts 1 back and base 2 model 3 gold jug?" - no hand-painting). Saved by the coordinator ~22:20. Commit 958a100.
3 parts: (1) serpent + seat + base, (2) saint WITH the hip coil loops black, (3) gold pot. Orientation scan (r7_scan.py, turn 0-345/15 x tilt
0,-15,-25,-35,-45,-55,+15,+25 + fine -36..-62, assign_heads_min_pauses, margin 0.3): saint WITH the seat block 0 plans / 247; WITHOUT
the seat block 6 plans / 336: turn 0 tilt -48 (chosen) / -50 / -52 / -55 / -58 / -60, 2 stops each. -48: windows 53.65-54.99,
81.32-95.97; H1 orange; H2 black (loops) -> white; H3 red -> black (pupils); H4 skin. Upright: no plan (5 colours over 7.4 mm).
Collision upright 41.2-48.6 mm: skin 414, orange 1313, red 549, white 352 (garland), black 149 (loops) mm2.
Part 1 <= 3 colours at any height, 0 stops (upright, -15/-30/-45). Pot gold 0 stops.
Small changes: seat block -> part 1; seat rim on the saint -> orange 89 / red 25 mm2 (VISIBLE jagged orange line on the seat top edge:
open); stray coil black hidden 9.3 -> saint colours, 4.1 -> skin (visible), 2.5 kept; part-1 skin/red slivers 12 mm2 -> black.
glue_fit --pairs --slide: saint|part1 0.001 (+y), saint|pot 0.073 (d -0.54,-0.07,0.84), part1|pot 0.0; cap gap pot-seat p95 0.89 mm
after the 2.5 mm pot carve (139 mm3, 5.7 %; full path 398 mm3, 16 %): FAIL. Loops joined; L median wall 8.3 mm (21 % < 1 mm), R 8.9
(10 % < 1 mm); strip x 10-30 z 55-68 49 mm2 = 0.4 mm skin (68 % < 1 mm): NOT strong. Pupils fixed (r6_fix + edge_cut).
Open -> r8: seat rim into part 1; strip + wedges strong and hidden; pot insertion path with gap <= 0.3 mm.
