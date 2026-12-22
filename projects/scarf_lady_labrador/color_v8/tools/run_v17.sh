# run_v17.sh : final_v15 -> final_v17 : neck walls beside the scarf, hair / scarf edge under the right ear
P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=work14
$P tools/v34_surf.py $W/final_v15.npz $W/x1.npz tools/v48_neck.py
$P tools/v16_pair_smooth.py $W/x1.npz $W/x2.npz 0 3 "-49,-18,-28,-9,102,118" 0.15 --all
$P tools/v16_pair_smooth.py $W/x2.npz $W/x2.npz 1 3 "-49,-34,-26,-9,108,118" 0.15 --all
$P tools/v32_islands.py $W/x2.npz --max 0.15 "--boxes=-50,-17,-30,-8,100,119" --fix $W/final_v16.npz
$P tools/v49_blob.py $W/final_v16.npz $W/final_v17.npz
