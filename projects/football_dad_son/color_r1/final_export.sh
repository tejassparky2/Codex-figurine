#!/usr/bin/env bash
# color_r1 last step: final_e (s9e islands) -> s9g cuff csmooth -> s9h dad beard (owner circle) -> export -> rename (football_dad_son-r1-U1.3mf)
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/football_dad_son/color_r1; T=$C/turned
J=projects/football_dad_son/JOB.yaml; OUT=projects/football_dad_son/models/parts_r1
"$PY" $C/s9e_islands.py $T/final_d.npz $T/final_e.npz -15
"$PY" $C/s9g_cuff.py $T/final_e.npz $T/final_g.npz
"$PY" $C/s9h_beard.py $T/final_g.npz $T/final_h.npz -15
"$PY" $C/s9i_relief.py $T/final_h.npz $T/final_i.npz -15
"$PY" $C/s9j_jawwisp.py $T/final_i.npz $T/final_j.npz -15
cp $T/final_j.npz $C/final/football_dad_son.npz
rm -f $OUT/football_dad_son-r1-U1.3mf $OUT/football_dad_son-r1-U1.3mf.finish.npy $OUT/football_dad_son-r1-U1.3mf.placement.json
"$PY" scripts/bench.py --name export_final --tsv $C/times.tsv -- "$PY" scripts/fig.py export $J $OUT $C/final/football_dad_son.npz --tilt -45 --no-gate --prefix football_dad_son-r1 | grep -E "PAUSE|Hand"
cd $OUT
for f in football_dad_son-r1-football_dad_son-U1.3mf*; do mv "$f" "${f/football_dad_son-r1-football_dad_son-U1/football_dad_son-r1-U1}"; done
mv football_dad_son-r1-football_dad_son.plan.json football_dad_son-r1.plan.json
mv football_dad_son-r1-football_dad_son.print-notes.txt football_dad_son-r1.print-notes.txt
sed -i 's/football_dad_son-r1-football_dad_son-U1.3mf/football_dad_son-r1-U1.3mf/' football_dad_son-r1.plan.json football_dad_son-r1-U1.3mf.placement.json
echo "NOTE: the -15 deg turn about Z (pause plan) is BAKED into the mesh; place the file as is, tilt -45 about X is in the build transform. Plan: color_r1/final_plan.json + PLAN.md." >> football_dad_son-r1.print-notes.txt
