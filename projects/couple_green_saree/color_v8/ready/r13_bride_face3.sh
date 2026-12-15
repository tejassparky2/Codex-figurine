#!/usr/bin/env bash
# r13 = r10 with face3 (hair-wall hairline + texture brows; owner OK 2026-12-15 "will fix it hand it is urgent": eye corners hand-painted by the owner).
# v8 bride CLEAN READY (coordinator 2026-12-14 18:05, owner: "perfect colored model with all edges smooth no jagged no color
# leaks"): final/bride_clean.npz = bride_cv1 colour-cleaned in ready/cleanb (clay_fix, halo fixes, island fixes,
# colour_cleanup specks, refine2 contour split) + the invisible earring stem fill (cleanb/ear_budget.py 0.15:0.12, seen
# change <= 0.1 mm2 per view in 13 views).  bride_ep's rising bars are NOT in it (rejected).  Same chain as
# r7_bride_strong.sh (turn 15, export --tilt -15, tilt_project Grandpa template + pauses from the new placement.json,
# infill 15 %, set_support, verify, check_ready), then the sliced fragile gate (head box vox 0.15 + whole body).
set -uo pipefail
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/JOB.yaml
C=projects/couple_green_saree/color_v8; R=$C/ready; S=$R/face3b/build; OUTP=$S/parts
T=projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf; OUT=projects/couple_green_saree/models/print_ready
TP=projects/family_70th_birthday/color/tools_ac/tilt_project.py; SS=projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py
NAME=CoupleGreenSaree-Bride-200mm-U1-v8-tilt15-FACE3-READY.3mf; SRC=${SRC:-bride_face3}
mkdir -p $S $OUTP
$PY -c "
import sys; sys.path.insert(0,'scripts')
import numpy as np; from group_orientation import turn
z=dict(np.load('$R/final/$SRC.npz')); V=turn(z['v'], 15); V[:,2]-=V[:,2].min(); z['v']=V
np.savez('$S/bride.npz', **z); print('bride turned 15')" || exit 1
$PY scripts/fig.py export $J $OUTP $S/bride.npz --tilt -15 --no-gate --prefix couple_green_saree-v8face3 || exit 1
M=$OUTP/couple_green_saree-v8face3-bride-U1.3mf
# keep the STRONG/FIT head layout (T3 green -> black at 153.50, T4 skin = the groom's T4); the instep skin made
# fig.py's planner put skin on T3 and green on T4 (same pause, other head)
$PY scripts/export_paint.py $S/bride.npz $M --palette '#EFC13A,#BB1D11,#00B51B,#E6BAA8' --to-slot 3,2,0,0,2,1 --tilt-x -15 --turn 0 --layer 0.16 --name couple_green_saree-v8face3-bride --finish-palette '#E6BAA8,#0E0E10,#FFFFFF,#EFC13A,#00B51B,#BB1D11' --intact --pause 153.5:3 --pause 171.43:1 --no-gate || exit 1
$PY scripts/verify_3mf.py $M
PA=$($PY -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$M.placement.json'))['pauses']))"); echo "bride pauses $PA (expected 153.50:3 171.43:1)"
$PY $TP $M $T $S/bride_tilt.3mf --tilt-x -15 --pause $PA --infill-density 15% || exit 1
$PY $SS $S/bride_tilt.3mf $OUT/$NAME || exit 1
$PY scripts/verify_3mf.py $OUT/$NAME
$PY scripts/check_ready.py $OUT/$NAME --expect $PA --out $S/slice_ready
$PY $R/head_box.py $OUT/$NAME $R/final/$SRC.npz bride 15 16 -1 > $S/head_box_bride.txt || exit 1
$PY $R/gate_ready_ref.py $OUT/$NAME $S/slice_ready || exit 1
$PY scripts/fragile_gate.py $OUT/$NAME -o $R/fg_face3_bride_head --gcode-dir $S/slice_ready --tilt-x -15 --vox 0.15 --box $(tail -1 $S/head_box_bride.txt) > $R/fg_face3_bride_head.log 2>&1
$PY scripts/fragile_gate.py $OUT/$NAME -o $R/fg_face3_bride_whole --gcode-dir $S/slice_ready --tilt-x -15 > $R/fg_face3_bride_whole.log 2>&1
echo BRIDE_FACE3_DONE
