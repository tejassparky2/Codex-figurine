#!/usr/bin/env bash
# r1b final: export the despeckled parts (fixed/*.npz), then ONE gate --slice + verify_3mf on both.
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/JOB.yaml
C=projects/couple_green_saree/color_r1; OUT=projects/couple_green_saree/models/parts_r1
T0=$(date +%s)
$PY scripts/f1/waitfor.py --ram 3
$PY scripts/fig.py export $J $OUT $C/fixed/groom.npz --tilt -45 --no-gate --prefix couple_green_saree-r1
$PY scripts/fig.py export $J $OUT $C/fixed/bride.npz --tilt -25 --no-gate --prefix couple_green_saree-r1
T1=$(date +%s); echo "EXPORT_S $((T1-T0))"
$PY scripts/f1/waitfor.py --ram 3 --orca
$PY scripts/fig.py gate $J $OUT/couple_green_saree-r1-groom-U1.3mf --npz $C/fixed/groom.npz --slice --tilt -45 --report $C/check_r1b/gate_groom.json
$PY scripts/fig.py gate $J $OUT/couple_green_saree-r1-bride-U1.3mf --npz $C/fixed/bride.npz --slice --tilt -25 --report $C/check_r1b/gate_bride.json
T2=$(date +%s); echo "GATE_S $((T2-T1))"
for p in groom bride; do $PY scripts/verify_3mf.py $OUT/couple_green_saree-r1-$p-U1.3mf; done
echo "VERIFY_S $(( $(date +%s)-T2 ))"; echo FINAL_DONE
