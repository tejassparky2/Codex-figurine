#!/usr/bin/env bash
# r1_ready.sh IN.npz : export -> tilt -45 + 1 pause -> easy supports -> solid boxes (neck, wrists, ankles) -> verify -> one slice
set -eo pipefail; cd /c/Users/tejas/Documents/figurines; PY=C:/Users/tejas/.venvs/e3d/Scripts/python.exe; J=projects/martial_girl_kick; R=$J/ready
mkdir -p $J/models/print_ready $R/slice; OUT=$J/models/print_ready/KickGirl-180mm-U1-tilt45-READY.3mf; cp $1 $R/parts/girl.npz
$PY scripts/fig.py export $J/JOB.yaml $R/parts $R/parts/girl.npz --tilt -45 --no-gate --prefix kick | grep -E "T[1-4]|PAUSE|Hand"
M=$R/parts/kick-girl-U1.3mf; PA=$($PY -c "import json; print(' '.join('%.2f:%d'%(z,h) for z,h in json.load(open('$M.placement.json'))['pauses']))")
PL=$($PY -c "import json; print(' '.join('%.2f:%s'%(p['pause_at_mm'],p['tool'][1]) for p in json.load(open('$R/parts/kick-girl.plan.json'))['pauses']))"); [ "$PA" = "$PL" ] || { echo "PAUSE LOST: plan $PL, file $PA"; exit 1; }; echo pauses $PA
$PY projects/family_70th_birthday/color/tools_ac/tilt_project.py $M projects/family_70th_birthday/models/parts/Family70-Grandpa-U1.3mf $R/t1.3mf --tilt-x -45 --pause $PA
$PY projects/seated_sweatshirt_mala/color_r1g/fuse/set_support.py $R/t1.3mf $R/t2.3mf
$PY $R/set_tower.py $R/t2.3mf $R/t3.3mf 222 40
$PY $R/solid_boxes.py $R/t3.3mf $OUT $1 'neck=-12.9,4.7,90.8/-.418,-.345,.84/30,15,5' 'floor_wrist=-35.5,.8,21.5/.18,-.06,.98/10,10,8' 'standing_ankle=64.5,22.3,12.5/.2,.41,.89/12,12,7' 'raised_wrist=5.9,9.3,125.9/.28,-.17,.94/10,10,8' 'raised_ankle=73.2,14.9,130.3/.87,-.3,.4/12,12,7'
$PY scripts/verify_3mf.py $OUT
$PY scripts/check_ready.py $OUT --expect $PA --out $R/slice || true
cp $OUT $R/slice/sliced.3mf; echo R1_DONE
