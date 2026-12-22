#!/bin/bash
# r8l (2026-12-21) from final_r8k.  Owner (no circles): "the brows wrong and eyes has skin patch and few side eyes white gone more then its clay".
# Coordinator (renders/r8k/chk_eyes.jpg): her RIGHT eye OUTER corner: the clay opening reaches further than the white; a SKIN wedge inside the
# opening between the end of the lash band and the white.  Cause: r8e t16_fill rebuilt that corner (new faces skin), t11 put the band end on it,
# r8f bare_edge --fix (circle 5 "thin black line") turned the band's lower part on the fill to skin -> skin left between band and white
# (face frame a -6.71 .. -6.26, white ended 0.45 mm short of the band end).  Brows NOT touched (owner asked separately).
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r8/tools; W=$J/color_r8/work
PAL="#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0"; NM=skin,black,white,blue,yellow,grey,cream,pink
mkdir -p $W/r8l $J/renders/r8l
cd $J/color_r8
# 0 looks (face frame): l0_look (eyeball-sphere residual), l1_corners (4 corners x260 px/mm, walls), l2_depth (recess = grey closing - height)
$P $T/l0_look.py $W/final_r8k.npz $W/r8l/l0_k.jpg 120; $P $T/l1_corners.py $W/final_r8k.npz $W/r8l/l1_k.jpg 260; $P $T/l2_depth.py $W/final_r8k.npz $W/r8l/l2_k.jpg 120 0.9
# 1 her right outer corner: white = the clay opening between the band's lower edge (the r8f fold cut, kept) and the lower-lid margin (clay: first
#   up-facing pixel below b -0.15, + the white's own lower edge for a > -6.0, one robust quadratic), from the band end (a -6.72), slanted end;
#   WORLD-x limit at the band tip (-38.308, 120.656) + 0.8 x drop in z, so the deeper faces do not poke past the tip in the owner's front camera;
#   two conforming cuts (face-frame SDF, world-x field), only SKIN -> WHITE, front faces (DZ 0.6)
SLANT=1 DMIN=-9 XTIP=-38.308,120.656 XSLOPE=0.8 $P $T/l3_corner.py $W/final_r8k.npz $W/r8l/x2.npz $W/r8l/x2_dbg.jpg
cd $J; $P color_r5b/tools/r5b_final.py $W/r8l/x2.npz $W/final_r8l.npz
# gates
BINS=1 $P $T/h3_proof.py $W/final_r8k.npz $W/final_r8l.npz > $W/proof_r8l.txt
$P $T/l5_gap.py $W/final_r8k.npz > $W/r8l/gap_r8k.json; $P $T/l5_gap.py $W/final_r8l.npz > $W/r8l/gap_r8l.json
(cd color_r8 && DISC=look/disc_r8d_f0.5/disc.json IRIS_R=0.92 $P tools/f5_measure.py work/final_r8l.npz work/r8l/f5_r8l.json > work/r8l/f5_r8l.txt)
$P $R/scripts/qa/lash_shelf.py $W/final_r8l.npz $W/frame_r8.json her --view 0,-1,0 --json $W/ls_final_r8l.json > $W/ls_final_r8l.txt 2>&1 || true
for z in "face:-46,-20,-50,-26,112,138" "eyeRout:-40.5,-37,-40,-36.5,119,122" "eyeLout:-26,-22.5,-36,-32,124,127" "eyeR:-40.5,-33,-42.5,-35,117,124.5" "eyeL:-31,-23.5,-38,-31,120,127.5"; do n=${z%%:*}; b=${z#*:}
  $P $R/scripts/qa/bare_edge.py $W/final_r8l.npz $W/r8l/be_r8l_$n.json --zone=$b --names $NM --palette "$PAL" --top 40 --declared $W/declared_r8h.json > $W/r8l/be_r8l_$n.txt 2>&1 || true; done
# pictures
ER="-40.5,-33,-42.5,-35,117,124.5"; EL="-31,-23.5,-38,-31,120,127.5"; B=-46,-20,-50,-24,110,138
$P color_r5/tools/pics.py renders/r8l/eyes_clay_paint.jpg $W/final_r8l.npz --size 560x560 R0:0:$ER RL35:-35:$ER RR35:35:$ER RL60:-60:$ER RR60:60:$ER L0:0:$EL LL35:-35:$EL LR35:35:$EL LL60:-60:$EL LR60:60:$EL
$P $R/scripts/quick_render.py renders/r8l/face $W/final_r8l.npz --pal "$PAL" --size 1400x1400 --shot front:0:$B --shot L35:-35:$B --shot R35:35:$B
bx(){ python -c "x,y,z=$1;r=$2;print(f'{x-r:.2f},{x+r:.2f},{y-r:.2f},{y+r:.2f},{z-r:.2f},{z+r:.2f}')"; }
LO=$(bx "-38.46,-38.41,120.24" 1.5); LI=$(bx "-34.16,-37.5,121.57" 1.5); RI=$(bx "-28.04,-36.22,123.64" 1.5); RO=$(bx "-23.76,-35.36,125.28" 1.5)
$P $T/l4_ba.py renders/r8l/corners_outer_before_after.jpg $W/final_r8k.npz $W/final_r8l.npz --size 480x480 herR_out0:0:$LO herR_outL35:-35:$LO herR_outR35:35:$LO herL_out0:0:$RO herL_outL35:-35:$RO herL_outR35:35:$RO
$P $T/l4_ba.py renders/r8l/corners_inner_before_after.jpg $W/final_r8k.npz $W/final_r8l.npz --size 480x480 herR_in0:0:$LI herR_inL35:-35:$LI herR_inR35:35:$LI herL_in0:0:$RI herL_inL35:-35:$RI herL_inR35:35:$RI
$P $T/l4_ba.py renders/r8l/chk_before_after.jpg $W/final_r8k.npz $W/final_r8l.npz --size 520x520 R0:0:$ER RL35:-35:$ER RR35:35:$ER
# tried and DROPPED (kept in work/r8l/): m1 (recess filter DMIN 0.02: stopped 0.3 mm short of the corner), m2/m5 (no world-x limit: white 0.14 mm past the
#   band tip in the front camera and ~0.3 mm past the fold seen from below), m3 (band thickened to 0.42 with a square end: a black flag on the lid wall),
#   m4 (band lower edge refitted: black tooth at R35 = the r8f 'thin black line'), n1 (bare_edge --fix on the fin underside: black flag at R35),
#   c30/c45 (crease-limited flood: removed nothing), d0.15/d0.3 (shallower DZ: no change), ea/eb/ec (later / slanted face-frame ends)
