#!/usr/bin/env bash
# hair-wall bench on the accepted paint of every cached figurine (wall only; temples zoom sheet per figurine)
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe; C=projects/_perfect_colour_review/cache; W=projects/_perfect_colour_review/work/ff8/wall
for n in ${FIGS:-saree_bride saree_groom mala teal_bust football white_tee cgs_bride cgs_groom elf saint serpent family}; do
  pal=$($PY -c "import json;d=json.load(open('$C/$n.json'));print(','.join(a+'='+b for a,b in zip(d['names'],d['hexes'])))")
  $PY scripts/auto/face_features.py $C/$n.npz $W/$n.npz --palette "$pal" --parts wall --refine-edge 0 --no-clay-snap --no-cut --report $W/$n.json > $W/$n.log 2>&1
  grep "hair wall\|faces found\|repainted\|Error\|error" $W/$n.log | head -8
  $PY scripts/qa/zoom_sheet.py $C/$n.npz $W/zoom_$n.jpg --palette "$pal" --paint accepted=$C/$n.npz wall=$W/$n.npz --rows forehead,temple --ppm 40 --max-w 420 > $W/zoom_$n.log 2>&1
  tail -1 $W/zoom_$n.log
done
echo WALL_BENCH_DONE
