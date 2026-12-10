# seated_sweatshirt_mala r1g report (Opus xhigh, ~15 min): brows + moustache sized from the art
Owner: "For bust reduce the eyebrows and mustag so it looks like art". Input final_r1f.npz -> final_r1g.npz
(1,445,886 faces, 0 open, 1 body). Only brows/moustache changed: 139.66 mm² black -> skin, 0.51 skin -> black.
EW (eye width) art 76.6 px = model 7.05 mm. Art: brow 0.19 EW thick (1.34 mm), length 1.17 EW (8.25 mm), inner gap
0.60 EW; moustache ~0.15/0.20/0.10 EW (centre/max/end), area 0.50 EW² (~25 mm²).
r1f -> r1g black: brow L 52.60 -> 12.92, brow R 41.51 -> 13.04, moustache 105.15 -> 34.18 mm²; moustache projected
69 -> 23.7 mm², ends at the sculpt mouth corners (model mouth 2.38 EW vs art 1.43 EW).
Method g1_smooth.py (= e1_smooth on r1f): brows same mid-line, art radius/span, one tapered profile; moustache designed
stroke (lower edge parabola through the r1f lower-edge centre + mouth corners) clipped to the r1f shape; conforming cut,
mean-vertex labels. Run: TAILB=0 PT=0.5 HM_C=1.34 HM_MAX=1.76 HM_END=0.7. Tries: 0.47 mm tails 3 saw spots -> 0.67;
0.20 EW moustache read as a lip line (foreshortened clay underside) -> 0.25 EW max.
Checks: specks 15 merged (0.028 mm²); head sawtooth FAIL 2 spots 0.014 mm² (r1f 3). Faults: clay strands outside the
shapes now skin (texture shows); image-right moustache end droops slightly (M_EXT=-0.5 shortens); brow inner ends moved
out 1.9 / 0.6 mm.
