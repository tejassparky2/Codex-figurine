#!/usr/bin/env bash
# after beard pass 2: gate --slice then verify, one at a time
cd "$(dirname "$0")/../../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/football_dad_son/color_r1; K=$C/check8
M=projects/football_dad_son/models/parts_r1/football_dad_son-r1-U1.3mf; N=$C/final/football_dad_son.npz
$PY scripts/fig.py gate projects/football_dad_son/JOB.yaml $M --npz $N --slice --fragile --tilt -45 --autocheck-declared $C/declared_proposed.json --report $K/gate.json > $K/gate.log 2>&1; echo "exit $?" >> $K/gate.log; echo "gate done"
$PY scripts/verify_3mf.py $M > $K/verify.log 2>&1; echo "exit $?" >> $K/verify.log; echo "verify done"
$PY scripts/print_gate.py $M --tilt-x -45 --slice --declared $C/declared_proposed.json > $K/print_gate_declared.log 2>&1; echo "exit $?" >> $K/print_gate_declared.log; echo "print_gate declared done"
echo ALL DONE
