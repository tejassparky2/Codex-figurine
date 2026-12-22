#!/usr/bin/env bash
# r1b checks, one at a time, NO slicing (coordinator: he slices once with check_ready on the READY file)
cd "$(dirname "$0")/../../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/football_dad_son/color_r1b; K=$C/check
M=projects/football_dad_son/models/parts_r1b/football_dad_son-r1b-U1.3mf; N=$C/final/football_dad_son.npz
$PY scripts/fig.py gate projects/football_dad_son/JOB.yaml $M --npz $N --fragile --tilt -45 --autocheck-declared projects/football_dad_son/color_r1/declared_proposed.json --report $K/gate.json > $K/gate.log 2>&1; echo "exit $?" >> $K/gate.log; echo "gate done"
$PY scripts/verify_3mf.py $M > $K/verify.log 2>&1; echo "exit $?" >> $K/verify.log; echo "verify done"
$PY -c "import numpy as np; z=np.load('$N'); np.save('$K/person.npy', z['person'].astype(np.int8))"
$PY projects/football_dad_son/color_r1/hair_edge_frames.py $N $K/person.npy $K/hair_edge.json $K/hair_edge > $K/hair_edge.log 2>&1; echo "exit $?" >> $K/hair_edge.log; echo "hair_edge done"
echo ALL DONE
