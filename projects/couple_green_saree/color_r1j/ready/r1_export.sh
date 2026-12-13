#!/usr/bin/env bash
# r1j READY step 1: same prep chain as color_r1e/final2_r1e.sh on the owner-OK'd r1j finals, then export at the
# planned tilts (groom -45, bride -25), verify, fragile check once (glasses, nath).
set -uo pipefail
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/JOB.yaml
C=projects/couple_green_saree/color_r1j; R=$C/ready; D=projects/couple_green_saree/color_r1d; C1=projects/couple_green_saree/color_r1c
OUT=projects/couple_green_saree/models/parts_r1j; FA=projects/family_70th_birthday/color/tools_ac
mkdir -p $R/final $OUT
for p in groom bride; do
  $PY -c "import numpy as np; z=np.load('$C/work/${p}_j2.npz'); np.savez('$R/final/${p}_in.npz', **{k:z[k] for k in ('v','f','l','cap')})"
  $PY $C1/c11_micro.py $R/final/${p}_in.npz $R/final/${p}_c11.npz 3e-4 || exit 1
  $PY $D/g11b_patch.py $R/final/${p}_c11.npz $R/final/$p.npz || exit 1
  $PY $FA/split_pinch.py $R/final/$p.npz || exit 1
  $PY $FA/drop_micro_bodies.py $R/final/$p.npz || exit 1
done
$PY scripts/fig.py export $J $OUT $R/final/groom.npz --tilt -45 --no-gate --prefix couple_green_saree-r1j
$PY scripts/fig.py export $J $OUT $R/final/bride.npz --tilt -25 --no-gate --prefix couple_green_saree-r1j
for p in groom bride; do $PY scripts/verify_3mf.py $OUT/couple_green_saree-r1j-$p-U1.3mf; done
$PY scripts/fragile_gate.py $R/final/groom.npz -o $R/fragile_groom_npz
$PY scripts/fragile_gate.py $R/final/bride.npz -o $R/fragile_bride_npz
echo EXPORT_DONE
