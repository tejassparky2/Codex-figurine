#!/usr/bin/env bash
# eye-corner variants on 3 figurines (bride face3 = semi-real live job; mala = semi-real; white_tee = Pixar)
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/_perfect_colour_review/cache; W=projects/_perfect_colour_review/work/ff8; O=$W/corners
run() {  # name input palette extra
  n=$1; inp=$2; pal=$3; ex=$4
  for v in "A:--corner-length 0" "B:--corner-length 0.6 --corner-width 0.42" "C:--corner-length 1.0 --corner-width 0.45"; do
    tag=${v%%:*}; args=${v#*:}
    $PY scripts/auto/face_features.py $inp $O/${n}_$tag.npz --palette "$pal" --parts corners --refine-edge 0 --no-clay-snap $ex $args --report $O/${n}_$tag.json > $O/${n}_$tag.log 2>&1
    grep "eye corners\|repainted\|Error" $O/${n}_$tag.log
  done
  $PY scripts/qa/eye_sheet.py $O/eyes_${n}.jpg --palette "$pal" --report $O/${n}_A.json --paint before=$inp A_fill_only=$O/${n}_A.npz B_join0.6=$O/${n}_B.npz C_join1.0=$O/${n}_C.npz --ppm 120 --title "$n: eye-corner rule variants (A fill only, B join 0.6 mm x 0.42, C join 1.0 mm x 0.45), lit, 120 px/mm" 2>&1 | tail -1
}
run saree_bride_face3 $W/bride_face3_tex.npz "skin=#E6BAA8,black=#0E0E10,white=#FFFFFF,gold=#EFC13A,green=#00B51B,red=#BB1D11" "--keep-labels gold,red,green"
for n in ${FIGS:-mala white_tee}; do
  pal=$($PY -c "import json;d=json.load(open('$C/$n.json'));print(','.join(a+'='+b for a,b in zip(d['names'],d['hexes'])))")
  st=$($PY -c "import json;d=json.load(open('$C/$n.json'));print('pixar' if d.get('style')=='pixar' else 'semi_real')")
  run $n $C/$n.npz "$pal" "--style $st"
done
echo CORNERS_DONE
