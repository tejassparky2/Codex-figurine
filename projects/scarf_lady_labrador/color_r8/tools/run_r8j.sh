#!/bin/bash
# r8j (2026-12-21) from final_r8i.  Owner circles on r8i face_L35 / L35b / R35: "Eyebrows seem extending more the clay and Still color leaks on theeth
# and lashes see how we did theeth and lashesh traces and colors on previous models"; coordinator: use the proven smooth-job tools (beach couple edge_all
# + c_fix reg = scripts/auto/edge_cut.cut_region with crease pins off), quick_render --fast for own checks.
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r8/tools; W=$J/color_r8/work
PAL="#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0"; NM=skin,black,white,blue,yellow,grey,cream,pink
cd $J
# 1 brows = the sculpted pad only (relief = clay - thin-plate base over the brow + 0.7 mm; pad = relief > 0.25 x plateau): black outside -> skin (the
#   outer-end hook of her left brow), skin on the pad -> black; then csmooth 0.2 on both outlines (r8f tool)
CLOSE=0.3 MODE=relief DEPTH=0.45 $P $T/t20_brows.py $W/final_r8i.npz $W/j1.npz $W/j1_dbg.jpg 0.7 0.25
(cd color_r5/tools && $P r5_bsmooth.py $W/j1.npz $W/j1s.npz --sig .2)
# 2 teeth = whole crowns by clay pieces (football b14 port): crease-10 pieces < 6 mm2 and >= 40 % white -> white; + the all-skin last crowns at her left
#   corner (pieces past |u| 4.8 in the tooth row touching a crown, 5 rounds)
SPILL=0 CORNER=4.8 CMIN=0 CIT=5 CH=-3.3 $P $T/j2_crowns.py $W/j1s.npz $W/j2.npz
# 3 ONE whole-face edge pass (beach edge_all / c_fix): head r < 26 mm sigma .2 drift .18 (eyes, brows, mouth excluded); teeth sigma .3 drift .18
#   (the brows' own edge_cut pass was tried and DROPPED: it made both brow outlines ragged, lk_bends.jpg)
SKIP=brows TCREASE=181 ST=.3 DT=.18 $P $T/j3_edges.py $W/j2.npz $W/j3.npz
# 4 top hairline = one smooth curve traced from the owner's camera (L35 = world yaw -35, h1_hairline CAMW; r8i test s2 way, now kept because the owner
#   circled the top edge again); KEEPOUT (in that camera's u, v mm): both brows (a first run without them broke her right brow's outer end: lk_bends.jpg)
CAMW=-35,0 RELIEF=9 SMOOTH=0.4 TUBE=0.08 KEEPOUT="9.9,15,-1,5.9;-12.5,-1.5,-2.5,3.5;1,9.6,1.2,6.9" $P $T/h1_hairline.py $W/j3.npz $W/j4.npz $W/j4_dbg.jpg -13 14 0 15.5
# 5 outer eye corners (retouch.py, traced in the owner's cameras): her left band continued at its own height to the corner tip from L35 (the broken thin black
#   line past the old band end was the leak); her right: black fleck on the skin past the corner -> skin, and from R35 the white strip on the
#   lower lid rim -> skin (E8)
$P $R/scripts/auto/retouch.py apply $W/j4.npz $W/j6.npz $T/rt_r8j_eyes.json
# 6 one-colour specks < 0.06 mm2 in the head (eyes excluded) merged into the colour round them (beach c_fix specks).  The c_fix brow CLOSING (R 0.15) was
#   tried and DROPPED: spikes all round both brows (lk_b5.jpg)
MAXA=0.06 $P $T/j5_close.py $W/j6.npz $W/j7.npz 0
$P color_r5b/tools/r5b_final.py $W/j7.npz $W/j7f.npz
# 7 her right temple: the skin 'tent' between two hair locks seen from L35 (owner L35b circle) -> hair, front faces of that view only (yaw 0 unchanged);
#   a few ~0.1-0.2 mm pale flecks at its lower edge stay (not islands, not reached by the polygon)
$P $R/scripts/auto/retouch.py apply $W/j7f.npz $W/j8.npz $T/rt_r8j_temple.json
MAXA=0.06 $P $T/j5_close.py $W/j8.npz $W/j9.npz 0; $P color_r5b/tools/r5b_final.py $W/j9.npz $W/j9f.npz
# 8 her RIGHT mouth corner (owner R35 'lower teeth/lip edge'): bare_edge rows 0,1 of the mouth box (white on skin clay, 0.43 + 0.38 mm2, the teeth pass
#   had dragged the band white onto the lip) -> fixed by bare_edge --fix (looked at first: lk_mfix.jpg), then the white chip it left -> skin (retouch, R0 + R35)
$P $R/scripts/qa/bare_edge.py $W/j9f.npz $W/be_mfix.json --zone=-35,-24,-39,-31,110.5,117 --names $NM --palette "$PAL" --top 40 --declared $W/declared_r8h.json --fix $W/jm_fix.npz --fix-only 0,1 || true
$P $R/scripts/auto/retouch.py apply $W/jm_fix.npz $W/jm_fix3.npz $T/rt_r8j_mouthR.json; $P color_r5b/tools/r5b_final.py $W/jm_fix3.npz $W/final_r8j.npz
# gates
BINS=1 $P $T/h3_proof.py $W/final_r8i.npz $W/final_r8j.npz > $W/proof_r8j.txt
for z in "top:-46,-16,-50,-28,130,139" "rtemple:-48,-38,-50,-28,122,132" "ltemple:-22,-14,-42,-24,124,133" "ear:-26,-17,-38,-18,123,131" "face:-46,-20,-50,-26,112,138" \
         "browR:-43,-32,-43,-36,121.5,126" "browL:-30,-21,-40,-32,123.5,130" "mouth:-35,-24,-39,-31,110.5,117" "eyeLout:-26,-22.5,-36,-32,124,127" "eyeRout:-40.5,-37,-40,-36.5,119,122"; do n=${z%%:*}; b=${z#*:}
  $P $R/scripts/qa/bare_edge.py $W/final_r8j.npz $W/be_r8j_$n.json --zone=$b --names $NM --palette "$PAL" --top 40 --declared $W/declared_r8h.json > $W/be_r8j_$n.txt 2>&1 || true; done
$P $R/scripts/qa/lash_shelf.py $W/final_r8j.npz $W/frame_r8.json her --view 0,-1,0 --json $W/ls_final_r8j.json > $W/ls_final_r8j.txt 2>&1 || true
# pictures (lit quick_render; own working checks used --fast)
B=-46,-20,-50,-24,110,138; $P $R/scripts/quick_render.py renders/r8j/face $W/final_r8j.npz --pal "$PAL" --size 1400x1400 --shot front:0:$B --shot L35:-35:$B --shot R35:35:$B --shot L60:-60:$B --shot R60:60:$B
$P $T/j1_look.py renders/r8j/clay_paint_zooms.jpg $W/final_r8j.npz --yaws=-35,0,35 --regions browL,browR,mouthL,mouthR,eyeLout,eyeRout --tile 460x340
# per-circle before | after = crops of renders/r8i/face_*.png | renders/r8j/face_*.png at the owner's cameras -> renders/r8j/circle_ba_00..09.jpg
# tried and DROPPED: t20 FRAC .5 (pad too thin), CLEAN-only cut-back (j_b_0.15 / j_b_0.25: no growth on the pad's skin), brow edge_cut pass (ragged), c_fix closing
#   on the brows (spikes), h1 CAMW -35 without brow KEEPOUT (broke her right brow end), j2 SPILL 0.15 (turned the r8 white band under the crowns skin, ragged),
#   teeth edge pass with crease pins ON (sawtooth kept), first eye-corner polygon (black knob at the band end), retouch on the 0.08 mm brow notch (0 mm2: not reached)
