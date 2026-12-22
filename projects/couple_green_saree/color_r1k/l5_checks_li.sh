#!/usr/bin/env bash
# r1l variant li checks on work/<who>_li.npz: hair_edge_score --style semi_real (groom via color_r1c/c12_hair.py, as r1j j5),
# view_sawtooth on both faces (as r1j k3), autocheck (color_r1/leaks.py, report only).
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/couple_green_saree/color_r1k
$PY scripts/f1/waitfor.py --ram 3 > /dev/null
$PY projects/couple_green_saree/color_r1c/c12_hair.py $K/work/groom_li.npz projects/couple_green_saree/color_r1/fixed/groom.npz $K/check/hair_groom_li.json $K/check/hair_sheet_groom_li 2>&1 | grep -v "Warning\|a = op" | tail -14
$PY scripts/hair_edge_score.py $K/work/bride_li.npz --job projects/couple_green_saree/JOB.yaml --report $K/check/hair_bride_li.json --sheet $K/check/hair_sheet_bride_li 2>&1 | grep -v "Warning\|a = op" | tail -14
mkdir -p $K/check/saw
FV="0,0;30,0;-30,0;60,0;-60,0;0,35;0,-35"
$PY scripts/view_sawtooth.py $K/work/groom_li_wf.npz --at=-7.4,-4.4,182.0 --half 8 "--views=$FV" --json $K/check/saw/groom_face_li.json --marks $K/check/saw/groom_face_li.png --name groom_face_li 2>&1 | grep -v "Warning\|a = op" | head -8
$PY scripts/view_sawtooth.py $K/work/bride_li_wf.npz --at=14.3,-11.0,174.0 --half 8 "--views=$FV" --json $K/check/saw/bride_face_li.json --marks $K/check/saw/bride_face_li.png --name bride_face_li 2>&1 | grep -v "Warning\|a = op" | head -8
$PY projects/couple_green_saree/color_r1/leaks.py $K/work/groom_li.npz -75 $K/check/leaks_groom_li 2>&1 | grep -v "Warning\|a = op" | tail -6
$PY projects/couple_green_saree/color_r1/leaks.py $K/work/bride_li.npz -30 $K/check/leaks_bride_li 2>&1 | grep -v "Warning\|a = op" | tail -6
echo CHECKS_DONE
