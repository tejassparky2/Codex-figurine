#!/usr/bin/env bash
# color_v8 stage 4 after the chain: freeze (FZ_SET=s4), art IoU, c8, lit renders, part checks on parts/ (s2_checks.sh
# TAG=s4, sawtooth on final_s4.npz), qa_az on parts/ with --accepted = stage-3 parts (qa/accepted/parts_s3).
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/couple_green_saree/color_v8; W=$K/work; C=$K/check
F="grep -v W0000\|I0000\|E0000\|INFO\|WARNING\|Source.Location\|third_party\|==="
[[ -s $C/fz_s4.log ]] || { FZ_SET=s4 $PY $K/fz_corridor.py > $C/fz_s4.log 2>&1; }; echo STEP fz
$PY $K/iou_art.py $W/final_s4.npz s4 2>&1 | $F > $C/iou_s4.log; echo STEP iou
$PY $K/c8_checks.py $W/final_s4.npz s4 2>&1 | $F > $C/c8_s4.log; echo STEP c8
SAWNPZ=$W/final_s4.npz TAG=s4 PARTS=$K/parts bash $K/s2_checks.sh > $C/s4_checks.log 2>&1; echo STEP checks
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,gold=#FFCC33,green=#00B51B,red=#BB1D11"
for w in groom bride; do
  EZ=$($PY -c "import json; print(json.load(open('$K/qa/edit_zones_s4.json'))['$w'])")
  $PY scripts/qa_az.py $K/parts/$w.npz $K/qa/s4_$w --palette "$PAL" --checks all --config $K/qa/cfg_$w.json \
     --accepted $K/qa/accepted/parts_s3/$w.npz "--edit-zones=$EZ" > $K/qa/s4_$w.log 2>&1; echo "STEP qa $w $?"
done
echo ALL_DONE
