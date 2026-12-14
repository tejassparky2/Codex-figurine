#!/usr/bin/env bash
# v8 bride STRONG READY (coordinator 2026-12-14 17:00, owner option (b)): final/bride_es.npz (SRC=bride_es) = bride_cv1 + a round gold
# rod r 0.80 mm (2.0 mm2) through each earring stem (ear_stem.py; stems 0.48 / 0.34 -> 2.08 / 2.07 mm2), nothing else.
# Same chain as r4_bride_fit.sh (turn 15, export --tilt -15, tilt_project Grandpa template + pauses from the new
# placement.json, infill 15 %, set_support, verify, check_ready), NEW names; then the sliced fragile gate on the
# check_ready slice (head box vox 0.15 + whole body).  The pallu is not touched.
# 17:33 v3 (level bars made a support pocket: 16/2 trapped touches): SRC=bride_ep = bride_cv1 + strong_e/deepen_stem.py on each
# stem along --dir 0 0.94 0.34 (back + 20 deg up = rising 5.5 deg in the -15 print), --open-mm 0.45 (earR x 7.7-8.9 z 166.2-168.15
# depth 4.0 max-thick 3.0; earL x 25.6-26.8 z 166.0-167.95 depth 3.6 max-thick 3.0): yaw-0 gold +0.034/+0.021, stem >= 2.14 / 2.81.
set -uo pipefail
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/JOB.yaml
C=projects/couple_green_saree/color_v8; R=$C/ready; S=$R/strong_b; OUTP=$S/parts
T=projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf; OUT=projects/couple_green_saree/models/print_ready
TP=projects/family_70th_birthday/color/tools_ac/tilt_project.py; SS=projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py
NAME=CoupleGreenSaree-Bride-200mm-U1-v8-tilt15-STRONG-READY.3mf
mkdir -p $S $OUTP
$PY -c "
import sys; sys.path.insert(0,'scripts')
import numpy as np; from group_orientation import turn
z=dict(np.load('$R/final/${SRC:-bride_es}.npz')); V=turn(z['v'], 15); V[:,2]-=V[:,2].min(); z['v']=V
np.savez('$S/bride.npz', **z); print('bride turned 15')" || exit 1
$PY scripts/fig.py export $J $OUTP $S/bride.npz --tilt -15 --no-gate --prefix couple_green_saree-v8strong || exit 1
M=$OUTP/couple_green_saree-v8strong-bride-U1.3mf; $PY scripts/verify_3mf.py $M
PA=$($PY -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$M.placement.json'))['pauses']))"); echo "bride pauses $PA (expected 153.50:3 171.43:1)"
$PY $TP $M $T $S/bride_tilt.3mf --tilt-x -15 --pause $PA --infill-density 15% || exit 1
$PY $SS $S/bride_tilt.3mf $OUT/$NAME || exit 1
$PY scripts/verify_3mf.py $OUT/$NAME
$PY scripts/check_ready.py $OUT/$NAME --expect $PA --out $S/slice_ready
$PY $R/head_box.py $OUT/$NAME $R/final/${SRC:-bride_es}.npz bride 15 16 -1 > $S/head_box_bride.txt || exit 1
$PY $R/gate_ready_ref.py $OUT/$NAME $S/slice_ready || exit 1
$PY scripts/fragile_gate.py $OUT/$NAME -o $R/fg_strongB_bride_head --gcode-dir $S/slice_ready --tilt-x -15 --vox 0.15 --box $(tail -1 $S/head_box_bride.txt) > $R/fg_strongB_bride_head.log 2>&1
$PY scripts/fragile_gate.py $OUT/$NAME -o $R/fg_strongB_bride_whole --gcode-dir $S/slice_ready --tilt-x -15 > $R/fg_strongB_bride_whole.log 2>&1
echo BRIDE_STRONG_DONE
