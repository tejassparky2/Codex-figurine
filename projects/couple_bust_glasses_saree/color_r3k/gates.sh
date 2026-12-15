#!/usr/bin/env bash
# r3k gates: bride eye_opening (with the sculpted iris disc check) + face_gate + clay_check; groom eye_opening (report only, unchanged)
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; K=$J/color_r3k; W=$K/work; FR=$J/color_r1/work/frames.json
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,brown=#8D4931,purple=#854C83,orange=#D67842,gold=#EFC13A,red=#BB1D11"
HEX="#E6BAA8,#0E0E10,#FFFFFF,#8D4931,#854C83,#D67842,#EFC13A,#BB1D11"
"$PY" scripts/eye_opening.py $K/parts/bride.npz $FR bride --out $W/eye_b_r3k --check > $W/eye_b_r3k.log 2>&1; echo "exit=$?" >> $W/eye_b_r3k.log
"$PY" scripts/eye_opening.py $J/color_r3i/parts/bride.npz $FR bride --out $W/eye_b_r3i --check > $W/eye_b_r3i.log 2>&1; echo "exit=$?" >> $W/eye_b_r3i.log
"$PY" scripts/eye_opening.py $J/color_r3i/parts/groom.npz $FR groom --exclude $W/glasses_g_r3i.npy --out $W/eye_g_r3i --check > $W/eye_g_r3i.log 2>&1; echo "exit=$?" >> $W/eye_g_r3i.log
"$PY" -c "
import numpy as np; from scipy.spatial import cKDTree
w=np.load('$J/color_r1/work/bust_r1.npz'); b=dict(np.load('$K/parts/bride.npz')); _,j=cKDTree(w['v'][w['f']].mean(1)).query(b['v'][b['f']].mean(1), workers=-1); b['frgb']=w['frgb'][j]; np.savez('$W/b_tex.npz', **b)"
"$PY" scripts/qa/face_gate.py $W/b_tex.npz --palette "$PAL" --out $W/face_gate_b.json > $W/face_gate_b.log 2>&1
"$PY" scripts/clay_check.py $K/parts/bride.npz $W/clay_b --palette "$HEX" > $W/clay_b.log 2>&1
echo GATES_DONE > $W/gates.done
