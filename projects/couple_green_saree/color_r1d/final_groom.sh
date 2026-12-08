#!/usr/bin/env bash
# r1d groom re-export after G11 (weld 3e-4 + local patch of the 4-face edges; work/final/groom.npz already holds it):
# export -45 -> gate --slice (r1d declarations) -> verify_3mf -> c12_hair -> fragile (3MF sliced + npz)
set -uo pipefail
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/JOB.yaml
C=projects/couple_green_saree/color_r1d; C1=projects/couple_green_saree/color_r1c; OUT=projects/couple_green_saree/models/parts_r1d
rm -rf $OUT/couple_green_saree-r1d-groom*
$PY scripts/f1/waitfor.py --ram 3 > /dev/null
$PY scripts/fig.py export $J $OUT $C/work/final/groom.npz --tilt -45 --no-gate --prefix couple_green_saree-r1d
$PY scripts/f1/waitfor.py --ram 3 --orca > /dev/null
$PY scripts/fig.py gate $J $OUT/couple_green_saree-r1d-groom-U1.3mf --npz $C/work/final/groom.npz --slice --tilt -45 --autocheck-declared $C/declared_autocheck_groom.json --report $C/check/gate_groom.json
$PY scripts/verify_3mf.py $OUT/couple_green_saree-r1d-groom-U1.3mf
$PY $C1/c12_hair.py $C/work/final/groom.npz projects/couple_green_saree/color_r1/fixed/groom.npz $C/check/hair_groom.json
$PY scripts/f1/waitfor.py --ram 3 --orca > /dev/null
$PY scripts/fragile_gate.py $OUT/couple_green_saree-r1d-groom-U1.3mf -o $C/check/fragile_groom --slice --tilt-x 0
$PY scripts/fragile_gate.py $C/work/final/groom.npz -o $C/check/fragile_groom_npz
echo FINAL_GROOM_DONE
