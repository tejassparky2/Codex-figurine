#!/usr/bin/env bash
# face_gate on: the saree bride rounds (clean = owner circled, face3, corner variants), accepted cache, rule_ff7 outputs,
# then the 47 face circles (run_face_gate.py).  One mesh at a time.
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/_perfect_colour_review/cache; W=projects/_perfect_colour_review/work/ff8; G=$W/gate
B=/c/Users/tejas/AppData/Local/Temp/claude/s/388240270332/scratchpad/pc/bench/rule_ff7
SP="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,gold=#EFC13A,green=#00B51B,red=#BB1D11"
for x in "bride_face2:$W/bride_face2_tex.npz" "bride_face3:$W/bride_face3_tex.npz" "bride_cornerA:$W/corners/saree_bride_face3_A.npz" "bride_cornerB:$W/corners/saree_bride_face3_B.npz" "bride_cornerC:$W/corners/saree_bride_face3_C.npz"; do
  n=${x%%:*}; f=${x#*:}
  $PY scripts/qa/face_gate.py $f --palette "$SP" --out $G/$n.json > $G/$n.log 2>&1; echo "$n $(tail -1 $G/$n.log)"
done
$PY scripts/qa/circle_recall/run_face_gate.py run
$PY scripts/qa/circle_recall/run_face_gate.py score > $G/recall_score.txt 2>&1
for n in saree_bride saree_groom mala teal_bust football white_tee cgs_bride cgs_groom elf saint serpent family; do
  pal=$($PY -c "import json;d=json.load(open('$C/$n.json'));print(','.join(a+'='+b for a,b in zip(d['names'],d['hexes'])))")
  $PY scripts/qa/face_gate.py $C/$n.npz --palette "$pal" --out $G/acc_$n.json > $G/acc_$n.log 2>&1; echo "acc_$n $(tail -1 $G/acc_$n.log)"
  if [ -f $B/$n.npz ]; then $PY scripts/qa/face_gate.py $B/$n.npz --palette "$pal" --out $G/ff7_$n.json > $G/ff7_$n.log 2>&1; echo "ff7_$n $(tail -1 $G/ff7_$n.log)"; fi
done
echo GATE_DONE
