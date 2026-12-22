P=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; W=work14
$P tools/v34_surf.py $W/w8.npz $W/w9.npz tools/v47_spots.py | grep changed
for b in "0 3 -33,-17,-24,-9,104,120 0.2" "0 3 -49,-34,-29,-14,103,117 0.2" "0 3 -59,-49,-43,-33,90,100 0.2" "0 3 5,15,-37,-27,71,81 0.2"; do set -- $b; $P tools/v16_pair_smooth.py $W/w9.npz $W/w9.npz $1 $2 "$3" $4 --all 2>/dev/null | tail -1; done
$P tools/v32_islands.py $W/w9.npz --max 0.15 "--boxes=-68,-10,-45,26,90,122;4,16,-38,-26,70,82;-52,-41,-22,-11,19,31" --fix $W/final_v15.npz | tail -1
