#!/usr/bin/env bash
# r1c final: per part  MICRO 0.0003 (color_r1/s7_microedge.py) + split_pinch + drop_micro_bodies (PROVEN C10 / LESSONS
# Top-15 #11) -> export (compact_paint not used: it needs a 'parent' id per face, these parts carry 'src') -> export (him -45, her -25,
# the turn is already baked into the part) -> ONE gate --slice per part with the r1c autocheck declarations -> verify_3mf.
# usage: bash final_r1c.sh GROOM.npz BRIDE.npz      (from anywhere; writes work/final/ and models/parts_r1c/)
set -uo pipefail
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/JOB.yaml
C=projects/couple_green_saree/color_r1c; OUT=projects/couple_green_saree/models/parts_r1c; FA=projects/family_70th_birthday/color/tools_ac
mkdir -p $C/work/final $OUT
T0=$(date +%s)
for pair in "groom:$1" "bride:$2"; do p=${pair%%:*}; src=${pair#*:}
  $PY scripts/f1/waitfor.py --ram 3 > /dev/null
  # c11_micro = s7_microedge (MICRO 0.0003) that skips the few collapses which would break the manifold
  $PY $C/c11_micro.py $src $C/work/final/$p.npz 3e-4 || exit 1
  $PY $FA/split_pinch.py $C/work/final/$p.npz || exit 1
  $PY $FA/drop_micro_bodies.py $C/work/final/$p.npz || exit 1
  $PY -c "import numpy as np, sys; sys.path.insert(0, 'projects/couple_gown_sherwani/color_r6'); import r6; z = np.load('$C/work/final/$p.npz'); A = r6.normals(z['v'].astype(float), z['f'].astype(np.int64))[1]; print('$p final', len(z['f']), 'faces, edges (open, nonmanifold)', r6.edge_stats(z['f'].astype(np.int64)), 'mm2 per colour', np.round(np.bincount(z['l'], A, 6), 2).tolist())"
done
T1=$(date +%s); echo "PREP_S $((T1-T0))"
$PY scripts/fig.py export $J $OUT $C/work/final/groom.npz --tilt -45 --no-gate --prefix couple_green_saree-r1c
$PY scripts/fig.py export $J $OUT $C/work/final/bride.npz --tilt -25 --no-gate --prefix couple_green_saree-r1c
T2=$(date +%s); echo "EXPORT_S $((T2-T1))"
$PY scripts/f1/waitfor.py --ram 3 --orca > /dev/null
$PY scripts/fig.py gate $J $OUT/couple_green_saree-r1c-groom-U1.3mf --npz $C/work/final/groom.npz --slice --tilt -45 --autocheck-declared $C/declared_autocheck_groom.json --report $C/check/gate_groom.json
$PY scripts/fig.py gate $J $OUT/couple_green_saree-r1c-bride-U1.3mf --npz $C/work/final/bride.npz --slice --tilt -25 --autocheck-declared $C/declared_autocheck_bride.json --report $C/check/gate_bride.json
T3=$(date +%s); echo "GATE_S $((T3-T2))"
for p in groom bride; do $PY scripts/verify_3mf.py $OUT/couple_green_saree-r1c-$p-U1.3mf; done
echo "VERIFY_S $(( $(date +%s)-T3 ))"; echo FINAL_DONE
