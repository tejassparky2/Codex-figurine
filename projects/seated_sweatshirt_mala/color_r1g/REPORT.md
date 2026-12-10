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

## r1h (coordinator, ~10 min): owner on r1g "Very bad i said to reduce little so it matches art"
r1g took the art proportions literally (brows 1.34 mm, moustache 34 mm²) = far too thin. r1h = same g1_smooth.py,
reduced only a little: `TAILB=0 PT=0.5 R_MM=1.05 GAPF=0.52 LEN_EW=1.55 HM_C=2.9 HM_MAX=3.2 HM_END=1.3 M_EXT=-0.3
OUT=final_r1h.npz` (35 s) + h5_specks.py (18 pieces, 0.035 mm²) + h6_renders.py.
Brows 2.1 mm max (r1f 2.94), length ~10.9 mm, 60 % of the r1f brow black kept; moustache 2.9/3.2/1.3 mm
(r1f 3.98 centre), 62 % of the r1f moustache black kept, ends 0.3 mm shorter (no droop past the corner).
Mesh 1,446,724 faces, 0 open, 1 body; only brows/moustache changed (78.5 mm²). work/g1_r1h.json.
LESSON: "reduce a little so it matches the art" = keep ~60-75 % of the current feature, not the art's raw proportions.
