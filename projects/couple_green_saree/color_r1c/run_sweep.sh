#!/usr/bin/env bash
# r1c edge sweep on both parts. usage: run_sweep.sh TAG groom.npz bride.npz
cd /c/Users/tejas/Documents/figurines/projects/couple_green_saree/color_r1c
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
T=$1
for pair in "groom $2" "bride $3"; do set -- $pair
  $PY ../../../scripts/f1/waitfor.py --ram 3 > /dev/null
  T0=$(date +%s)
  $PY -u c2_sweep.py $2 edges/sweep_${T}_$1 --ppm 40 --top 30 2>&1 | grep -v "Warning\|a = op"
  echo "SWEEP_${1}_S $(( $(date +%s)-T0 ))"
done
echo SWEEP_DONE
