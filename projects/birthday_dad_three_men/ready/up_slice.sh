#!/bin/bash
# same model, same settings, UPRIGHT: only to compare the time with the tilted file
set -eo pipefail; cd /c/Users/tejas/Documents/figurines; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/birthday_dad_three_men; U=$J/ready/up; mkdir -p $U/parts $U/slice
$PY -c "import numpy as np; z=np.load('$J/ready/w6.npz'); np.savez('$U/parts/threemen.npz',**{k:z[k] for k in z.files}); print(z['v'].min(0),z['v'].max(0))"
$PY scripts/fig.py export $J/JOB.yaml $U/parts $U/parts/threemen.npz --tilt 0 --no-gate --prefix up | grep -E "T[1-4]|PAUSE|Hand" || true
M=$U/parts/up-threemen-U1.3mf; PA=$($PY -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$M.placement.json'))['pauses']))"); echo pauses $PA
$PY projects/family_70th_birthday/color/tools_ac/tilt_project.py $M projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $U/t1.3mf --tilt-x 0 --pause $PA
$PY projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py $U/t1.3mf $U/t2.3mf
$PY $J/ready/boxes.py $U/parts/threemen.npz $U/t2.3mf > $U/boxes.txt
$PY projects/family_70th_birthday/color/tools_ac/block_lens_supports.py $U/t2.3mf $U/t3.3mf --box $(sed -n 1p $U/boxes.txt)
$PY projects/anime_elf_staff/work/tools/a22_solid_band.py $U/t3.3mf $U/upright.3mf 98.7:115.7
$PY scripts/check_ready.py $U/upright.3mf --expect $PA --out $U/slice || true
