#!/usr/bin/env bash
# r1j phase 2: groom-only re-run of the j2 checks after g_stole_chest was reverted (autocheck found 2 green strands)
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/couple_green_saree/color_r1j; T=j2
rm -rf $J/check/leaks_groom_$T
$PY projects/couple_green_saree/color_r1/leaks.py $J/work/groom_$T.npz -75 $J/check/leaks_groom_$T 2>&1 | grep -v "Warning\|a = op" | tail -8
$PY $J/j6_undeclared.py $T
$PY projects/couple_green_saree/color_r1c/c12_hair.py $J/work/groom_$T.npz projects/couple_green_saree/color_r1/fixed/groom.npz $J/check/hair_groom_$T.json $J/check/hair_sheet_groom_$T 2>&1 | grep -v "Warning\|a = op" | tail -14
echo GROOM_CHECKS_DONE
