#!/bin/bash
# r8m (2026-12-21) from final_r8l.  Coordinator: her RIGHT eye INNER corner -> WHITE (white = the whole sculpted almond, corner to corner); trace the
# opening edge on the clay from yaw 0 / L35 along the lower-lid margin up to the corner point; skin wedge inside -> white, conforming cut, clean point;
# keep the knob's outer skin, the band, iris, brows; no white on the lid wall.  The wedge is NOT seen in the face frame (it faces the nose): done in
# the owner's FRONT camera (yaw 0, ortho, 450 px/mm, centre -34.15,-37.6,121.6).
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r8/tools; W=$J/color_r8/work
PAL="#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0"; NM=skin,black,white,blue,yellow,grey,cream,pink
mkdir -p $W/r8m $J/renders/r8m; cd $J/color_r8
# look: clay | paint | recess (grey closing 0.5 mm of the view height - height) at yaw 0 and -35
$P $T/m0_look.py $W/final_r8l.npz $W/r8m/m0_in.jpg -34.15,-37.6,121.6 0.7 450 0 -35
# opening = recess > 0.15 mm (the deep fold between the upper-lid underside and the lower-lid margin; the knob is convex -> stays skin) inside the box
# u -0.6..0.35, v -0.3..0.12 of that camera, the component with the skin wedge, + a straight upper line from the band tip (0.124, 0.079) to the
# recess's lowest-right tip (0.203, -0.054) = clean point; SDF smoothed 0.012 mm; own conforming cut at 450 px/mm (retouch.py's 50 px/mm grid +
# 0.08 mm blur erased this 0.25 x 0.12 mm shape: 0.00 mm2), faces seen from this camera only (DEEP 0.15), SKIN -> WHITE
LOWFIT=0 POINT2=1 TH=0.15 HW=0.9 BOX="-0.6,0.35,-0.3,0.12" SIG=0.012 $P $T/m1_trace.py $W/final_r8l.npz $W/r8m/rt_w2.json $W/r8m/w2_dbg.jpg $W/r8m/p2.npz
cd $J; $P color_r5b/tools/r5b_final.py $W/r8m/p2.npz $W/final_r8m.npz
BINS=1 $P $T/h3_proof.py $W/final_r8l.npz $W/final_r8m.npz > $W/proof_r8m.txt
(cd color_r8 && DISC=look/disc_r8d_f0.5/disc.json IRIS_R=0.92 $P tools/f5_measure.py work/final_r8m.npz work/r8m/f5_r8m.json > work/r8m/f5_r8m.txt)
$P $R/scripts/qa/lash_shelf.py $W/final_r8m.npz $W/frame_r8.json her --view 0,-1,0 --json $W/ls_final_r8m.json > $W/ls_final_r8m.txt 2>&1 || true
$P $T/l5_gap.py $W/final_r8m.npz > $W/r8m/gap_r8m.json
for z in "face:-46,-20,-50,-26,112,138" "eyeR:-40.5,-33,-42.5,-35,117,124.5" "browR:-43,-32,-43,-36,121.5,126"; do n=${z%%:*}; b=${z#*:}
  $P $R/scripts/qa/bare_edge.py $W/final_r8m.npz $W/r8m/be_r8m_$n.json --zone=$b --names $NM --palette "$PAL" --top 40 --declared $W/declared_r8h.json > $W/r8m/be_r8m_$n.txt 2>&1 || true; done
bx(){ python -c "x,y,z=$1;r=$2;print(f'{x-r:.2f},{x+r:.2f},{y-r:.2f},{y+r:.2f},{z-r:.2f},{z+r:.2f}')"; }
LI=$(bx "-34.16,-37.5,121.57" 1.5); RI=$(bx "-28.04,-36.22,123.64" 1.5); B=-46,-20,-50,-24,110,138; ER="-40.5,-33,-42.5,-35,117,124.5"
$P $T/l4_ba.py renders/r8m/corners_inner_before_after.jpg $W/final_r8l.npz $W/final_r8m.npz --size 480x480 herR_in0:0:$LI herR_inL35:-35:$LI herR_inR35:35:$LI herL_in0:0:$RI herL_inL35:-35:$RI herL_inR35:35:$RI
$P $R/scripts/quick_render.py renders/r8m/face $W/final_r8m.npz --pal "$PAL" --size 1400x1400 --shot front:0:$B --shot L35:-35:$B --shot R35:35:$B
$P $T/l4_ba.py renders/r8m/chk_before_after.jpg $W/final_r8l.npz $W/final_r8m.npz --size 520x520 R0:0:$ER RL35:-35:$ER RR35:35:$ER
# below views of the new lower edge: m0_look final_r8l / final_r8m at (-34.6,-37.8,121.4) yaw 0 el -25 and yaw -35 el -15 -> work/r8m/low_cmp.jpg
# tried and DROPPED (work/r8m/): p1 = only the wedge under the band tip (u >= -0.04, white's own lower edge as the bound): 0.026 mm2, the skin
#   triangle below the white's jagged diagonal stayed (p1_ba.jpg); TH 0.10 (took the knob's upper half, past the lower-lid margin); CREASE=1 valley fit
#   (found the valley inside the white, nothing below it); retouch.py apply on the traced polygon (0.00 mm2 at 50 px/mm)
