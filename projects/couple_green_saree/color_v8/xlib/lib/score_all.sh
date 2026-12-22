#!/bin/bash
# core scores for every method output (two workers in parallel: groom list / bride list)
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
X=projects/couple_green_saree/color_v8x
SPECS="base:$X/base/WHO.npz m1:$X/m1_ridge/WHO.npz m2:$X/m2_hairheight/WHO.npz m2_local:$X/m2_hairheight/WHO_local.npz m3:$X/m3_diffrender/WHO.npz m4:$X/m4_facefit/WHO.npz m5:$X/m5_geodesic/WHO.npz m7:$X/m7_sdf/WHO.npz m8:$X/m8_gate/WHO.npz m9:$X/m9_curvenet/WHO.npz m10:$X/m10_harmonic/WHO.npz m11:$X/m11_logmap/WHO.npz m7_on_m8:$X/m7_sdf/WHO_on_m8.npz hybA_m7m9lash:$X/hybrid/WHO_A.npz hybB_m8m9lash:$X/hybrid/WHO_B.npz"
run() { w=$1; for spec in $SPECS; do m=${spec%%:*}; p=${spec#*:}; f=${p//WHO/$w}; [ -f "$f" ] || continue
  $PY $X/lib/score.py $m $w $f --no-saw --no-hair 2>&1 | grep "^{" | cut -c1-300 | sed "s/^/$m $w /"; done; }
# build the art cache once per head first
$PY $X/lib/score.py base groom $X/base/groom.npz --no-saw --no-hair > /dev/null 2>&1
$PY $X/lib/score.py base bride $X/base/bride.npz --no-saw --no-hair > /dev/null 2>&1
run groom > $X/scores/score_all_groom.log 2>&1 &
run bride > $X/scores/score_all_bride.log 2>&1 &
wait
