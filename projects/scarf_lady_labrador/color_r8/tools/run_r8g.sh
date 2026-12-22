#!/bin/bash
# r8g (2026-12-21) from final_r8f: hairline on the strands' outer edge + the raised skin lash clay on the upper lids smoothed.
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r8/tools; W=$J/color_r8/work; D=$J/color_r8/look/disc_r8d_f0.5/disc.json
PAL="#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0"; NM=skin,black,white,blue,yellow,grey,cream,pink
cd $J
SMOOTH=0.22 BAND=1.0 DEPTH=0.4 $P $T/t23_hairline.py $W/final_r8f.npz $W/g4.npz $W/hl_dbg4.jpg -14 15 3.5 13; $P color_r5b/tools/r5b_final.py $W/g4.npz $W/g4f.npz   # hairline watershed
UPPER=1 FIXBLACK=1 DISC=$D $P $T/t12_rim.py $W/g4f.npz $W/e4.npz 1.1 0.05; $P $T/t15_unx.py $W/g4f.npz $W/e4.npz $W/e4u.npz; $P color_r5b/tools/r5b_final.py $W/e4u.npz $W/e4f.npz      # her right upper lid
ONLY=r UPPER=1 UPGEOM=1 FIXBLACK=1 DISC=$D $P $T/t12_rim.py $W/e4f.npz $W/e5.npz 1.1 0.05; $P $T/t15_unx.py $W/e4f.npz $W/e5.npz $W/e5u.npz; $P color_r5b/tools/r5b_final.py $W/e5u.npz $W/e5f.npz   # her left upper lid
ONLY=r DISC=$D BACKM=0.2 FRONT=1 $P $T/t8_membrane.py $W/e5f.npz $W/e6.npz 0.8 3 1.8; $P $T/t15_unx.py $W/e5f.npz $W/e6.npz $W/e6u.npz; $P color_r5b/tools/r5b_final.py $W/e6u.npz $W/e6f.npz   # knob past her left corner
$P $R/scripts/qa/bare_edge.py $W/e6f.npz $W/be_gfix1.json --zone=-46,-16,-50,-28,130,139 --names $NM --palette "$PAL" --top 40 --fix $W/h1.npz
$P $R/scripts/qa/bare_edge.py $W/h1.npz $W/be_gfix2.json --zone=-22,-14,-42,-24,124,133 --names $NM --palette "$PAL" --top 40 --fix $W/h2.npz; $P color_r5b/tools/r5b_final.py $W/h2.npz $W/h2f.npz
$P $R/scripts/qa/bare_edge.py $W/h2f.npz $W/be_gfix3.json --zone=-46,-16,-50,-28,130,139 --names $NM --palette "$PAL" --top 40 --fix $W/h3.npz
$P $R/scripts/qa/bare_edge.py $W/h3.npz $W/be_gfix4.json --zone=-22,-14,-42,-24,124,133 --names $NM --palette "$PAL" --top 40 --fix $W/h4.npz; $P color_r5b/tools/r5b_final.py $W/h4.npz $W/h4f.npz
SMOOTH=0.22 BAND=1.2 DEPTH=0.9 $P $T/t23_hairline.py $W/h4f.npz $W/k1.npz $W/hl_dbg_k1.jpg -14 15 6.5 13; $P color_r5b/tools/r5b_final.py $W/k1.npz $W/k1f.npz   # deeper pass (chip under a lock)
$P color_r7/tools/islands.py $W/k1f.npz -46,-16,-50,-24,126,139 0.6 --fix $W/k2.npz
$P $R/scripts/auto/edge_cut.py $W/k2.npz $W/k3.npz --zone=-46,-16,-50,-24,129.8,139 --sigma 0.4 --drift 0.4 --band 0.8 --pairs skin:black --palette "skin=#E6BAA8,black=#1C1C20,white=#F4F4F2,blue=#01387B,yellow=#FFCC33,grey=#8C979D,cream=#D7CAAB,pink=#F1B3C0" --no-protect; $P color_r5b/tools/r5b_final.py $W/k3.npz $W/k3f.npz
$P $R/scripts/qa/bare_edge.py $W/k3f.npz $W/be_k4fix.json --zone=-46,-16,-50,-28,130,139 --names $NM --palette "$PAL" --top 40 --fix $W/k4.npz; $P color_r5b/tools/r5b_final.py $W/k4.npz $W/final_r8g.npz
# NOTE: the hairline chain above was run in that order on 2026-12-21 (g4f -> e4f..e6f -> h1..h4f -> k1..k4f = final_r8g). Kept trials: g1..g3 (edge_cut only), e1..e3 (thin-blade membrane: lash band edge got jagged), k5 (smoother top: opened a gap), h4f.
