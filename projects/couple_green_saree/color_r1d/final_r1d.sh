#!/usr/bin/env bash
# r1d final (r1c final_r1c.sh chain): per part c11_micro 3e-4 + split_pinch + drop_micro_bodies -> fig.py export
# (him -45, her -25; turn baked in) -> fig.py gate --slice with the r1d autocheck declarations -> verify_3mf
# -> hair_edge (groom via c12_hair, explicit head frame) -> fragile (groom, sliced at -45).
# usage: bash final_r1d.sh GROOM.npz BRIDE.npz
set -uo pipefail
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/JOB.yaml
C=projects/couple_green_saree/color_r1d; C1=projects/couple_green_saree/color_r1c
OUT=projects/couple_green_saree/models/parts_r1d; FA=projects/family_70th_birthday/color/tools_ac
mkdir -p $C/work/final $OUT $C/check
T0=$(date +%s)
for pair in "groom:$1" "bride:$2"; do p=${pair%%:*}; src=${pair#*:}
  $PY scripts/f1/waitfor.py --ram 3 > /dev/null
  $PY $C1/c11_micro.py $src $C/work/final/$p.npz 3e-4 || exit 1
  $PY $FA/split_pinch.py $C/work/final/$p.npz || exit 1
  $PY $FA/drop_micro_bodies.py $C/work/final/$p.npz || exit 1
  $PY -c "import numpy as np, sys; sys.path.insert(0, 'projects/couple_gown_sherwani/color_r6'); import r6; z = np.load('$C/work/final/$p.npz'); A = r6.normals(z['v'].astype(float), z['f'].astype(np.int64))[1]; print('$p final', len(z['f']), 'faces, edges (open, nonmanifold)', r6.edge_stats(z['f'].astype(np.int64)), 'mm2 per colour', np.round(np.bincount(z['l'], A, 6), 2).tolist())"
done
T1=$(date +%s); echo "PREP_S $((T1-T0))"
$PY scripts/fig.py export $J $OUT $C/work/final/groom.npz --tilt -45 --no-gate --prefix couple_green_saree-r1d
$PY scripts/fig.py export $J $OUT $C/work/final/bride.npz --tilt -25 --no-gate --prefix couple_green_saree-r1d
T2=$(date +%s); echo "EXPORT_S $((T2-T1))"
$PY scripts/f1/waitfor.py --ram 3 --orca > /dev/null
$PY scripts/fig.py gate $J $OUT/couple_green_saree-r1d-groom-U1.3mf --npz $C/work/final/groom.npz --slice --tilt -45 --autocheck-declared $C/declared_autocheck_groom.json --report $C/check/gate_groom.json
$PY scripts/fig.py gate $J $OUT/couple_green_saree-r1d-bride-U1.3mf --npz $C/work/final/bride.npz --slice --tilt -25 --autocheck-declared $C/declared_autocheck_bride.json --report $C/check/gate_bride.json
T3=$(date +%s); echo "GATE_S $((T3-T2))"
for p in groom bride; do $PY scripts/verify_3mf.py $OUT/couple_green_saree-r1d-$p-U1.3mf; done
$PY $C1/c12_hair.py $C/work/final/groom.npz projects/couple_green_saree/color_r1/fixed/groom.npz $C/check/hair_groom.json
$PY scripts/f1/waitfor.py --ram 3 --orca > /dev/null
$PY scripts/fragile_gate.py $OUT/couple_green_saree-r1d-groom-U1.3mf -o $C/check/fragile_groom --slice --tilt-x 0
$PY scripts/fragile_gate.py $C1/work/final/groom.npz -o $C/check/fragile_groom_r1c_npz
$PY scripts/fragile_gate.py $C/work/final/groom.npz -o $C/check/fragile_groom_npz
echo "ALL_S $(( $(date +%s)-T0 ))"; echo FINAL_DONE
