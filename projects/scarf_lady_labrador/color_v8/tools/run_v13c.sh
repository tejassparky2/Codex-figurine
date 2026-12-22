# run_v13c.sh : collar lines + letters on u9 -> final_v13
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=work14
$P tools/v37_linecut.py $W/u9.npz $W/final_v13.npz tools/v40_collar.py
$P tools/v32_islands.py $W/final_v13.npz --max 0.1 "--boxes=30,60,-42,-16,55,76" --fix $W/final_v13.npz | tail -1
$P tools/v34_surf.py $W/final_v13.npz $W/ua.npz tools/v41_ears.py || exit 1
for b in "0 3 -36,-16,-28,-4,107,118 0.3" "0 1 -52,-42,-34,-14,112,120 0.2" "0 4 18,34,-50,-36,78,90 0.2"; do set -- $b; $P tools/v16_pair_smooth.py $W/ua.npz $W/ua.npz $1 $2 "$3" $4 --all 2>/dev/null | tail -1; done
$P tools/v32_islands.py $W/ua.npz --max 0.1 "--boxes=-54,-15,-34,-4,105,122;-27,-15,-26,-8,122,129;14,36,-52,-34,76,92;30,60,-42,-16,55,76" --fix $W/final_v13.npz | tail -1
