#!/bin/bash
# r8i (2026-12-21) from final_r8h: ear pocket + lock by her left ear, her left eye's inner-corner lash start, her right eye's inner-corner knob,
# the 2 inherited zero-area faces (her left inner-corner white).  The top hairline is NOT re-traced (see REPORT r8i: both +-35 traces left the edge
# 0.13-0.24 mm off the strand foot along 7-19 mm).
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r8/tools; W=$J/color_r8/work
PAL="#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0"; NM=skin,black,white,blue,yellow,grey,cream,pink
cd $J
# 1 the lock in front of her left ear, traced in a camera turned -55 deg (lock outline smooth, chips on the hair underside -> hair); window kept below the hair edge
HAIRMIN=4 CAMW=-55,0 RELIEF=9 SMOOTH=0.3 TUBE=0.08 $P $T/h1_hairline.py $W/final_r8h.npz $W/w1.npz $W/w1_dbg.jpg 11 19.5 0.5 5.8
# 2 the skin pocket between the face and the lock, world front, narrow band (0.4 mm) so the pocket stays skin and only its ragged edge is re-traced
HAIRMIN=3 BAND=0.4 CLOSE=0.1 CAMW=0,0 RELIEF=9 SMOOTH=0.25 TUBE=0.08 $P $T/h1_hairline.py $W/w1.npz $W/w2.npz $W/w2_dbg.jpg 9 13 1.5 5.8; $P color_r5b/tools/r5b_final.py $W/w2.npz $W/w2f.npz
$P color_r7/tools/islands.py $W/w2f.npz -26,-14,-38,-18,123,132 0.3 --fix $W/w3raw.npz; $P $T/h2_keepface.py $W/w2f.npz $W/w3raw.npz $W/w3.npz; $P color_r5b/tools/r5b_final.py $W/w3.npz $W/w3f.npz
# 3 inner corners: her left eye lash start (convex taper) + white corner smoothed, cut; her right eye knob ironed (150 steps, r 0.65 mm); crossings undone
KNOB=-1.75,0.2 KR=0.65 ITERS=0 $P $T/h5_innercorner.py $W/w3f.npz $W/w4a.npz $W/w4_dbg.jpg
KNOB=-1.75,0.2 KR=0.65 ITERS=150 $P $T/h5_innercorner.py $W/w3f.npz $W/w4.npz $W/w4_dbg.jpg; $P $T/t15_unx.py $W/w4a.npz $W/w4.npz $W/w4u.npz; $P color_r5b/tools/r5b_final.py $W/w4u.npz $W/w5.npz
# 4 weld the near-coincident vertex cluster that held the 2 zero-area faces (inherited since r8f; all white, her left inner corner)
$P $T/h6_weld.py $W/w5.npz $W/w6.npz 3.5e-5; $P color_r5b/tools/r5b_final.py $W/w6.npz $W/final_r8i.npz
BINS=1 $P $T/h3_proof.py $W/final_r8h.npz $W/final_r8i.npz
for z in "top:-46,-16,-50,-28,130,139" "rtemple:-48,-38,-50,-28,122,132" "ltemple:-22,-14,-42,-24,124,133" "ear:-26,-17,-38,-18,123,131" "face:-46,-20,-50,-26,112,138"; do n=${z%%:*}; b=${z#*:}
  $P $R/scripts/qa/bare_edge.py $W/final_r8i.npz $W/be_r8i_$n.json --zone=$b --names $NM --palette "$PAL" --top 40 --declared $W/declared_r8h.json > $W/be_r8i_$n.txt 2>&1 || true; done
$P $R/scripts/qa/lash_shelf.py $W/final_r8i.npz $W/frame_r8.json her --view 0,-1,0 --json $W/ls_final_r8i.json || true
B=-46,-20,-50,-24,110,138; $P $R/scripts/quick_render.py renders/r8i/face $W/final_r8i.npz --pal "$PAL" --size 1400x1400 --shot front:0:$B --shot L35:-35:$B --shot R35:35:$B --shot L60:-60:$B --shot R60:60:$B
# tried and dropped: top re-trace at yaw -35 / +35 (TUBE 0.08 on the trace, then 0.09 on the present edge): smooth from L35/L60 but bare_edge
# black-on-skin strip 18.9 x 0.14 mm (-35) and 7.6 x 0.24 mm (+35, foreshortened tube); h4_corner.py (bare_edge clay targets at the inner corners):
# painted whole corner whites black; bare_edge --fix on the lock strips: a pale chip on the hair underside (front view).
