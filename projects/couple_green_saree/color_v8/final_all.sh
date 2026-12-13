#!/usr/bin/env bash
# color_v8 after the chain: plan, regression freeze, art IoU, Gemini checks, renders, then the heavy checks (sequential:
# one GPU job at a time).  usage: bash final_all.sh
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/couple_green_saree/color_v8; W=$K/work; C=$K/check
F="grep -v W0000\|I0000\|E0000\|INFO\|WARNING\|Source.Location\|third_party\|==="
$PY $K/p1_plan.py $W/soled.npz $W/plan.json --scan > $W/plan_final.log 2>&1; echo STEP plan
$PY $K/fz_corridor.py > $C/fz.log 2>&1; echo STEP fz
$PY $K/iou_art.py $W/final_g1_iris58.npz iris58 $W/final.npz final 2>&1 | $F > $C/iou_final.log; echo STEP iou
$PY $K/c8_checks.py $W/final.npz final 2>&1 | $F > $C/c8_final.log; echo STEP c8
$PY $K/r_face.py $W/final.npz final 1040 > /dev/null 2>&1; echo STEP face
$PY $K/r_turn.py $W/final.npz final > $C/r_turn.log 2>&1; echo STEP turn
$PY $K/r_nath.py $W/final.npz > /dev/null 2>&1; echo STEP nath
bash $K/final_checks.sh > $C/final_checks.log 2>&1; echo STEP checks
echo ALL_DONE
