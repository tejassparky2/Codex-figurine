# run_v14.sh : final_v13 -> final_v14 (owner circle 2026-12-22: mug handle + fingers)
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=work14
$P tools/subset.py $W/final_v13.npz $W/sub.npz 0,6 -56,-37.2,-50,-26,90,112; $P tools/subset.py $W/final_v13.npz $W/sub2.npz 0,6 -47,-37.2,-50,-35.5,96,109
$P tools/v34_surf.py $W/final_v13.npz $W/ud.npz tools/v42_mug.py || exit 1
$P tools/v16_pair_smooth.py $W/ud.npz $W/ud.npz 0 6 "-48,-36,-47,-32,96,109" 0.2 --all 2>/dev/null | tail -1
$P tools/v32_islands.py $W/ud.npz --max 0.1 "--boxes=-50,-36,-48,-30,95,110" --fix $W/final_v14.npz | tail -1
