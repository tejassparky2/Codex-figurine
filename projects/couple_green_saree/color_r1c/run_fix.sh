#!/usr/bin/env bash
# r1c batch 1: autocheck --fix (main tool) with the NARROW protect, 6 rounds, one part at a time.
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/couple_green_saree/color_r1c; R=projects/couple_green_saree/color_r1
for p in $*; do
  $PY scripts/f1/waitfor.py --ram 3
  T0=$(date +%s)
  $PY scripts/autocheck.py $R/fixed/$p.npz --palette $C/work/palette.json --protect $C/work/${p}_protect.npy \
     --kinds island,strand,contact --fix $C/work/${p}_ac1.npz --rounds 6 --sheet $C/work/ac1_${p}_sheet \
     --report $C/work/ac1_${p}.json
  echo "AC1_${p}_S $(( $(date +%s)-T0 ))"
done
echo RUN_FIX_DONE
