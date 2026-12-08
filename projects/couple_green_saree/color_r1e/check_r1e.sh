#!/usr/bin/env bash
# r1d detectors on one part npz (r1c check.sh: gate autocheck settings via color_r1/leaks.py + object_score summary
# with wiggle per colour pair).  usage: check.sh NAME part.npz TURN
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/couple_green_saree/color_r1e
N=$1; P=$2; T=$3
mkdir -p $C/check/$N
$PY scripts/f1/waitfor.py --ram 3 > /dev/null
$PY projects/couple_green_saree/color_r1/leaks.py $P $T $C/check/$N 2>&1 | grep -v "Warning\|a = op"
$PY scripts/object_score.py summary $P --palette projects/couple_green_saree/color_r1c/work/palette.json --pairs --report $C/check/$N/summary.json 2>&1 | head -1
