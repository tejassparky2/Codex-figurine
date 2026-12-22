#!/bin/bash
# r8h (2026-12-21) from final_r8g: (1) hairline = one smooth curve on the outer edge of the sculpted strands, (2) upper lids flattened from the
# lash band to the fold (owner circle on renders/r8g/lids_lit_before_after.jpg, "It's still there").
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r8/tools; W=$J/color_r8/work; D=$J/color_r8/look/disc_r8d_f0.5/disc.json
PAL="#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0"; NM=skin,black,white,blue,yellow,grey,cream,pink
cd $J
# 1 hairline: crease watershed -> outer envelope (close 0.3 mm, pockets in the hair -> hair, flecks -> skin) -> one curve (gaussian 0.4 mm, kept within
#   0.08 mm of the trace) -> conforming cut.  World-front camera for the whole hairline (the owner's view), the temple pocket by her left ear kept out.
CAMW=0,0 RELIEF=9 SMOOTH=0.4 TUBE=0.08 KEEPOUT="9.9,15,-1,5.9" SAVECURVE=$W/h1_curve.npy $P $T/h1_hairline.py $W/final_r8g.npz $W/k1.npz $W/k1_dbg.jpg -13 14 0 15.5
#   her left temple (camera turned -45 deg): skin chips on the hair-lock wall -> hair, the lock outline smoothed (only z >= ~127)
CAMW=-45,0 RELIEF=9 SMOOTH=0.4 TUBE=0.08 $P $T/h1_hairline.py $W/k1.npz $W/n2b.npz $W/n2b_dbg.jpg 9 19.5 4.5 10; $P color_r5b/tools/r5b_final.py $W/n2b.npz $W/n2f.npz
#   specks < 0.3 mm2 round the hairline (z >= 126), never in the face-feature box
$P color_r7/tools/islands.py $W/n2f.npz -48,-14,-50,-24,126,139 0.3 --fix $W/n3raw.npz; $P $T/h2_keepface.py $W/n2f.npz $W/n3raw.npz $W/n3.npz; $P color_r5b/tools/r5b_final.py $W/n3.npz $W/r8h_hair.npz
$P $T/h3_proof.py $W/final_r8g.npz $W/r8h_hair.npz          # 0 faces changed in the eyes/brows/nose box and below v=-1, 0 old vertices moved
# 2 upper lids: biharmonic fill of the skin from the lash band to the fold (W1 2.4 mm), black band + eyeball fixed; then undo new self-crossings
ONLY=l UPPER=1 FIXBLACK=1 DISC=$D $P $T/t12_rim.py $W/r8h_hair.npz $W/lidl_2.4.npz 2.4 0.05; $P $T/t15_unx.py $W/r8h_hair.npz $W/lidl_2.4.npz $W/lidl_u.npz
ONLY=r UPPER=1 UPGEOM=1 FIXBLACK=1 DISC=$D $P $T/t12_rim.py $W/lidl_u.npz $W/lidr_2.4.npz 2.4 0.05; $P $T/t15_unx.py $W/lidl_u.npz $W/lidr_2.4.npz $W/lidr_u.npz
$P color_r5b/tools/r5b_final.py $W/lidr_u.npz $W/final_r8h.npz
# gates (declared: 4 strips under strand tips / the lock that bare_edge --fix turned into pale chips; reasons in the json)
for z in "top:-46,-16,-50,-28,130,139" "rtemple:-48,-38,-50,-28,122,132" "ltemple:-22,-14,-42,-24,124,133" "face:-46,-20,-50,-26,112,138"; do n=${z%%:*}; b=${z#*:}
  $P $R/scripts/qa/bare_edge.py $W/final_r8h.npz $W/be_r8hF_$n.json --zone=$b --names $NM --palette "$PAL" --top 40 --declared $W/declared_r8h.json > $W/be_r8hF_$n.txt 2>&1 || true; done
$P $R/scripts/qa/lash_shelf.py $W/final_r8h.npz $W/frame_r8.json her --view 0,-1,0 --json $W/ls_final_r8h.json || true
B=-46,-20,-50,-24,110,138; $P $R/scripts/quick_render.py renders/r8h/face $W/final_r8h.npz --pal "$PAL" --size 1400x1400 --shot front:0:$B --shot L35:-35:$B --shot R35:35:$B --shot L60:-60:$B --shot R60:60:$B
# tried and dropped: h2a (her right temple, camera +40): made the thin wisp hair = two black spikes in the front view; bare_edge --fix on the top box
# (j4/k5): turned strand-tip undersides skin = pale chips from the front and L35/L60; edge_cut sigma 0.4 on top: more waves from L60.
