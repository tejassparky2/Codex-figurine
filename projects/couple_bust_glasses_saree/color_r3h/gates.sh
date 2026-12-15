#!/usr/bin/env bash
# r3h gates, groom only (the bride is the r3g copy): face_gate (texture from bust_r1 frgb via src), clay_check
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3h; W=$C/work
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,brown=#8D4931,purple=#854C83,orange=#D67842,gold=#EFC13A,red=#BB1D11"
HEX="#E6BAA8,#0E0E10,#FFFFFF,#8D4931,#854C83,#D67842,#EFC13A,#BB1D11"
"$PY" -c "
import numpy as np
w=np.load('$J/color_r1/work/bust_r1.npz'); fr=w['frgb']
g=dict(np.load('$C/parts/groom.npz')); g['frgb']=fr[g['src']]; np.savez('$W/g_tex.npz', **g)"
"$PY" scripts/qa/face_gate.py $W/g_tex.npz --palette "$PAL" --out $W/face_gate_g.json > $W/face_gate_g.log 2>&1
"$PY" scripts/clay_check.py $C/parts/groom.npz $W/clay_g --palette "$HEX" > $W/clay_g.log 2>&1
echo GATES_DONE > $W/gates.done
