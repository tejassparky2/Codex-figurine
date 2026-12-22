#!/bin/bash
# r8k (2026-12-21) from final_r8j: ONLY the V notch on her right brow top (r8j crop_notch.jpg; face_R35 px ~880,780; face_front px ~505,770).
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r8/tools; W=$J/color_r8/work
PAL="#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0"
cd $J/color_r8
# 1 pick the notch faces in an id buffer (R35 / front / L35): 5 skin faces, 3 of them long slivers (longest edge 0.75-0.80 mm, aspect 11-52) with one vertex
#   dipping ~0.09 mm into the brow, left by the r8j pad cut.  Relabelling them whole would put black 0.2 mm onto the forehead -> not done.
$P $T/k1_notch.py $W/final_r8j.npz
# 2 cut a straight top edge across the notch (front id buffer, 300 px/mm, the edge as it is outside the notch columns) and skin below it -> black
$P $T/k3_notch_cut.py $W/final_r8j.npz $W/k3.npz; PIC=$W/k3_pick.jpg $P $T/k1_notch.py $W/k3.npz
cd $J; $P color_r5b/tools/r5b_final.py $W/k3.npz $W/final_r8k.npz
BINS=1 $P $T/h3_proof.py $W/final_r8j.npz $W/final_r8k.npz > $W/proof_r8k.txt
B=-46,-20,-50,-24,110,138; $P $R/scripts/quick_render.py renders/r8k/face $W/final_r8k.npz --pal "$PAL" --size 1400x1400 --shot front:0:$B --shot R35:35:$B
# renders/r8k/notch_before_after.jpg = crops of renders/r8j | renders/r8k face_front / face_R35 round the notch (x3)
# tried and dropped: k2_notch_edge.py (edge_cut.cut_region round the notch, sigma .12): turned the V into a round bite (notch pixels 561 -> 851)
