#!/bin/bash
# r8f (2026-12-21) from final_r8e.  Owner: "Clearly visible uncolored edges jagged lines why are you not catching it" (circles 1-5).
# NOTE: the --fix-only numbers are the bare_edge row numbers of THAT mesh (listed in color_r8/REPORT.md, round r8f); re-list before re-running.
set -e
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; R=C:/Users/tejas/Documents/figurines; J=$R/projects/scarf_lady_labrador; T=$J/color_r8/tools; W=$J/color_r8/work; D=$J/color_r8/look/disc_r8d_f0.5/disc.json
PAL="#E6BAA8,#1C1C20,#F4F4F2,#01387B,#FFCC33,#8C979D,#D7CAAB,#F1B3C0"; NM=skin,black,white,blue,yellow,grey,cream,pink; ZF=--zone=-46,-20,-50,-26,112,138
cd $J
MODE=ws DEPTH=0.45 $P $T/t20_brows.py $W/final_r8e.npz $W/u3.npz $W/brow_dbg.jpg 0.9; $P color_r5b/tools/r5b_final.py $W/u3.npz $W/u3f.npz   # brows = whole pad (crease watershed)
$P $R/scripts/qa/bare_edge.py $W/u3f.npz $W/be_v1fix.json $ZF --names $NM --palette "$PAL" --top 60 --fix $W/v1.npz --fix-only 1,2,3,4,5,6,8,10,11,13,14,15; $P color_r5b/tools/r5b_final.py $W/v1.npz $W/v1f.npz
$P $R/scripts/qa/bare_edge.py $W/v1f.npz $W/be_v2fix.json $ZF --names $NM --palette "$PAL" --top 60 --fix $W/v2.npz --fix-only 1,3,6;   $P color_r5b/tools/r5b_final.py $W/v2.npz $W/v2f.npz
(cd color_r5/tools && $P r5_bsmooth.py $W/v2f.npz $W/v4b.npz --sig .2)                                                               # csmooth on both brow outlines
# v4c = v4b with the 8 csmooth faces of the spike on her right brow top (a -5.0, b 3.5) back to skin (inline script, REPORT r8f F3)
EYE=r TIP=0 NUB=0.45 NUB_OUT=0.06 DISC=$D $P $T/t18_inner.py $W/v4c.npz $W/v9.npz 0.01; $P color_r5b/tools/r5b_final.py $W/v9.npz $W/v9f_pre_islands.npz
$P color_r7/tools/islands.py $W/v9f_pre_islands.npz -44,-20,-46,-30,121,131 0.06 --fix $W/w1.npz; $P color_r5b/tools/r5b_final.py $W/w1.npz $W/w1f.npz
ENDS=0.8 $P $T/t22_browlow.py $W/final_r8e.npz $W/w1f.npz $W/w5.npz 0.0                                                  # brow lower edge back to r8e (clean from below), inner ends kept
$P color_r7/tools/islands.py $W/w5.npz -44,-20,-46,-30,121,131 0.06 --fix $W/w5i.npz; $P color_r5b/tools/r5b_final.py $W/w5i.npz $W/final_r8f.npz
# trials kept: u1 (relief pad, too big), u2 (r5_brows rerun: broke the brows), u4..u6 (bare_edge fixes that blackened the inner corners), v3 (lash thinned to p05 0.08),
# v6f_dropped (outer white of her left eye lost), x1 (DEPTH .15), v8 (spike remover cut the brow), w2/w3 (underside rules: jagged), v5f/w1f/w4f/v9f trial finals
