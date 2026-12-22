#!/bin/bash
# view_sawtooth (7 head-relative yaws, 60 px/mm, radius 0.2, min-blob 0.006) + hair_edge_score per method/head.
# usage: slow_batch.sh METHOD:path_with_WHO ...
cd /c/Users/tejas/Documents/figurines
PY=/c/Users/tejas/.venvs/e3d/Scripts/python.exe
X=projects/couple_green_saree/color_v8x
for spec in "$@"; do m=${spec%%:*}; p=${spec#*:}
  for w in groom bride; do f=${p//WHO/$w}; [ -f "$f" ] || continue
    read AT VIEWS < <($PY -c "
import sys; sys.path.insert(0,'$X/lib'); import common as C
p=C.target('$w'); hy=C.head_yaw('$w')
print(f'{p[0]:.3f},{p[1]:.3f},{p[2]:.3f}', ';'.join(f'{hy+d:.1f},0' for d in (0,35,-35,60,-60,90,-90)))" 2>/dev/null)
    t0=$(date +%s)
    $PY scripts/view_sawtooth.py $f --at=$AT --half 13 "--views=$VIEWS" --ppm 60 --json $X/scores/saw_${m}_${w}.json --marks $X/scores/tiles/saw_${m}_${w}.png --name ${m}_${w} > /dev/null 2>&1
    t1=$(date +%s)
    $PY scripts/hair_edge_score.py $f --job projects/couple_green_saree/JOB.yaml --report $X/scores/hair_${m}_${w}.json --no-render > $X/scores/hair_${m}_${w}.txt 2>&1
    t2=$(date +%s)
    echo "$m $w saw $((t1-t0)) s hair $((t2-t1)) s"
  done
done
