#!/usr/bin/env bash
# color_v8 stage 2: scripts/qa_az.py on each final part (coordinator 2026-12-14).  usage: bash qa/run_qa.sh TAG PARTSDIR
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; K=projects/couple_green_saree/color_v8
T=${1:-s2}; P=${2:-$K/parts_p3}
PAL="skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,gold=#FFCC33,green=#00B51B,red=#BB1D11"
for w in groom bride; do
  EZ=$($PY -c "import json; print(json.load(open('$K/qa/edit_zones.json'))['$w'])")
  $PY scripts/qa_az.py $P/$w.npz $K/qa/${T}_$w --palette "$PAL" --checks all --config $K/qa/cfg_$w.json \
     --accepted $K/qa/accepted/${w}_stage1.npz "--edit-zones=$EZ" > $K/qa/${T}_$w.log 2>&1; echo "$w exit $?"
done
echo QA_DONE
