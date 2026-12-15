#!/usr/bin/env bash
# r3j gates on the bride (the groom is the r3i file): face_gate + eye_opening --check + clay_check; compare with color_r3i/work/{face_gate_b.json,clay_b.log,eye_open_b.log}
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3j; W=$C/work; FR=$J/color_r1/work/frames.json
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,brown=#8D4931,purple=#854C83,orange=#D67842,gold=#EFC13A,red=#BB1D11"
HEX="#E6BAA8,#0E0E10,#FFFFFF,#8D4931,#854C83,#D67842,#EFC13A,#BB1D11"
"$PY" -c "
import numpy as np; from scipy.spatial import cKDTree
w=np.load('$J/color_r1/work/bust_r1.npz'); fr=w['frgb']; t=cKDTree(w['v'][w['f']].mean(1))
b=dict(np.load('$C/parts/bride.npz')); _,j=t.query(b['v'][b['f']].mean(1), workers=-1); b['frgb']=fr[j]; np.savez('$W/b_tex.npz', **b)"
"$PY" scripts/qa/face_gate.py $W/b_tex.npz --palette "$PAL" --out $W/face_gate_b.json > $W/face_gate_b.log 2>&1; echo FACE_DONE
"$PY" scripts/eye_opening.py $C/parts/bride.npz $FR bride --out $W/eye_open_b --check > $W/eye_open_b.log 2>&1; echo EYE_DONE
"$PY" scripts/clay_check.py $C/parts/bride.npz $W/clay_b --palette "$HEX" > $W/clay_b.log 2>&1
echo GATES_DONE | tee $W/gates.done
