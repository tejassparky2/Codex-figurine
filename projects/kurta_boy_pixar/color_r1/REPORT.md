# Kurta boy colour r1 (worker report, saved by the coordinator 2026-12-15 ~17:45). Renders only.
Model color_r1/work/kurta_r1.npz: 150 mm (57.9 x 58.9 x 150), 1,565,252 faces, 1 body, 0 open edges. GLB untouched.
Renders: r1_hero_front.png, r1_turnaround.jpg, r1_face.jpg (yaw 0/+-35/+-60, 42 px/mm), r1_face_vs_art.jpg.
Palette (4 heads): skin Apricot #E6BAA8 18.2 %; Black #0E0E10 39.6 % (hair, brows, iris, lash); Pure White 39.1 % (eye
white, catchlight, kurta, pyjama); Dark Brown #4C2C21 3.1 % (loafers). Cream -> Pure White (no cream spool on the shelf;
Ivory as a 5th colour = 1 stop: Dark Brown -> Ivory/White between 17.5 and 93.1 mm at -45). Owner to choose.
Pause plan: 0 stops at -45 face up (also 0 upright). T1 Dark Brown 0-17.2; T2 White 3.5-66.8 + 93.4-101.3;
T3 Apricot 5.4-15.5, 33.1-45.2, 60.4-112.8; T4 Black 63.1-123.2.
Rows: init/validate/measure/plan DONE (soles 75 % contact; 0.2 mm cut at READY -> 80 %); clay read (sculpted eyeball,
iris dish+ring, lid rim, bead lashes, brow pads, closed smile); Pixar eyes DONE (white = eyeball, black iris = sculpted
ring r 2.61/2.52 mm, one catchlight upper right both eyes as art, lash = lid rim + beads); brows clay pads (tails 0.069 /
0.074 mm2); hairline on the locks, sideburns smoothed, R ear edge on the crease; lips skin, no teeth; garments plain;
edges skin/black rough 0.51 -> 0.464, hairline 0.42 -> 0.366; neck min 127.7 mm2 at z 82 (2.2x the snapped elf neck,
not widened; add the solid neck band at READY).
Gates: bump_gate FAIL 40 (3/75 clay bumps; black/white 0.977 from sub-triangle iris/lid edges); face_gate FAIL (report
only; brow tails 0.07, hair-wall 6-63 mm2 = accepted-model range); eye_rules Pixar FAIL 4 rows (misreads the sculpted iris
dish as the eye; with --crease-t 5 the L eye passes: width 9.4, white sides 2.1/0.8); clay_check HOLD (0 uncoloured, 0.43 mm2
spill in 5 spots <= 0.12); colour_cleanup 3 specks + 19.4 mm2 crease cut; autocheck 128 findings 9.99 mm2 (6 >= 0.5 mm2
checked: sideburn gaps, nape, loafer rim 0.7, fringe underside, collar V neck skin (right), hand in pocket (right)).
Deviations: irises black (Pixar rule); iris 0.67/0.63 of the opening (sculpted ring) vs rule 0.52; lash 0.88-0.93 mm
(sculpted) vs 0.45-0.50; lips skin; cream -> Pure White.
Failed: eyes from texture only (white on the lid rim, bead row half black, iris 0.8 mm off); first iris fit r 1.72;
3D-majority smoothing (rough 0.47 -> 0.57, dropped).
Open: tiny leftovers < 0.16 mm2; eye_rules needs sculpted-iris support; cream choice; READY steps after OK (0.2 mm sole
cut, tilt_project -45 + support base, 0.16 mm, neck band, fragile check once, check_ready). Commit f9cefec.
