# run_v14b.sh : final_v14 (mug) -> final_v15 : back curls, base top, scarf / cheek / cuffs / leg (found by v43_meshflat, 2026-12-22)
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=work14
$P tools/v34_surf.py $W/final_v14.npz $W/w1.npz tools/v44_seeds.py; for i in 1 2 3; do $P tools/v34_surf.py $W/w$i.npz $W/w$((i+1)).npz tools/v44_seeds.py; done
$P tools/v16_pair_smooth.py $W/w4.npz $W/w5.npz 1 3 "-68,-10,-14,26,96,118" 0.25 --all 2>/dev/null | tail -1
$P tools/v34_surf.py $W/final_v14.npz $W/w6.npz tools/v45_hairseam.py; $P tools/v16_pair_smooth.py $W/w6.npz $W/w7.npz 1 3 "-68,-10,-14,26,96,118" 0.25 --all 2>/dev/null | tail -1
$P tools/v46_basetop.py $W/w7.npz $W/w8.npz
bash tools/run_v14c.sh
