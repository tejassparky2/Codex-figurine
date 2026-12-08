#!/usr/bin/env bash
# r1e final (copy of color_r1d/final2_r1d.sh, outputs to color_r1e + models/parts_r1e)
# r1d final v2: per part c11_micro 3e-4 -> g11b_patch (weld every vertex pair < 3e-4 mm, the gate's 1e-4 rounding
# cell can never merge two vertices; local re-fill of 4-face edges) -> split_pinch -> drop_micro_bodies -> fig.py export
# (him -45, her -25) -> gate --slice (r1d declarations) -> verify_3mf -> c12_hair -> fragile (groom).
# usage: bash final2_r1d.sh GROOM.npz BRIDE.npz
set -uo pipefail
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/JOB.yaml
C=projects/couple_green_saree/color_r1e; D=projects/couple_green_saree/color_r1d; C1=projects/couple_green_saree/color_r1c
OUT=projects/couple_green_saree/models/parts_r1e; FA=projects/family_70th_birthday/color/tools_ac
mkdir -p $C/work/final $OUT $C/check; rm -rf $OUT/*
for pair in "groom:$1" "bride:$2"; do p=${pair%%:*}; src=${pair#*:}
  $PY scripts/f1/waitfor.py --ram 3 > /dev/null
  $PY $C1/c11_micro.py $src $C/work/final/${p}_c11.npz 3e-4 || exit 1
  $PY $D/g11b_patch.py $C/work/final/${p}_c11.npz $C/work/final/$p.npz || exit 1
  $PY $FA/split_pinch.py $C/work/final/$p.npz || exit 1
  $PY $FA/drop_micro_bodies.py $C/work/final/$p.npz || exit 1
  $PY -c "
import numpy as np, sys; sys.path.insert(0, 'scripts'); sys.path.insert(0, 'projects/couple_gown_sherwani/color_r6'); import r6
from meshops import slicer_weld
z = np.load('$C/work/final/$p.npz'); V = z['v'].astype(float); F = z['f'].astype(np.int64)
inv, deg = slicer_weld(V, F); Fw = inv[F[~deg]]; e = np.sort(np.concatenate([Fw[:, [0, 1]], Fw[:, [1, 2]], Fw[:, [2, 0]]]), 1); _, c = np.unique(e, axis=0, return_counts=True)
A = r6.normals(V, F)[1]
print('$p final', len(F), 'faces, edges (open, nonmanifold)', r6.edge_stats(F), 'weld: degenerate', int(deg.sum()), 'nm', int((c != 2).sum()), 'mm2 per colour', np.round(np.bincount(z['l'], A, 6), 2).tolist())"
done
$PY scripts/fig.py export $J $OUT $C/work/final/groom.npz --tilt -45 --no-gate --prefix couple_green_saree-r1e
$PY scripts/fig.py export $J $OUT $C/work/final/bride.npz --tilt -25 --no-gate --prefix couple_green_saree-r1e
$PY scripts/f1/waitfor.py --ram 3 --orca > /dev/null
$PY scripts/fig.py gate $J $OUT/couple_green_saree-r1e-groom-U1.3mf --npz $C/work/final/groom.npz --slice --tilt -45 --autocheck-declared $C/declared_autocheck_groom.json --report $C/check/gate_groom.json
$PY scripts/fig.py gate $J $OUT/couple_green_saree-r1e-bride-U1.3mf --npz $C/work/final/bride.npz --slice --tilt -25 --autocheck-declared $C/declared_autocheck_bride.json --report $C/check/gate_bride.json
for p in groom bride; do $PY scripts/verify_3mf.py $OUT/couple_green_saree-r1e-$p-U1.3mf; done
$PY $C1/c12_hair.py $C/work/final/groom.npz projects/couple_green_saree/color_r1/fixed/groom.npz $C/check/hair_groom.json
$PY scripts/f1/waitfor.py --ram 3 --orca > /dev/null
$PY scripts/fragile_gate.py $OUT/couple_green_saree-r1e-groom-U1.3mf -o $C/check/fragile_groom --slice --tilt-x 0
$PY scripts/fragile_gate.py $C/work/final/groom.npz -o $C/check/fragile_groom_npz
for p in groom bride; do bash $C/check_r1e.sh final_$p $C/work/final/$p.npz $( [ $p = groom ] && echo -75 || echo -30 ); done
echo FINAL2_DONE
