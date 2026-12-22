#!/usr/bin/env bash
# color_r1 final checks on football_dad_son-r1-U1.3mf, all in parallel (coordinator: use every CPU/GPU)
cd "$(dirname "$0")/../../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/football_dad_son/color_r1; K=$C/check6
M=projects/football_dad_son/models/parts_r1/football_dad_son-r1-U1.3mf; N=$C/final/football_dad_son.npz
J=projects/football_dad_son/JOB.yaml; D=$C/declared_proposed.json; PL=projects/football_dad_son/models/parts_r1/football_dad_son-r1.plan.json
mkdir -p $K/sweep $K/hair_edge; cp $C/check5/s9f/palette.json $K/palette.json
$PY -c "import numpy as np; z=np.load('$N'); np.save('$K/person.npy', z['person'].astype(np.int8))"
( $PY scripts/fig.py gate $J $M --npz $N --slice --fragile --tilt -45 --autocheck-declared $D --report $K/gate.json > $K/gate.log 2>&1; echo "exit $?" >> $K/gate.log ) &
( $PY scripts/print_gate.py $M --tilt-x -45 --slice --declared $D > $K/print_gate_declared.log 2>&1; echo "exit $?" >> $K/print_gate_declared.log ) &
wait
( $PY scripts/verify_3mf.py $M > $K/verify.log 2>&1; echo "exit $?" >> $K/verify.log ) &
( $PY $C/check/readback_slots.py $M $N $PL > $K/readback_slots.log 2>&1; echo "exit $?" >> $K/readback_slots.log ) &
wait
( $PY scripts/object_score.py check $N --palette $K/palette.json --objects $C/objects_proposed.json --report $K/objects.json > $K/objects.log 2>&1; echo "exit $?" >> $K/objects.log ) &
( $PY $C/hair_edge_frames.py $N $K/person.npy $K/hair_edge.json $K/hair_edge > $K/hair_edge.log 2>&1; echo "exit $?" >> $K/hair_edge.log ) &
wait
( $PY $C/renders_r1.py $N -15 $C/renders > $K/renders.log 2>&1; $PY $C/ba_sheet.py $N -15 $C/renders/before_after >> $K/renders.log 2>&1; echo "exit $?" >> $K/renders.log ) &
( $PY $C/sweep.py $N $K/sweep --ppm 40 --top 30 > $K/sweep.log 2>&1; echo "exit $?" >> $K/sweep.log ) &
wait
echo ALL DONE
