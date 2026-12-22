# run_v19.sh : final_v17 -> final_v19 : earlobe corners
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=work14
$P tools/v34_surf.py $W/final_v17.npz $W/y1.npz tools/v50_lobes.py; $P tools/v16_pair_smooth.py $W/y1.npz $W/y2.npz 0 1 "-47,-39,-24,-14,111,118" 0.15 --all
$P tools/v32_islands.py $W/y2.npz --max 0.15 "--boxes=-48,-38,-25,-13,110,119;-29,-20,-20,-11,115,122" --fix $W/final_v18.npz
$P tools/v32_islands.py $W/final_v18.npz --max 0.8 "--boxes=-45,-39,-25,-13,113,119" --fix $W/final_v19.npz
