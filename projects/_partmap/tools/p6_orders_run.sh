#!/bin/bash
# part map tuning on the 4 orders of 2026-12-17, cached views + masks: bash run.sh TAG [partmap args...]
cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf8 PYTHONUTF8=1; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
E=projects/_partmap/orders/exp; tag=$1; shift
declare -A IN=( [birthday_dad_three_men]=intake/mesh.npz [family_four_heart]=intake/mesh.npz [martial_girl_kick]=color_r1/work/a0.npz [beach_couple_wave]=models/couple_textured.glb )
declare -A H=( [birthday_dad_three_men]=150 [family_four_heart]=150 [martial_girl_kick]=150 [beach_couple_wave]=130 )
declare -A T=( [birthday_dad_three_men]=final_r1 [family_four_heart]=final_r2 [martial_girl_kick]=final_r2 [beach_couple_wave]=final_r2 )
for j in birthday_dad_three_men family_four_heart martial_girl_kick beach_couple_wave; do
  P=projects/$j; o=$E/${j}_$tag
  [ -f $o.npz ] || $PY scripts/auto/partmap.py $P/${IN[$j]} $o.npz --job $P/JOB.yaml --prompts $P/color_r1/prompts.json --work $P/color_r1/work/pm --height ${H[$j]} "$@" > $o.log 2>&1 || { echo "$j FAILED"; tail -3 $o.log; continue; }
  names=$($PY -c "import sys; sys.path[:0]=['scripts','scripts/auto','.']; import auto_colour as AC; print(','.join(AC.job_palette('$P/JOB.yaml')[0]))")
  $PY scripts/qa/partmap_score.py $o.npz $P/color_r1/work/${T[$j]}.npz --names $names --save ${o}_diff.npz --name $j > ${o}_score.txt 2>&1
done
$PY $E/sum.py $tag
