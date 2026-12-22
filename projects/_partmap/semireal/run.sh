#!/bin/bash
# semi-real held-out test of the part map (2026-12-18): one partmap run per job, defaults, then the score. Waits for a free GPU.
cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf8 PYTHONUTF8=1; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe
SR=projects/_partmap/semireal
declare -A IN=( [couple_green_saree]=color_v8/intake/mesh.npz [krishna_flute_seated]=intake/mesh.npz [football_dad_son]=intake/mesh.npz )
declare -A H=( [couple_green_saree]=200 [krishna_flute_seated]=130 [football_dad_son]=180 )
declare -A T=( [couple_green_saree]=projects/couple_green_saree/color_v8/work/final_s4.npz [krishna_flute_seated]=$SR/krishna_flute_seated/truth.npz [football_dad_son]=$SR/football_dad_son/truth.npz )
for j in ${@:-couple_green_saree football_dad_son krishna_flute_seated}; do
  P=projects/$j; o=$SR/$j
  if [ ! -f $o/pm.npz ]; then
    while :; do u=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | tr -d ' \r'); [ "$u" -lt 1500 ] && break; echo "$(date +%T) $j waiting, GPU used $u MiB"; sleep 120; done
    echo "$(date +%T) $j partmap start"
    $PY scripts/auto/partmap.py $P/${IN[$j]} $o/pm.npz --job $P/JOB.yaml --prompts $o/prompts.json --work $o/pm --height ${H[$j]} > $o/pm.log 2>&1 || { echo "$j FAILED"; tail -5 $o/pm.log; continue; }
    echo "$(date +%T) $j partmap done"
  fi
  names=$($PY -c "import sys; sys.path[:0]=['scripts','scripts/auto','.']; import auto_colour as AC; print(','.join(AC.job_palette('$P/JOB.yaml')[0]))")
  $PY scripts/qa/partmap_score.py $o/pm.npz ${T[$j]} --names $names --save $o/diff.npz --json $o/score.json --name $j > $o/score.txt 2>&1
  echo "$(date +%T) $j scored: $(head -1 $o/score.txt)"
done
