#!/usr/bin/env bash
# r1m final checks on work/<who>_m.npz (groom g9, bride b7). A: T10/topology + wf, detectors (owner circles),
# view_sawtooth face / collar / neck, hair_edge; B: autocheck (report only); C: B4 sweep; D: hero (after A)
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/couple_green_saree/color_r1m
FV="0,0;30,0;-30,0;60,0;-60,0;0,35;0,-35"
( $PY projects/couple_green_saree/color_r1/leaks.py $K/work/groom_m.npz -75 $K/check/leaks_groom_m 2>&1 | grep -v "Warning\|a = op" | tail -8 > $K/check/leaks_groom_m.log
  $PY projects/couple_green_saree/color_r1/leaks.py $K/work/bride_m.npz -30 $K/check/leaks_bride_m 2>&1 | grep -v "Warning\|a = op" | tail -8 > $K/check/leaks_bride_m.log; echo LEAKS_DONE > $K/check/leaks_done.txt ) &
( cd $K; $PY m14_sweep.py m > check/sweep_m.log 2>&1; echo SWEEP_DONE >> check/sweep_m.log ) &
cd $K; $PY m11_t10.py > check/t10.log 2>&1; $PY m9_detect.py m > check/detect_m.log 2>&1; cd ../../..
for s in "bride_m_wf.npz --at=14.3,-11.0,174.0 --half 8 bride_face_m" "bride_m_wf.npz --at=10.0,-5.0,157.0 --half 9 bride_neck_m" "groom_m_wf.npz --at=-11.5,4.0,166.0 --half 9 groom_collar_m" "groom_m_wf.npz --at=-7.4,-4.4,182.0 --half 8 groom_face_m"; do
  set -- $s; $PY scripts/view_sawtooth.py $K/work/$1 $2 $3 $4 "--views=$FV" --json $K/check/saw/$5.json --marks $K/check/saw/$5.png --name $5 2>&1 | grep "PASS\|FAIL"
done
$PY projects/couple_green_saree/color_r1c/c12_hair.py $K/work/groom_m.npz projects/couple_green_saree/color_r1/fixed/groom.npz $K/check/hair_groom_m.json $K/check/hair_sheet_groom_m 2>&1 | grep "WARN\|OK " | head -2
$PY scripts/hair_edge_score.py $K/work/bride_m.npz --job projects/couple_green_saree/JOB.yaml --report $K/check/hair_bride_m.json --sheet $K/check/hair_sheet_bride_m 2>&1 | grep "WARN\|OK " | head -2
bash $K/m_hero.sh
echo FINAL_DONE
