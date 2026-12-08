#!/usr/bin/env bash
# r1d detectors + edge sweep on the two candidate parts (sequential: one heavy job at a time)
cd /c/Users/tejas/Documents/figurines/projects/couple_green_saree/color_r1d
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
bash check.sh groom_f projects/couple_green_saree/color_r1d/work/groom_final_in.npz -75 > check/groom_f.log 2>&1
bash check.sh bride_f projects/couple_green_saree/color_r1d/work/bride_final_in.npz -30 > check/bride_f.log 2>&1
for pair in "groom work/groom_final_in.npz" "bride work/bride_final_in.npz"; do set -- $pair
  $PY ../../../scripts/f1/waitfor.py --ram 3 > /dev/null
  T0=$(date +%s)
  $PY -u ../color_r1c/c2_sweep.py $2 edges/sweep_f_$1 --ppm 40 --top 30 2>&1 | grep -v "Warning\|a = op" > edges/sweep_f_$1.log
  echo "SWEEP_${1}_S $(( $(date +%s)-T0 ))" >> edges/sweep_f_$1.log
done
echo CHECKS_DONE
