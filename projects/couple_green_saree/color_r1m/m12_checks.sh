#!/usr/bin/env bash
# r1m shared checks on work/<who>_m.npz (same tools / settings as r1k l5_checks_li.sh): hair_edge_score (groom via
# color_r1c/c12_hair.py), view_sawtooth faces + collar / neckline bands, autocheck (color_r1/leaks.py, report only)
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/couple_green_saree/color_r1m
$PY scripts/f1/waitfor.py --ram 3 > /dev/null
$PY projects/couple_green_saree/color_r1c/c12_hair.py $K/work/groom_m.npz projects/couple_green_saree/color_r1/fixed/groom.npz $K/check/hair_groom_m.json $K/check/hair_sheet_groom_m 2>&1 | grep -v "Warning\|a = op" | tail -14
$PY scripts/hair_edge_score.py $K/work/bride_m.npz --job projects/couple_green_saree/JOB.yaml --report $K/check/hair_bride_m.json --sheet $K/check/hair_sheet_bride_m 2>&1 | grep -v "Warning\|a = op" | tail -14
mkdir -p $K/check/saw
FV="0,0;30,0;-30,0;60,0;-60,0;0,35;0,-35"
$PY scripts/view_sawtooth.py $K/work/groom_m_wf.npz --at=-7.4,-4.4,182.0 --half 8 "--views=$FV" --json $K/check/saw/groom_face_m.json --marks $K/check/saw/groom_face_m.png --name groom_face_m 2>&1 | grep -v "Warning\|a = op" | head -8
$PY scripts/view_sawtooth.py $K/work/bride_m_wf.npz --at=14.3,-11.0,174.0 --half 8 "--views=$FV" --json $K/check/saw/bride_face_m.json --marks $K/check/saw/bride_face_m.png --name bride_face_m 2>&1 | grep -v "Warning\|a = op" | head -8
for T in li m; do
  W=$K/work/groom_${T}_wf.npz; [ $T = li ] && W=projects/couple_green_saree/color_r1k/work/groom_li_wf.npz
  $PY scripts/view_sawtooth.py $W --at=-11.5,4.0,166.0 --half 9 "--views=$FV" --json $K/check/saw/groom_collar_$T.json --marks $K/check/saw/groom_collar_$T.png --name groom_collar_$T 2>&1 | grep -v "Warning\|a = op" | head -4
  W=$K/work/bride_${T}_wf.npz; [ $T = li ] && W=projects/couple_green_saree/color_r1k/work/bride_li_wf.npz
  $PY scripts/view_sawtooth.py $W --at=10.0,-5.0,157.0 --half 9 "--views=$FV" --json $K/check/saw/bride_neck_$T.json --marks $K/check/saw/bride_neck_$T.png --name bride_neck_$T 2>&1 | grep -v "Warning\|a = op" | head -4
done
$PY projects/couple_green_saree/color_r1/leaks.py $K/work/groom_m.npz -75 $K/check/leaks_groom_m 2>&1 | grep -v "Warning\|a = op" | tail -6
$PY projects/couple_green_saree/color_r1/leaks.py $K/work/bride_m.npz -30 $K/check/leaks_bride_m 2>&1 | grep -v "Warning\|a = op" | tail -6
echo CHECKS_DONE
