#!/usr/bin/env bash
# r1n: groom final changed n5 -> n6 (gold blob on the stole by the mala -> green): rerun the groom checks
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/couple_green_saree/color_r1n; FV="0,0;30,0;-30,0;60,0;-60,0;0,35;0,-35"
GP="#E6BAA8,#141416,#F4F4F4,#D4AF37,#00B51B"
while [ ! -f $K/check/b_done.txt ] || [ ! -f $K/check/a_done.txt ]; do sleep 5; done
( $PY projects/couple_green_saree/color_r1/leaks.py $K/work/groom_n.npz -75 $K/check/leaks_groom_n > $K/check/leaks_groom_n.log 2>&1
  $PY scripts/clay_check.py $K/work/groom_n.npz $K/check/cc_groom_final --palette "$GP" --relief-labels 3 --circles $K/check/cc_circles_groom_part.json > $K/check/cc_groom_final.log 2>&1; echo EXIT $? >> $K/check/cc_groom_final.log
  echo B2_DONE > $K/check/b2_done.txt ) &
( cd $K; $PY m14_sweep.py n groom > check/sweep_n2.log 2>&1; echo SWEEP_DONE >> check/sweep_n2.log ) &
( bash $K/n_hero.sh; cd $K; $PY m10_owner.py > check/m10.log 2>&1; echo HERO2 > check/hero2_done.txt ) &
cd $K; $PY m11_t10.py > check/t10.log 2>&1; $PY m9_detect.py n groom > check/detect_n2.log 2>&1; cd ../../..
for s in "groom_n_wf.npz --at=-11.5,4.0,166.0 --half 9 groom_collar_n" "groom_n_wf.npz --at=-7.4,-4.4,182.0 --half 8 groom_face_n"; do
  set -- $s; $PY scripts/view_sawtooth.py $K/work/$1 $2 $3 $4 "--views=$FV" --json $K/check/saw/$5.json --marks $K/check/saw/$5.png --name $5 2>&1 | grep "PASS\|FAIL"
done > $K/check/saw2.log
$PY projects/couple_green_saree/color_r1c/c12_hair.py $K/work/groom_n.npz projects/couple_green_saree/color_r1/fixed/groom.npz $K/check/hair_groom_n.json $K/check/hair_sheet_groom_n 2>&1 | grep "WARN\|OK " | head -2 > $K/check/hair2.log
cd $K; $PY m19_renders.py > check/m19.log 2>&1
echo A2_DONE > check/a2_done.txt
