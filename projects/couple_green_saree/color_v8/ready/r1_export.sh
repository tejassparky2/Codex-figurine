#!/usr/bin/env bash
# v8 READY step 1 (owner 2026-12-14 "Make print ready i will fix rest"): r1j prep chain on the v8 parts (micro edges,
# 4-face edge patch, pinch split, micro bodies), bake the planned Z turn (p @ Rz, tilt_project convention), export at
# the planned tilt (groom turn -75 / tilt -45; bride turn +15 / tilt -15), verify, fragile check once.
set -uo pipefail
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/JOB.yaml
C=projects/couple_green_saree/color_v8; R=$C/ready; D=projects/couple_green_saree/color_r1d; C1=projects/couple_green_saree/color_r1c
OUT=projects/couple_green_saree/models/parts_v8; FA=projects/family_70th_birthday/color/tools_ac
mkdir -p $R/final $OUT
declare -A TURN=([groom]=-75 [bride]=15) TILT=([groom]=-45 [bride]=-15)
for p in groom bride; do
  $PY -c "import numpy as np; z=np.load('$C/parts/$p.npz'); np.savez('$R/final/${p}_in.npz', **{k:z[k] for k in ('v','f','l','cap')})"
  $PY $C1/c11_micro.py $R/final/${p}_in.npz $R/final/${p}_c11.npz 3e-4 || exit 1
  $PY $D/g11b_patch.py $R/final/${p}_c11.npz $R/final/${p}_up.npz || exit 1
  $PY $FA/split_pinch.py $R/final/${p}_up.npz || exit 1
  $PY $FA/drop_micro_bodies.py $R/final/${p}_up.npz || exit 1
  $PY -c "
import sys; sys.path.insert(0,'scripts')
import numpy as np; from group_orientation import turn
z=dict(np.load('$R/final/${p}_up.npz')); V=turn(z['v'], ${TURN[$p]}); V[:,2]-=V[:,2].min(); z['v']=V
np.savez('$R/final/$p.npz', **z); print('$p turned', ${TURN[$p]}, V.max(0)-V.min(0))" || exit 1
  $PY scripts/fig.py export $J $OUT $R/final/$p.npz --tilt ${TILT[$p]} --no-gate --prefix couple_green_saree-v8 || exit 1
  $PY scripts/verify_3mf.py $OUT/couple_green_saree-v8-$p-U1.3mf
  cat $OUT/couple_green_saree-v8-$p-U1.3mf.placement.json; echo
done
$PY scripts/fragile_gate.py $R/final/groom.npz -o $R/fragile_groom_npz
$PY scripts/fragile_gate.py $R/final/bride.npz -o $R/fragile_bride_npz
echo EXPORT_DONE
