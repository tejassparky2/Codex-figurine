#!/usr/bin/env bash
# r1n: bride final changed n1 -> n1v (lash valleys filled): rerun the bride checks after n_final2
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/couple_green_saree/color_r1n; FV="0,0;30,0;-30,0;60,0;-60,0;0,35;0,-35"
BP="#E6BAA8,#141416,#F4F4F4,#D4AF37,#00B51B,#C41E1E"
while [ ! -f $K/check/a2_done.txt ] || [ ! -f $K/check/b2_done.txt ]; do sleep 5; done
( $PY projects/couple_green_saree/color_r1/leaks.py $K/work/bride_n.npz -30 $K/check/leaks_bride_n > $K/check/leaks_bride_n.log 2>&1
  $PY scripts/clay_check.py $K/work/bride_n.npz $K/check/cc_bride_final --palette "$BP" --circles $K/check/cc_circles_bride_part.json > $K/check/cc_bride_final.log 2>&1; echo EXIT $? >> $K/check/cc_bride_final.log
  echo B3_DONE > $K/check/b3_done.txt ) &
( cd $K; $PY m14_sweep.py n bride > check/sweep_n3.log 2>&1; echo SWEEP_DONE >> check/sweep_n3.log ) &
( while [ ! -f $K/check/hero2_done.txt ]; do sleep 5; done; bash $K/n_hero.sh; cd $K; $PY m10_owner.py > check/m10.log 2>&1; echo HERO3 > check/hero3_done.txt ) &
cd $K; $PY m11_t10.py > check/t10.log 2>&1; $PY m9_detect.py n bride > check/detect_n3.log 2>&1; cd ../../..
for s in "bride_n_wf.npz --at=14.3,-11.0,174.0 --half 8 bride_face_n" "bride_n_wf.npz --at=10.0,-5.0,157.0 --half 9 bride_neck_n"; do
  set -- $s; $PY scripts/view_sawtooth.py $K/work/$1 $2 $3 $4 "--views=$FV" --json $K/check/saw/$5.json --marks $K/check/saw/$5.png --name $5 2>&1 | grep "PASS\|FAIL"
done > $K/check/saw3.log
$PY scripts/hair_edge_score.py $K/work/bride_n.npz --job projects/couple_green_saree/JOB.yaml --report $K/check/hair_bride_n.json --sheet $K/check/hair_sheet_bride_n 2>&1 | grep "WARN\|OK " | head -2 > $K/check/hair3.log
cd $K; $PY m19_renders.py > check/m19.log 2>&1
echo A3_DONE > check/a3_done.txt
