#!/usr/bin/env bash
# r1_ready.sh IN.npz : export -> tilt -45 + 1 pause -> easy supports -> lens blockers -> solid neck band -> verify -> one slice
set -e; cd /c/Users/tejas/Documents/figurines; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/birthday_dad_three_men; R=$J/ready
OUT=$J/models/print_ready/ThreeMen-150mm-U1-tilt45-READY.3mf; cp $1 $R/parts/threemen.npz
$PY scripts/fig.py export $J/JOB.yaml $R/parts $R/parts/threemen.npz --tilt -45 --no-gate --prefix birthday_dad | grep -E "T[1-4]|PAUSE|Hand"
M=$R/parts/birthday_dad-threemen-U1.3mf; PA=$($PY -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$M.placement.json'))['pauses']))"); echo pauses $PA
$PY projects/family_70th_birthday/color/tools_ac/tilt_project.py $M projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $R/t1.3mf --tilt-x -45 --pause $PA
$PY projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py $R/t1.3mf $R/t2.3mf
$PY $R/boxes.py $R/parts/threemen.npz $R/t2.3mf > $R/boxes.txt; cat $R/boxes.txt
$PY projects/family_70th_birthday/color/tools_ac/block_lens_supports.py $R/t2.3mf $R/t3.3mf --box $(sed -n 1p $R/boxes.txt)
$PY projects/anime_elf_staff/work/tools/a22_solid_band.py $R/t3.3mf $OUT $(sed -n 2p $R/boxes.txt)
$PY scripts/verify_3mf.py $OUT
$PY scripts/check_ready.py $OUT --expect $PA --out $R/slice || true
cp $OUT $R/slice/sliced.3mf; echo R1_DONE
