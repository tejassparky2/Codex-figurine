#!/usr/bin/env bash
# color_v8 stage-2 checks (copy of final_checks.sh with TAG + PARTS) (report only, no fixes): autocheck via leaks.py (gate kinds, protect from the npz), clay_check,
# view_sawtooth on both faces + hands, hair_edge_score on both parts.  usage: bash final_checks.sh
cd /c/Users/tejas/Documents/figurines
T=${TAG:-s2}; P=${PARTS:-projects/couple_green_saree/color_v8/parts}
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/couple_green_saree/color_v8; C=$K/check
GP="#E6BAA8,#141416,#F4F4F4,#D4AF37,#00B51B"; BP="#E6BAA8,#141416,#F4F4F4,#D4AF37,#00B51B,#C41E1E"
FV="0,0;30,0;-30,0;60,0;-60,0;90,0;-90,0;0,35;0,-35"
mkdir -p $C/saw_$T
$PY scripts/f1/waitfor.py --ram 3 > /dev/null
$PY scripts/hair_edge_score.py $P/groom.npz --job projects/couple_green_saree/JOB.yaml --style semi_real --glasses groom --report $C/hair_groom_$T.json --sheet $C/hair_sheet_groom_$T > $C/hair_$T.log 2>&1
$PY scripts/hair_edge_score.py $P/bride.npz --job projects/couple_green_saree/JOB.yaml --style semi_real --report $C/hair_bride_$T.json --sheet $C/hair_sheet_bride_$T >> $C/hair_$T.log 2>&1
run() { $PY scripts/view_sawtooth.py ${SAWNPZ:-$K/work/final.npz} --at=$1 --half $2 "--views=$3" --json $C/saw_$T/$4.json --marks $C/saw_$T/$4.png --name $4 2>&1 | grep -v "Warning\|a = op" | head -14; }
( run -6.3,-12.6,180.3 8 "-20,0;10,0;-50,0;-80,0;40,0;-20,35;-20,-35" groom_face
  run 15.8,-5.1,172.3 8 "4,0;34,0;-26,0;64,0;-56,0;94,0;4,35;4,-35" bride_face ) > $C/saw_$T/saw.log 2>&1
$PY $K/leaks.py $P/groom.npz 0 $C/leaks_groom_$T > $C/leaks_groom_$T.log 2>&1
$PY $K/leaks.py $P/bride.npz 0 $C/leaks_bride_$T > $C/leaks_bride_$T.log 2>&1
$PY scripts/clay_check.py $P/groom.npz $C/cc_groom_$T --palette "$GP" --relief-labels 3 > $C/cc_groom_$T.log 2>&1; echo EXIT $? >> $C/cc_groom_$T.log
$PY scripts/clay_check.py $P/bride.npz $C/cc_bride_$T --palette "$BP" > $C/cc_bride_$T.log 2>&1; echo EXIT $? >> $C/cc_bride_$T.log
echo S2_CHECKS_DONE
