#!/usr/bin/env bash
# color_v8: g1 keep/revert by numbers (view_sawtooth on his face, pre-g1 pearl.npz vs g1out.npz, same views), then the
# bride/joined renders after x1.  usage: bash after_checks.sh
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/couple_green_saree/color_v8; W=$K/work; C=$K/check
mkdir -p $C/saw_g1
for t in pearl g1out; do
  $PY scripts/view_sawtooth.py $W/$t.npz --at=-6.3,-12.6,180.3 --half 8 "--views=-20,0;10,0;-50,0;-80,0;40,0;-20,35;-20,-35" --json $C/saw_g1/$t.json --marks $C/saw_g1/$t.png --name groom_$t 2>&1 | grep -E "FAIL|PASS|OK" ; done
$PY $K/r_turn.py $W/final.npz final > /dev/null 2>&1
$PY $K/r_joined.py $W/final.npz final > /dev/null 2>&1
echo AFTER_DONE
