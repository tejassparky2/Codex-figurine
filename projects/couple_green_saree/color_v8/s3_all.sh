#!/usr/bin/env bash
# color_v8 stage 3 after the chain: freeze (FZ_SET=s3), art IoU, c8, face + turnaround + nath renders, part checks on
# parts/ (s2_checks.sh TAG=s3), qa_az on parts/ with --accepted = stage-2 parts (qa/accepted/parts_s2).  usage: bash s3_all.sh
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/couple_green_saree/color_v8; W=$K/work; C=$K/check
F="grep -v W0000\|I0000\|E0000\|INFO\|WARNING\|Source.Location\|third_party\|==="
FZ_SET=s3 $PY $K/fz_corridor.py > $C/fz_s3.log 2>&1; echo STEP fz
$PY $K/iou_art.py $W/final.npz s3 2>&1 | $F > $C/iou_s3.log; echo STEP iou
$PY $K/c8_checks.py $W/final.npz s3 2>&1 | $F > $C/c8_s3.log; echo STEP c8
$PY $K/r_face.py $W/final.npz s3 1040 > /dev/null 2>&1; echo STEP face
$PY $K/r_turn.py $W/final.npz s3 > $C/r_turn_s3.log 2>&1; echo STEP turn
cp -f $K/renders/nath_sheet.png $K/renders/nath_sheet_keep.png 2>/dev/null
$PY $K/r_nath.py $W/final.npz > /dev/null 2>&1 && mv -f $K/renders/nath_sheet.png $K/renders/nath_sheet_s3.png && mv -f $K/renders/nath_sheet_keep.png $K/renders/nath_sheet.png; echo STEP nath
TAG=s3 PARTS=$K/parts bash $K/s2_checks.sh > $C/s3_checks.log 2>&1; echo STEP checks
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,gold=#FFCC33,green=#00B51B,red=#BB1D11"
for w in groom bride; do
  EZ=$($PY -c "import json; print(json.load(open('$K/qa/edit_zones_s3.json'))['$w'])")
  $PY scripts/qa_az.py $K/parts/$w.npz $K/qa/s3_$w --palette "$PAL" --checks all --config $K/qa/cfg_$w.json \
     --accepted $K/qa/accepted/parts_s2/$w.npz "--edit-zones=$EZ" > $K/qa/s3_$w.log 2>&1; echo "STEP qa $w $?"
done
echo ALL_DONE
