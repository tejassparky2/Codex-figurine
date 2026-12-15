#!/usr/bin/env bash
# r3c eye gates: face_gate (eye rows) on both parts (texture landmarks from bust_r1 frgb)
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3c; W=$C/work
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,brown=#8D4931,purple=#854C83,orange=#D67842,gold=#EFC13A,red=#BB1D11"
"$PY" -c "
import numpy as np; from scipy.spatial import cKDTree
w=np.load('$J/color_r1/work/bust_r1.npz'); fr=w['frgb']
g=dict(np.load('$C/parts/groom.npz')); g['frgb']=fr[g['src']]; np.savez('$W/g_tex.npz', **g)
b=dict(np.load('$C/parts/bride.npz')); _,j=cKDTree(w['v'][w['f']].mean(1)).query(b['v'][b['f']].mean(1), workers=-1); b['frgb']=fr[j]; np.savez('$W/b_tex.npz', **b)"
"$PY" scripts/qa/face_gate.py $W/g_tex.npz --palette "$PAL" --out $W/face_gate_g.json > $W/face_gate_g.log 2>&1 &
"$PY" scripts/qa/face_gate.py $W/b_tex.npz --palette "$PAL" --out $W/face_gate_b.json > $W/face_gate_b.log 2>&1 &
wait; echo GATES_DONE > $W/gates.done
