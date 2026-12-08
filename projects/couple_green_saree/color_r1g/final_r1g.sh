#!/usr/bin/env bash
# r1g final (bride only; copy of color_r1e/final2_r1e.sh): c11_micro 3e-4 -> g11b_patch -> split_pinch ->
# drop_micro_bodies -> fig.py export (her -25) -> gate --slice (r1e declarations) -> verify_3mf -> c12-style hair_edge
# (via the gate) -> leaks/object_score check.  The groom 3MF is copied from parts_r1e unchanged (owner approved r1e).
# usage: bash final_r1g.sh BRIDE.npz
set -uo pipefail
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/JOB.yaml
C=projects/couple_green_saree/color_r1g; D=projects/couple_green_saree/color_r1d; C1=projects/couple_green_saree/color_r1c
OUT=projects/couple_green_saree/models/parts_r1g; FA=projects/family_70th_birthday/color/tools_ac
mkdir -p $C/work/final $OUT $C/check; rm -rf $OUT/*
for f in couple_green_saree-r1e-groom-U1.3mf couple_green_saree-r1e-groom-U1.3mf.placement.json couple_green_saree-r1e-groom.plan.json couple_green_saree-r1e-groom.print-notes.txt couple_green_saree-r1e-groom-U1_gate.json; do cp projects/couple_green_saree/models/parts_r1e/$f $OUT/; done
p=bride; src=$1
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
$PY scripts/fig.py export $J $OUT $C/work/final/bride.npz --tilt -25 --no-gate --prefix couple_green_saree-r1g
$PY scripts/f1/waitfor.py --ram 3 --orca > /dev/null
$PY scripts/fig.py gate $J $OUT/couple_green_saree-r1g-bride-U1.3mf --npz $C/work/final/bride.npz --slice --tilt -25 --autocheck-declared projects/couple_green_saree/color_r1f/declared_autocheck_bride.json --report $C/check/gate_bride.json
$PY scripts/verify_3mf.py $OUT/couple_green_saree-r1g-bride-U1.3mf
$PY scripts/verify_3mf.py $OUT/couple_green_saree-r1e-groom-U1.3mf
mkdir -p $C/check/final_bride
$PY scripts/f1/waitfor.py --ram 3 > /dev/null
$PY projects/couple_green_saree/color_r1/leaks.py $C/work/final/bride.npz -30 $C/check/final_bride 2>&1 | grep -v "Warning\|a = op"
$PY scripts/object_score.py summary $C/work/final/bride.npz --palette projects/couple_green_saree/color_r1c/work/palette.json --pairs --report $C/check/final_bride/summary.json 2>&1 | head -1
echo FINAL_R1G_DONE
