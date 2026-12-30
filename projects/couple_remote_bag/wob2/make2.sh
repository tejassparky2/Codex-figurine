# make2.sh STEP : shapes | plates | checks   (order 61, wobble heads of the same weight, 31 Dec)
cd /c/Users/tejas/Documents/figurines; export PYTHONIOENCODING=utf-8; P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=projects/couple_remote_bag/wob2; T=projects/couple_remote_bag/heads/a1/Wobble-Spare-Holders-Discs-A1.3mf; F1=$W/Wobble-Test-1-Him-Necks-Springs-A1-v2.3mf; F2=$W/Wobble-Test-2-Her-A1.3mf
case $1 in
shapes) for q in "w 17.8" "m 20.2"; do set -- $q; ( $P $W/wob2.py $1 < /dev/null | grep -v fill; $P $W/mass2.py $1 $2 < /dev/null | head -2 ) & done; wait; $P $W/plates2.py < /dev/null;;
plates) S="colour1=#E6BAA8 wall_loops=3 part2.sparse_infill_density=100% part2.sparse_infill_pattern=zig-zag obj1.brim_type=outer_only obj1.brim_width=5"
 $P scripts/a1_volumes_project.py $T $F1 $W/w/s1 $W/w/p_mhead.npz:1:0 $W/w/p_msolid.npz:MOD:0 $W/w/p_necks.npz:1:1 $W/w/p_springs.npz:1:2 $W/w/p_metal.npz:1:3 $S layer_height=0.16 enable_support=0 obj1.layer_height=0.2 obj1.enable_support=1 obj3.outer_wall_line_width=0.36 obj3.inner_wall_line_width=0.36 < /dev/null 2>&1 | tail -1 &
 $P scripts/a1_volumes_project.py $T $F2 $W/w/s2 $W/w/p_whead.npz:1:0 $W/w/p_wsolid.npz:MOD:0 $S layer_height=0.2 enable_support=1 < /dev/null 2>&1 | tail -1 & wait
 $P $W/weigh2.py $W/w/s1/re/plate_1.gcode m < /dev/null & $P $W/weigh2.py $W/w/s2/re/plate_1.gcode w < /dev/null & wait;;
checks) for g in 1 2; do G=$W/w/s$g/re/plate_1.gcode; ( echo "== $g $($P scripts/qa/first_layer.py $G < /dev/null | tail -1) | $($P scripts/qa/new_islands.py $G < /dev/null | tail -1) | $($P scripts/qa/air_lines.py $G < /dev/null | head -2 | tr '\n' ' ')" ) & done; for k in w m; do $P $W/lean2.py $k < /dev/null | grep -v later & done; wait;;
esac
