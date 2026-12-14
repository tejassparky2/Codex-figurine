#!/usr/bin/env bash
# color_v8 stage 2 after the chain (copy of final_all.sh with TAG s2): plan, freeze (FZ_SET=s2), art IoU, c8 checks,
# face + turnaround + nath renders, then s2_checks.sh (heavy, sequential).  usage: bash s2_all.sh
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/couple_green_saree/color_v8; W=$K/work; C=$K/check
F="grep -v W0000\|I0000\|E0000\|INFO\|WARNING\|Source.Location\|third_party\|==="
$PY $K/p1_plan.py $W/soled.npz $W/plan_s2.json --scan > $W/plan_s2.log 2>&1; echo STEP plan
FZ_SET=s2 $PY $K/fz_corridor.py > $C/fz_s2.log 2>&1; echo STEP fz
$PY $K/iou_art.py $W/final.npz s2 2>&1 | $F > $C/iou_s2.log; echo STEP iou
$PY $K/c8_checks.py $W/final.npz s2 2>&1 | $F > $C/c8_s2.log; echo STEP c8
$PY $K/r_face.py $W/final.npz s2 1040 > /dev/null 2>&1; echo STEP face
$PY $K/r_turn.py $W/final.npz s2 > $C/r_turn_s2.log 2>&1; echo STEP turn
cp -f $K/renders/nath_sheet.png $K/renders/nath_sheet_stage1.png 2>/dev/null
$PY $K/r_nath.py $W/final.npz > /dev/null 2>&1 && mv -f $K/renders/nath_sheet.png $K/renders/nath_sheet_s2.png && mv -f $K/renders/nath_sheet_stage1.png $K/renders/nath_sheet.png; echo STEP nath
TAG=s2 bash $K/s2_checks.sh > $C/s2_checks.log 2>&1; echo STEP checks
echo ALL_DONE
