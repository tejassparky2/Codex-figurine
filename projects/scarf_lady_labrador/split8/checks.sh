# checks.sh LADY DOG : every colour checker on both final meshes in parallel (repo root); logs in qa/k_*
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; O=projects/scarf_lady_labrador/split8; Q=$O/qa; PAL='#E6BAA8,#303036,#F4F4F4,#1F3F94,#E8B923,#8A949E,#D8CBA6,#EBA8BC'; NM=skin,black,white,blue,yellow,grey,cream,pink
for w in lady dog; do m=$1; [ $w = dog ] && m=$2
 $P scripts/qa/bare_edge.py $m $Q/k_bare_$w.json --names $NM --sheet $Q/k_bare_$w.jpg "--palette=$PAL" > $Q/k_bare_$w.log 2>&1 &
 $P projects/scarf_lady_labrador/color_v8/tools/v32_islands.py $m --max 3 --show 0.05 --sheet $Q/k_isl_$w.jpg > $Q/k_isl_$w.log 2>&1 &
done
$P scripts/qa/face_gate.py $1 "--palette=$PAL" --style semi_real --out $Q/k_face > $Q/k_face.log 2>&1 &
wait
for w in lady dog; do echo "== $w"; head -14 $Q/k_bare_$w.log | cut -c1-150; tail -14 $Q/k_isl_$w.log | cut -c1-150; done; echo == face; tail -12 $Q/k_face.log | cut -c1-200
