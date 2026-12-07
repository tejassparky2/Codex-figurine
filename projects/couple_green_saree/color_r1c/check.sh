#!/usr/bin/env bash
# r1c detectors on one part npz (the gate's autocheck settings, NO protect, like the gate on these parts) + object_score
# summary (wiggle per colour pair).  usage: check.sh NAME part.npz TURN
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/couple_green_saree/color_r1c
N=$1; P=$2; T=$3
$PY scripts/f1/waitfor.py --ram 3 > /dev/null
$PY projects/couple_green_saree/color_r1/leaks.py $P $T $C/check/$N 2>&1 | grep -v "Warning\|a = op"
$PY scripts/object_score.py summary $P --palette $C/work/palette.json --pairs --report $C/check/$N/summary.json 2>&1 | head -1
