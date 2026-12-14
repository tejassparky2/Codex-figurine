#!/usr/bin/env bash
# v8 STRONG-D groom READY (coordinator 2026-12-14 17:00: A2 showed black wedges inside his lenses at yaw -55 and from
# below): glasses/g_D.npz = deepen_frame along the LEVEL front (g_deepA) + fuse_r1b ARM joins only (GMAX_RIM=0
# GMAX_LOW=0 GMAX_UP=0, TFMAX 3.5, INSET 0.15, GMAX_ARM 5, ARM_MIN 2.2): no rim-to-cheek joins.  Same chain as
# r5_strong.sh: turn -75, export --tilt -45, tilt_project (Grandpa) + pauses from the new placement.json, infill 15 %,
# set_support, block_lens_supports, verify_3mf, check_ready; then the sliced fragile gate on the check_ready slice.
set -uo pipefail
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/JOB.yaml
C=projects/couple_green_saree/color_v8; R=$C/ready; S=$R/strong_d; OUTP=$S/parts
T=projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf; OUT=projects/couple_green_saree/models/print_ready
TP=projects/family_70th_birthday/color/tools_ac/tilt_project.py; SS=projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py
NAME=CoupleGreenSaree-Groom-200mm-U1-v8-tilt45-STRONG-D-READY.3mf
mkdir -p $S $OUTP
STEP=${1:-all}
if [[ $STEP == all || $STEP == a ]]; then
  $PY -c "
import sys; sys.path.insert(0,'scripts')
import numpy as np; from group_orientation import turn
z=dict(np.load('$R/glasses/g_D.npz')); V=turn(z['v'], -75); V[:,2]-=V[:,2].min(); z['v']=V
np.savez('$S/groom.npz', **z); print('groom turned -75')" || exit 1
  $PY scripts/fig.py export $J $OUTP $S/groom.npz --tilt -45 --no-gate --prefix couple_green_saree-v8strongd || exit 1
  M=$OUTP/couple_green_saree-v8strongd-groom-U1.3mf; $PY scripts/verify_3mf.py $M
  PA=$($PY -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$M.placement.json'))['pauses']))"); echo "groom pauses $PA"; echo "$PA" > $S/pauses.txt
  $PY $TP $M $T $S/groom_tilt.3mf --tilt-x -45 --pause $PA --infill-density 15% || exit 1
  $PY $SS $S/groom_tilt.3mf $S/groom_ss.3mf || exit 1
  $PY $R/strong_lens_box.py $R/glasses/g_D.npz $S/groom.npz $S/groom_ss.3mf > $S/lens_box.txt || exit 1; cat $S/lens_box.txt
  echo STEP_A_DONE
fi
if [[ $STEP == all || $STEP == b ]]; then
  BOX=$(cat $S/lens_box.txt); PA=$(cat $S/pauses.txt)
  $PY projects/family_70th_birthday/color/tools_ac/block_lens_supports.py $S/groom_ss.3mf $OUT/$NAME --box $BOX || exit 1
  $PY scripts/verify_3mf.py $OUT/$NAME
  $PY scripts/check_ready.py $OUT/$NAME --expect $PA --out $S/slice_ready
  echo STEP_B_DONE
fi
if [[ $STEP == all || $STEP == c ]]; then
  G=$OUT/$NAME
  $PY $R/head_box.py $G $R/glasses/g_D.npz groom -75 16 -1 > $S/head_box_groom.txt || exit 1
  $PY $R/gate_ready_ref.py $G $S/slice_ready || exit 1
  $PY scripts/fragile_gate.py $G -o $R/fg_strongD_groom_head --gcode-dir $S/slice_ready --tilt-x -45 --vox 0.15 --box $(tail -1 $S/head_box_groom.txt) --frame-labels 2 > $R/fg_strongD_groom_head.log 2>&1
  $PY scripts/fragile_gate.py $G -o $R/fg_strongD_groom_whole --gcode-dir $S/slice_ready --tilt-x -45 --frame-labels 2 > $R/fg_strongD_groom_whole.log 2>&1
  echo STEP_C_DONE
fi
