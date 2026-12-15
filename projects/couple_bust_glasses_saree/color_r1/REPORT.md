# Couple bust glasses + saree colour r1 (worker report, saved by the coordinator 2026-12-15 ~18:00). Renders only, 130 mm.
Model color_r1/work/bust_r1.npz: 4,596,682 faces, 122.7 x 111.5 x 130 mm, one piece, labels 0-7. 53 of 75 min.
Palette (dE2000 to art): 0 skin Apricot #E6BAA8 11.3 (Matte Beige 9.3); 1 Black #0E0E10 10.2; 2 Pure White; 3 jacket Rust
Copper #8D4931 8.6 (Tan 9.9); 4 saree/bangles Purple #854C83 7.9; 5 blouse Terracotta Orange #D67842 6.6 (was out of stock
12-11: check); 6 Silk Gold #EFC13A 15.7; 7 bindi Red #BB1D11.
PAUSE PLAN: NONE AS ONE PIECE. Scan turn -90..90 x tilt 0/-15/-25/-35/-45/-55. Upright Z 48.9 = 6 colours, > 4 colours over
62 mm; at -45 Z 98.9 = 7 colours. No single merge suffices; gold hand-painted (846 mm2 printed purple) still 5 colours
Z 48.9-81.5. Options (evaluated only): (a) split groom | bride (owner OK needed): groom 0 stops anywhere; bride with gold
printed no plan; bride gold brushed 1 stop at turn +60 tilt -25/-45 (2 upright); bride gold brushed + red->black 1 stop
turn -90 upright. (b) one piece + more hand-paint. (c) change a colour.
Rows: JOB.yaml + intake DONE (intake found only the groom head); palette DONE (work/palette_dE.json); body pass DONE with
faults (bride's back: skin + brown patches, ragged blouse/saree edges at yaw 180/270: OPEN); eyes corners A + bride near eye
redrawn on clay (e2_neareye.py, white 7.2 mm2, opening 4.42 x 2.04); pg1-3 face chain NOT DONE (time: ~25 min went to the
pause scan); j-brows NOT DONE (face_features brows; bride near brow drawn from strokes, e3_nearbrow.py 9.55 mm2); lips skin +
one teeth crescent DONE; bindi flat red 1.1 mm disc (0.95 mm2) DONE; glasses paint on clay frame (crease cut) DONE, g1_frame
relief paint rejected (skin dashes on rims), OPEN black patch on the nose side at the L lens inner-bottom; glasses S1
(deepen/fuse/blockers) NOT DONE; bump_gate --fix 5 faces in 18 gold bumps, OPEN skin segment on outer gold bangle and purple
bangle end; colour_cleanup + autocheck report only (807: island 474, strand 312, jaggy 20, contact 1).
Gates: bump_gate FAIL 33 (sawtooth: skin|black 351 mm, skin|white 109, black|white 62); face_gate FAIL 43/58 (hair_wall_rim 37
= 69.7 mm2, brow_tail 4 = 0.19, eye_corner_wedge 2 = 0.82, bride R inner 0.67); eye_rules semi_real FAIL: groom 6 rows (iris/eye
0.75 / 0.67 vs 0.40-0.50, white missing one side, lash holes 0.055), bride 13 rows (near lash cover 0.81, holes 0.56, iris/eye
0.11 / 0.23; frame estimated); clay_check HOLD (uncoloured 1.35, spill 4.46, gold on flat clay 88.7 mostly saree border,
off-crease 98.3 mm2).
Glasses fragile baseline (no slice): frame 1 min 1.78 / free 1.85 mm2, span 13.8, joined 74 % FAIL (span > 13); frame 2 min
1.55 / free 2.04, span 13.7, joined 66 % FAIL. Grandma went 1.76 -> 2.70 after deepen_frame.
Open r2: pause option; bride back patches; bangle skin; glasses S1 + fragile + nose patch; groom iris too big; pg1-3 + j-brows
if face refused; corner wedges, hair-wall rims; Terracotta stock.
Renders: renders/r1_hero_front.png, r1_turnaround.jpg, r1_faces.jpg, r1_vs_art.jpg, r1_jewellery.jpg. Commit ddb4f2a.
