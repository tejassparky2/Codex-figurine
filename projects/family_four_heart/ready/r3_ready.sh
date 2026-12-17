#!/usr/bin/env bash
# r3_ready.sh NAME NICE (round 5 faces: parts5 -> v3 files) : weld -> export -> tilt -45 + pauses -> easy supports -> (boy) lens blockers -> solid neck band -> verify -> one slice
set -e; cd /c/Users/tejas/Documents/figurines; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/family_four_heart; R=$J/ready; n=$1; W=$R/w3_$n; mkdir -p $W $J/models/print_ready
OUT=$J/models/print_ready/Family4-$2-150mm-U1-tilt45-READY-v3.3mf
$PY scripts/weld_safe.py $R/parts5/$n.npz $W/$n.npz
$PY scripts/fig.py export $J/JOB.yaml $W $W/$n.npz --tilt -45 --no-gate --prefix f4 | grep -E "T[1-4]|PAUSE|Hand|pause"
M=$W/f4-$n-U1.3mf; PA=$($PY -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$M.placement.json'))['pauses']))"); echo pauses $PA
$PY projects/family_70th_birthday/color/tools_ac/tilt_project.py $M projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $W/t1.3mf --tilt-x -45 --pause $PA
$PY projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py $W/t1.3mf $W/t2.3mf
$PY $R/boxes.py $W/$n.npz $W/t2.3mf $n > $W/boxes.txt; cat $W/boxes.txt
if [ $n = boy ]; then $PY projects/family_70th_birthday/color/tools_ac/block_lens_supports.py $W/t2.3mf $W/t3.3mf --box $(sed -n 1p $W/boxes.txt); else cp $W/t2.3mf $W/t3.3mf; fi
$PY projects/anime_elf_staff/work/tools/a22_solid_band.py $W/t3.3mf $OUT $(sed -n 2p $W/boxes.txt)
$PY scripts/verify_3mf.py $OUT
$PY scripts/check_ready.py $OUT --expect $PA --out $W/slice || true
cp $OUT $W/slice/sliced.3mf; echo R3_DONE $n
