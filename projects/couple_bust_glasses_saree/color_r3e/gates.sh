#!/usr/bin/env bash
# r3e gates on the groom: face_gate (texture landmarks from bust_r1 frgb), clay_check, eye_rules (semi_real, info)
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3e; W=$C/work; FR=$J/color_r1/work/frames.json
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,brown=#8D4931,purple=#854C83,orange=#D67842,gold=#EFC13A,red=#BB1D11"
HEX="#E6BAA8,#0E0E10,#FFFFFF,#8D4931,#854C83,#D67842,#EFC13A,#BB1D11"
"$PY" -c "
import numpy as np
w=np.load('$J/color_r1/work/bust_r1.npz'); fr=w['frgb']
g=dict(np.load('$C/parts/groom.npz')); g['frgb']=fr[g['src']]; np.savez('$W/g_tex.npz', **g)"
"$PY" scripts/qa/face_gate.py $W/g_tex.npz --palette "$PAL" --out $W/face_gate_g.json > $W/face_gate_g.log 2>&1 &
"$PY" scripts/clay_check.py $C/parts/groom.npz $W/clay_g --palette "$HEX" > $W/clay_g.log 2>&1 &
"$PY" scripts/qa/eye_rules.py $C/parts/groom.npz $FR groom --style semi_real --exclude $W/glasses_e.npy --json $W/eye_rules_groom.json --png $W/eye_rules_groom.png > $W/eye_rules_g.log 2>&1 &
wait; echo GATES_DONE > $W/gates.done
