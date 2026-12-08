#!/usr/bin/env bash
# color_r1 finish after run_tail.sh: s9 autocheck --fix (locked) -> s9c head revert -> s9b despeckle -> hair_edge ->
# s9d flagged hairline pieces -> hair_edge -> export final 3MF (renamed football_dad_son-r1-U1.3mf).
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
C=projects/football_dad_son/color_r1; T=$C/turned; K=$C/check; J=projects/football_dad_son/JOB.yaml
OUT=projects/football_dad_son/models/parts_r1; TA=projects/family_70th_birthday/color/tools_ac
step() { local name=$1; shift; "$PY" scripts/bench.py --name "$name" --tsv $C/times.tsv -- "$@"; }
rm -f $T/fixed_s9.npz
step autofix "$PY" $C/s9_autofix.py $T/football_dad_son.npz -15 $T/fixed_s9.npz $K/s9 > $K/s9.log 2>&1 || true
"$PY" $C/s9c_headrevert.py $T/football_dad_son.npz $T/fixed_s9.npz $T/fixed_s9c.npz -15
"$PY" $C/s9b_despeckle.py $T/football_dad_son.npz $T/fixed_s9c.npz $K/s9/protect.npy $T/fixed_s9b.npz $K/s9b.json 0.5
cp $T/fixed_s9b.npz $T/final.npz; "$PY" $TA/split_pinch.py $T/final.npz; "$PY" $TA/drop_micro_bodies.py $T/final.npz
"$PY" -c "import numpy as np; z=np.load('$T/final.npz'); np.save('$K/person.npy', z['person'].astype(np.int8))"
"$PY" $C/hair_edge_frames.py $T/final.npz $K/person.npy $K/hair_edge_final.json $K/hair_edge_final > $K/he1.log 2>&1 || true
grep -E "^(OK|WARN)|  !" $K/he1.log || true
"$PY" $C/s9d_spots.py $T/final.npz $K/hair_edge_final.json person2 $T/final_d.npz
"$PY" $C/hair_edge_frames.py $T/final_d.npz $K/person.npy $K/hair_edge_final.json $K/hair_edge_final > $K/he2.log 2>&1 || true
grep -E "^(OK|WARN|HAIR)|  !" $K/he2.log || true
mkdir -p $C/final; cp $T/final_d.npz $C/final/football_dad_son.npz
rm -f $OUT/football_dad_son-r1-U1.3mf $OUT/football_dad_son-r1-U1.3mf.finish.npy $OUT/football_dad_son-r1-U1.3mf.placement.json
step export_final "$PY" scripts/fig.py export $J $OUT $C/final/football_dad_son.npz --tilt -45 --no-gate --prefix football_dad_son-r1 | grep -E "PAUSE|Hand"
cd $OUT
for f in football_dad_son-r1-football_dad_son-U1.3mf*; do mv "$f" "${f/football_dad_son-r1-football_dad_son-U1/football_dad_son-r1-U1}"; done
mv football_dad_son-r1-football_dad_son.plan.json football_dad_son-r1.plan.json
mv football_dad_son-r1-football_dad_son.print-notes.txt football_dad_son-r1.print-notes.txt
sed -i 's/football_dad_son-r1-football_dad_son-U1.3mf/football_dad_son-r1-U1.3mf/' football_dad_son-r1.plan.json
echo "NOTE: the -15 deg turn about Z (pause plan) is BAKED into the mesh; place the file as is, tilt -45 about X is in the build transform. Plan: color_r1/final_plan.json + PLAN.md." >> football_dad_son-r1.print-notes.txt
ls -la
