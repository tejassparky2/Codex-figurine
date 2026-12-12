#!/usr/bin/env bash
# r1j checks on work/<who>_<TAG>.npz: autocheck (gate settings via color_r1/leaks.py, report only), undeclared count
# (j6_undeclared.py, fig.py rules), hair_edge_score --style semi_real (groom via color_r1c/c12_hair.py: head frame
# from the reference color_r1/fixed/groom.npz).  usage: j5_checks.sh TAG
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/color_r1j; T=${1:-j}
$PY scripts/f1/waitfor.py --ram 3 > /dev/null
$PY projects/couple_green_saree/color_r1/leaks.py $J/work/groom_$T.npz -75 $J/check/leaks_groom_$T 2>&1 | grep -v "Warning\|a = op" | tail -8
$PY projects/couple_green_saree/color_r1/leaks.py $J/work/bride_$T.npz -30 $J/check/leaks_bride_$T 2>&1 | grep -v "Warning\|a = op" | tail -8
$PY $J/j6_undeclared.py $T
$PY projects/couple_green_saree/color_r1c/c12_hair.py $J/work/groom_$T.npz projects/couple_green_saree/color_r1/fixed/groom.npz $J/check/hair_groom_$T.json $J/check/hair_sheet_groom_$T 2>&1 | grep -v "Warning\|a = op" | tail -14
$PY scripts/hair_edge_score.py $J/work/bride_$T.npz --job projects/couple_green_saree/JOB.yaml --report $J/check/hair_bride_$T.json --sheet $J/check/hair_sheet_bride_$T 2>&1 | grep -v "Warning\|a = op" | tail -14
echo CHECKS_DONE
