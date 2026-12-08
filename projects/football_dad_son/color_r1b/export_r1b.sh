#!/usr/bin/env bash
# color_r1b export: color_r1b/final/football_dad_son.npz -> models/parts_r1b/football_dad_son-r1b-U1.3mf (turn baked, tilt -45)
set -euo pipefail
cd "$(dirname "$0")/../../.."
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/football_dad_son/color_r1b
J=projects/football_dad_son/JOB.yaml; OUT=projects/football_dad_son/models/parts_r1b
rm -f $OUT/football_dad_son-r1b-U1.3mf $OUT/football_dad_son-r1b-U1.3mf.finish.npy $OUT/football_dad_son-r1b-U1.3mf.placement.json
"$PY" scripts/fig.py export $J $OUT $C/final/football_dad_son.npz --tilt -45 --no-gate --prefix football_dad_son-r1b | grep -E "PAUSE|Hand"
cd $OUT
for f in football_dad_son-r1b-football_dad_son-U1.3mf*; do mv "$f" "${f/football_dad_son-r1b-football_dad_son-U1/football_dad_son-r1b-U1}"; done
mv football_dad_son-r1b-football_dad_son.plan.json football_dad_son-r1b.plan.json
mv football_dad_son-r1b-football_dad_son.print-notes.txt football_dad_son-r1b.print-notes.txt
sed -i 's/football_dad_son-r1b-football_dad_son-U1.3mf/football_dad_son-r1b-U1.3mf/' football_dad_son-r1b.plan.json football_dad_son-r1b-U1.3mf.placement.json
echo "NOTE: the -15 deg turn about Z (pause plan) is BAKED into the mesh; place the file as is, tilt -45 about X is in the build transform." >> football_dad_son-r1b.print-notes.txt
