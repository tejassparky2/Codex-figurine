#!/usr/bin/env bash
# r3b gates on the bride part (the groom part is r3 unchanged: its gate numbers are the r3 ones) + glue_fit on the pair.
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
J=projects/couple_bust_glasses_saree; C=$J/color_r3b; W=$C/work; W3=$J/color_r3/work
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,brown=#8D4931,purple=#854C83,orange=#D67842,gold=#EFC13A,red=#BB1D11"
PALH="#E6BAA8,#0E0E10,#FFFFFF,#8D4931,#854C83,#D67842,#EFC13A,#BB1D11"
"$PY" scripts/qa/glue_fit.py $C/parts/groom.npz $C/parts/bride.npz --names groom,bride --pairs --slide --json $W/glue_fit.json > $W/glue_fit.log 2>&1 &
"$PY" scripts/qa/eye_rules.py $C/parts/bride.npz $J/color_r1/work/frames.json bride --style semi_real --json $W/eye_rules_bride.json --png $W/eye_rules_bride.png > $W/eye_rules_bride.log 2>&1 &
"$PY" scripts/qa/bump_gate.py $C/parts/bride.npz --palette "$PAL" --out $W/bump_bride.json > $W/bump_bride.log 2>&1 &
"$PY" scripts/clay_check.py $C/parts/bride.npz $W/clay_bride --palette "$PALH" > $W/clay_bride.log 2>&1 &
wait
"$PY" -c "import numpy as np; z=np.load('$C/parts/bride.npz'); np.save('$W/bride_cap.npy', z['cap'].astype(bool))"
"$PY" scripts/autocheck.py $C/parts/bride.npz --palette $W3/palette.json --protect $W/bride_cap.npy --report $W/autocheck_bride.json --sheet $W/autocheck_bride.jpg > $W/autocheck_bride.log 2>&1
"$PY" -c "
import numpy as np; from scipy.spatial import cKDTree
w=np.load('$J/color_r1/work/bust_r1.npz'); fr=w['frgb']
b=dict(np.load('$C/parts/bride.npz')); _,j=cKDTree(w['v'][w['f']].mean(1)).query(b['v'][b['f']].mean(1), workers=-1); b['frgb']=fr[j]; np.savez('$W/b_tex.npz', **b)"
"$PY" scripts/qa/face_gate.py $W/b_tex.npz --palette "$PAL" --out $W/face_gate_b.json > $W/face_gate_b.log 2>&1 || true
echo GATES_DONE > $W/gates.done
